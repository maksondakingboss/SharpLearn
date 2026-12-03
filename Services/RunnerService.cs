using System.Diagnostics;
using System.Text;
using System.Text.RegularExpressions;

namespace SharpLearn.Services;

public sealed record RunOutcome(
    string Status,          // ok | re | tle | ole
    string Stdout,
    string Stderr,
    int ExitCode,
    long TimeMs,
    string Hint);

/// <summary>
/// Запускает скомпилированную программу в отдельном процессе:
/// с лимитом времени, лимитом памяти и лимитом на размер вывода.
/// </summary>
public sealed class RunnerService
{
    const int OutputCapChars = 16 * 1024 * 1024;
    const int StderrCapChars = 32 * 1024;
    const int StartupSlackMs = 800; // запуск процесса .NET занимает ~0.1-0.3 с

    readonly string _dotnetExe;
    readonly string _workRoot;
    readonly string _runtimeConfig;

    public RunnerService(CompilerService compiler)
    {
        var exe = Path.Combine(compiler.DotnetRoot, OperatingSystem.IsWindows() ? "dotnet.exe" : "dotnet");
        _dotnetExe = File.Exists(exe) ? exe : "dotnet";

        _workRoot = Path.Combine(Path.GetTempPath(), "sharplearn-runs");
        Directory.CreateDirectory(_workRoot);
        foreach (var old in Directory.GetDirectories(_workRoot))
            try { Directory.Delete(old, true); } catch { }

        var v = Environment.Version;
        _runtimeConfig = $$"""
            {
              "runtimeOptions": {
                "tfm": "net{{v.Major}}.{{v.Minor}}",
                "framework": { "name": "Microsoft.NETCore.App", "version": "{{v.Major}}.{{v.Minor}}.0" },
                "rollForward": "LatestPatch",
                "configProperties": { "System.Globalization.Invariant": false }
              }
            }
            """;
    }

