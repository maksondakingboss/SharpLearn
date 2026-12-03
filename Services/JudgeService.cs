using System.Globalization;

namespace SharpLearn.Services;

public sealed record TestResultDto(
    int Index, string Verdict, long TimeMs, bool Sample,
    string Input, string Expected, string Actual, string Stderr, string Hint)
{
    /// <summary>Имя теста (Exercism).</summary>
    public string Name { get; init; }
    /// <summary>Что метод напечатал через Console (только для примеров).</summary>
    public string Stdout { get; init; }
}

public sealed record SubmitResultDto(
    string Verdict, int Score, int Passed, int Total,
    List<DiagnosticDto> Diagnostics, List<TestResultDto> Tests, string Message);

/// <summary>Проверка решения по тестам, как на e-olymp: AC, WA, TLE, RE, CE.</summary>
public sealed class JudgeService(CompilerService compiler, RunnerService runner)
{
    public async Task<SubmitResultDto> JudgeAsync(Problem problem, string code)
    {
        var compiled = compiler.Compile(code);
        if (!compiled.Success)
            return new SubmitResultDto("CE", 0, 0, problem.Tests.Count, compiled.Diagnostics, new(),
                "Ошибка компиляции: исправь ошибки, отмеченные в редакторе.");

        var dll = runner.Prepare(compiled.Assembly);
        try
        {
            var results = new TestResultDto[problem.Tests.Count];
            using var gate = new SemaphoreSlim(Math.Clamp(Environment.ProcessorCount / 2, 1, 4));
            await Task.WhenAll(problem.Tests.Select(async (t, i) =>
            {
                await gate.WaitAsync();
                try { results[i] = await RunTest(problem, t, i, dll); }
                finally { gate.Release(); }
            }));

            int passed = results.Count(r => r.Verdict == "AC");
            int total = results.Length;
            int score = total == 0 ? 0 : (int)Math.Round(100.0 * passed / total);
            var firstBad = results.FirstOrDefault(r => r.Verdict != "AC");
            var verdict = firstBad?.Verdict ?? "AC";
            var msg = verdict switch
            {
                "AC" => "Принято! Все тесты пройдены.",
                "WA" => $"Неправильный ответ на тесте {firstBad.Index + 1}.",
                "TLE" => $"Превышено время на тесте {firstBad.Index + 1}.",
                "RE" => $"Ошибка во время выполнения на тесте {firstBad.Index + 1}.",
                "OLE" => $"Слишком большой вывод на тесте {firstBad.Index + 1}.",
                _ => ""
            };
            return new SubmitResultDto(verdict, score, passed, total, compiled.Diagnostics, results.ToList(), msg);
        }
        finally
        {
            runner.Cleanup(dll);
        }
    }

    async Task<TestResultDto> RunTest(Problem problem, TestCase t, int index, string dll)
    {
        var r = await runner.RunAsync(dll, t.In, problem.TimeLimitMs);
        string verdict = r.Status switch
        {
            "tle" => "TLE",
            "ole" => "OLE",
            "re" => "RE",
            _ => Check(problem, t.Out, r.Stdout) ? "AC" : "WA"
        };
        bool show = t.Sample;
        string hint = r.Hint;
        if (verdict == "WA" && show) hint = DiffHint(t.Out, r.Stdout);
        return new TestResultDto(index, verdict, r.TimeMs, t.Sample,
            show ? t.In : null,
            show ? t.Out : null,
            show ? Trunc(r.Stdout, 4000) : null,
            verdict == "RE" ? Trunc(r.Stderr, 3000) : null,
            hint);
    }

    static string Trunc(string s, int n) => s == null ? null : s.Length <= n ? s : s[..n] + "\n...";

    public static bool Check(Problem p, string expected, string actual) => (p.Checker ?? "lines") switch
    {
        "tokens" => Tokens(expected).SequenceEqual(Tokens(actual)),
        "float" => FloatEqual(Tokens(expected), Tokens(actual), p.Eps),
        _ => Lines(expected).SequenceEqual(Lines(actual)),
    };

    static List<string> Lines(string s)
    {
        var lines = (s ?? "").Replace("\r\n", "\n").Replace('\r', '\n').Split('\n')
            .Select(l => l.TrimEnd()).ToList();
        while (lines.Count > 0 && lines[^1].Length == 0) lines.RemoveAt(lines.Count - 1);
        return lines;
    }

    static string[] Tokens(string s) =>
        (s ?? "").Split((char[])null, StringSplitOptions.RemoveEmptyEntries);

    static bool FloatEqual(string[] a, string[] b, double eps)
    {
        if (a.Length != b.Length) return false;
        for (int i = 0; i < a.Length; i++)
        {
            if (a[i] == b[i]) continue;
            if (double.TryParse(a[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var x) &&
                double.TryParse(b[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var y))
            {
                if (Math.Abs(x - y) <= eps * Math.Max(1.0, Math.Abs(x)) + 1e-12) continue;
            }
            return false;
        }
        return true;
    }

    static string DiffHint(string expected, string actual)
    {
        var e = Lines(expected);
        var a = Lines(actual);
        if (a.Count == 0) return "Программа ничего не вывела.";
        for (int i = 0; i < Math.Min(e.Count, a.Count); i++)
        {
            if (e[i] == a[i]) continue;
            if (e[i].Trim() == a[i].Trim()) return $"Строка {i + 1}: лишние пробелы в начале строки.";
            if (string.Equals(e[i], a[i], StringComparison.OrdinalIgnoreCase)) return $"Строка {i + 1}: отличается регистр букв.";
            if (e[i].Replace(".", ",") == a[i] || e[i] == a[i].Replace(".", ",")) return $"Строка {i + 1}: точка и запятая в дробном числе.";
            return $"Первое отличие в строке {i + 1}.";
        }
        if (a.Count < e.Count) return $"Выведено строк: {a.Count}, а нужно {e.Count}.";
        return $"Выведено лишнее: строк {a.Count}, а нужно {e.Count}.";
    }
}