    public string Prepare(byte[] assembly)
    {
        var dir = Path.Combine(_workRoot, Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        var dll = Path.Combine(dir, "Program.dll");
        File.WriteAllBytes(dll, assembly);
        File.WriteAllText(Path.Combine(dir, "Program.runtimeconfig.json"), _runtimeConfig);
        return dll;
    }

    public void Cleanup(string dllPath)
    {
        try { Directory.Delete(Path.GetDirectoryName(dllPath)!, true); } catch { }
    }

    /// <param name="env">Дополнительные переменные окружения (например, строка подключения к копии базы).</param>
    /// <param name="host">Запустить сборку внутри процесса сервера (dotnet SharpLearn.dll --sl-host): так ей доступны
    /// библиотеки сервера (SqlClient, EF Core) без отдельного restore.</param>
    public async Task<RunOutcome> RunAsync(string dllPath, string input, int timeLimitMs,
        IReadOnlyDictionary<string, string> env = null, bool host = false)
    {
        var psi = new ProcessStartInfo(_dotnetExe)
        {
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            StandardOutputEncoding = new UTF8Encoding(false),
            StandardErrorEncoding = new UTF8Encoding(false),
            StandardInputEncoding = new UTF8Encoding(false),
            WorkingDirectory = Path.GetDirectoryName(dllPath)!,
        };
        psi.ArgumentList.Add("exec");
        if (host)
        {
            psi.ArgumentList.Add(Path.Combine(AppContext.BaseDirectory, "SharpLearn.dll"));
            psi.ArgumentList.Add(UserHost.Flag);
        }
        psi.ArgumentList.Add(dllPath);
        if (env != null)
            foreach (var (k, v) in env) psi.Environment[k] = v;
        psi.Environment["DOTNET_GCHeapHardLimit"] = "0x20000000"; // 512 МБ
        psi.Environment["DOTNET_gcServer"] = "0";
        psi.Environment["DOTNET_TieredPGO"] = "0";
        psi.Environment["DOTNET_NOLOGO"] = "1";

        using var p = new Process { StartInfo = psi };
        var sw = Stopwatch.StartNew();
        p.Start();

        bool outputLimit = false;
        var stdinTask = Task.Run(async () =>
        {
            try
            {
                if (!string.IsNullOrEmpty(input))
                {
                    await p.StandardInput.WriteAsync(input.Replace("\r\n", "\n"));
                    if (!input.EndsWith('\n')) await p.StandardInput.WriteAsync('\n');
                }
                await p.StandardInput.FlushAsync();
            }
            catch { /* программа закрылась, не дочитав ввод */ }
            finally { try { p.StandardInput.Close(); } catch { } }
        });
        var outTask = ReadCappedAsync(p.StandardOutput, OutputCapChars, () => { outputLimit = true; Kill(p); });
        var errTask = ReadCappedAsync(p.StandardError, StderrCapChars, null);

        bool tle = false;
        using (var cts = new CancellationTokenSource(timeLimitMs + StartupSlackMs))
        {
            try { await p.WaitForExitAsync(cts.Token); }
            catch (OperationCanceledException)
            {
                tle = true;
                Kill(p);
                try { await p.WaitForExitAsync(); } catch { }
            }
        }
        sw.Stop();

        await Task.WhenAny(Task.WhenAll(outTask, errTask, stdinTask), Task.Delay(2000));
        var stdout = outTask.IsCompletedSuccessfully ? outTask.Result : "";
        var stderr = errTask.IsCompletedSuccessfully ? errTask.Result : "";
        int exit = 0;
        try { exit = p.ExitCode; } catch { }

        string status = tle ? "tle" : outputLimit ? "ole" : exit != 0 ? "re" : "ok";
        return new RunOutcome(status, stdout, stderr.Trim(), exit, sw.ElapsedMilliseconds,
            status == "re" ? ExplainError(stderr) : status == "tle" ? TleHint : status == "ole" ? OleHint : null);
    }

    static async Task<string> ReadCappedAsync(StreamReader reader, int cap, Action onOverflow)
    {
        var sb = new StringBuilder();
        var buf = new char[8192];
        bool overflow = false;
        int n;
        while ((n = await reader.ReadAsync(buf, 0, buf.Length)) > 0)
        {
            if (overflow) continue;
            int take = Math.Min(n, cap - sb.Length);
            sb.Append(buf, 0, take);
            if (sb.Length >= cap)
            {
                overflow = true;
                sb.Append("\n... (вывод обрезан)");
                onOverflow?.Invoke();
            }
        }
        return sb.ToString();
    }

    static void Kill(Process p)
    {
        try { if (!p.HasExited) p.Kill(entireProcessTree: true); } catch { }
    }

    const string TleHint = "Программа работает слишком долго. Частые причины: бесконечный цикл (условие никогда не становится ложным), " +
                           "программа ждет ввод, которого нет, или слишком медленный алгоритм.";
    const string OleHint = "Программа выводит слишком много. Скорее всего, вывод стоит внутри бесконечного цикла.";

    static readonly Regex ExceptionRx = new(@"Unhandled exception\.\s+([\w\.]+)(?::\s*(.*))?", RegexOptions.Compiled);

    static readonly Dictionary<string, string> Hints = new()
    {
        ["System.FormatException"] = "Строку не удалось превратить в число. Проверь, что парсишь (int.Parse/double.Parse) именно число, " +
                                     "а не всю строку с пробелами. Для нескольких чисел в строке используй Split.",
        ["System.ArgumentNullException"] = "Где-то передан null. Частая причина: Console.ReadLine() вернул null, потому что ввод закончился " +
                                           "(читаешь больше строк, чем есть во входных данных).",
        ["System.NullReferenceException"] = "Обращение к объекту, который равен null. Проверь, что переменная создана (new) и что ReadLine не вернул null.",
        ["System.IndexOutOfRangeException"] = "Выход за границы массива. Индексы идут от 0 до Length - 1. Проверь условие цикла (< вместо <=).",
        ["System.ArgumentOutOfRangeException"] = "Индекс или аргумент вне допустимого диапазона (часто List или Substring). Индексы от 0 до Count - 1.",
        ["System.DivideByZeroException"] = "Деление на ноль в целых числах. Проверь делитель перед делением.",
        ["System.OverflowException"] = "Число не помещается в тип. Для больших чисел используй long (или BigInteger).",
        ["System.InvalidOperationException"] = "Операция невозможна в текущем состоянии: например, First()/Max() на пустой коллекции или изменение коллекции во время foreach.",
        ["System.Collections.Generic.KeyNotFoundException"] = "Такого ключа нет в словаре. Проверяй через ContainsKey или TryGetValue.",
        ["System.InvalidCastException"] = "Неверное приведение типа.",
        ["System.OutOfMemoryException"] = "Не хватило памяти (лимит 512 МБ). Возможно, слишком большой массив или бесконечное добавление в список.",
    };

    /// <summary>Подсказка по тексту исключения вида "System.FormatException: ...".</summary>
    public static string ExplainErrorText(string error)
    {
        if (string.IsNullOrWhiteSpace(error)) return null;
        if (error.StartsWith("Assert.")) return null;
        var type = error.Split(':', 2)[0].Trim();
        if (type == "System.NotImplementedException") return "Метод еще не реализован: замени throw new NotImplementedException() своим кодом.";
        return Hints.TryGetValue(type, out var h) ? h : null;
    }

    static string ExplainError(string stderr)
    {
        if (string.IsNullOrWhiteSpace(stderr)) return "Программа завершилась с ошибкой.";
        if (stderr.StartsWith("Out of memory", StringComparison.OrdinalIgnoreCase))
            return Hints["System.OutOfMemoryException"];
        if (stderr.Contains("Stack overflow", StringComparison.OrdinalIgnoreCase))
            return "Переполнение стека. Обычно это рекурсия без условия выхода (или со слишком большой глубиной).";
        var m = ExceptionRx.Match(stderr);
        if (m.Success && Hints.TryGetValue(m.Groups[1].Value, out var hint)) return hint;
        if (m.Success) return $"Исключение {m.Groups[1].Value}. Посмотри сообщение и номер строки в тексте ошибки.";
        return "Программа завершилась с ошибкой.";
    }
}
