using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace SharpLearn.Services;

/// <summary>Учебная база для раздела SQL: схема, данные и описание таблиц для подсказок.</summary>
public sealed class SqlDatabase
{
    public string Schema { get; set; } = "";
    public string Seed { get; set; } = "";
    public string Diagram { get; set; } = "";
    public List<SqlTableInfo> Tables { get; set; } = new();

    public string Hash => SqlCore.Sha(Schema + "\n--seed--\n" + Seed)[..12];
}

public sealed class SqlTableInfo
{
    public string Name { get; set; }
    public string Note { get; set; }
    public List<SqlColumnInfo> Columns { get; set; } = new();
}

public sealed class SqlColumnInfo
{
    public string Name { get; set; }
    public string Type { get; set; }
    public string Note { get; set; }
}

/// <summary>Один результат SELECT: заголовки и строки (для показа и для сравнения).</summary>
public sealed class SqlResultSet
{
    public List<string> Columns { get; set; } = new();
    /// <summary>Значения для показа (null показывается как NULL).</summary>
    public List<string[]> Rows { get; set; } = new();
    /// <summary>Нормализованные значения для сравнения: числа без лишних нулей, даты в ISO.</summary>
    public List<string[]> Keys { get; set; } = new();
    public int RowCount { get; set; }
    public bool Truncated { get; set; }
}

public sealed class SqlScriptResult
{
    public List<SqlResultSet> Sets { get; set; } = new();
    public List<string> Messages { get; set; } = new();
    public string Error { get; set; }
    public int? ErrorLine { get; set; }
    public bool TimedOut { get; set; }
    public long TimeMs { get; set; }
    public bool Ok => Error == null && !TimedOut;
}

/// <summary>Результат прогона нескольких скриптов подряд в одной свежей копии базы.</summary>
public sealed class SqlRunResult
{
    public List<SqlScriptResult> Steps { get; set; } = new();
    /// <summary>Ошибка самого движка (нет SQL Server и т.п.), а не ошибка в коде ученика.</summary>
    public string EngineError { get; set; }
}

public interface ISqlEngine
{
    bool Available { get; }
    /// <summary>Подробности для пользователя: какой сервер используется или почему он недоступен.</summary>
    string Status { get; }
    /// <summary>Создать свежую копию учебной базы и выполнить скрипты по очереди. null в списке пропускается.</summary>
    Task<SqlRunResult> RunAsync(IReadOnlyList<string> scripts, CancellationToken ct = default);
    /// <summary>Создать свежую копию базы, выполнить setup (если есть) и вызвать body со строкой подключения к копии.
    /// Копия удаляется после завершения body. Для кода на C# (ADO.NET, EF Core).</summary>
    Task<SqlRunResult> RunWithAsync(string setup, Func<string, Task> body, CancellationToken ct = default);
}

/// <summary>Заглушка для сборки без Microsoft.Data.SqlClient (среда разработки без NuGet).</summary>
public sealed class UnavailableSqlEngine : ISqlEngine
{
    public bool Available => false;
    public string Status => "Сервер собран без поддержки SQL Server (Microsoft.Data.SqlClient). Собери проект обычной командой dotnet run.";
    public Task<SqlRunResult> RunAsync(IReadOnlyList<string> scripts, CancellationToken ct = default) =>
        Task.FromResult(new SqlRunResult { EngineError = Status });
    public Task<SqlRunResult> RunWithAsync(string setup, Func<string, Task> body, CancellationToken ct = default) =>
        Task.FromResult(new SqlRunResult { EngineError = Status });
}

public static class SqlCore
{
    public static string Sha(string s) => Convert.ToHexString(SHA1.HashData(Encoding.UTF8.GetBytes(s ?? ""))).ToLowerInvariant();

    /// <summary>Делит скрипт на пакеты по строкам GO, как SSMS. Возвращает текст пакета и номер его первой строки.</summary>
    public static List<(string Sql, int Line)> SplitBatches(string script)
    {
        var result = new List<(string, int)>();
        var lines = (script ?? "").Replace("\r\n", "\n").Split('\n');
        var sb = new StringBuilder();
        int start = 1;
        for (int i = 0; i < lines.Length; i++)
        {
            if (lines[i].Trim().Equals("GO", StringComparison.OrdinalIgnoreCase))
            {
                if (sb.ToString().Trim().Length > 0) result.Add((sb.ToString(), start));
                sb.Clear();
                start = i + 2;
                continue;
            }
            sb.Append(lines[i]).Append('\n');
        }
        if (sb.ToString().Trim().Length > 0) result.Add((sb.ToString(), start));
        return result;
    }

    /// <summary>Строка для показа значения из базы.</summary>
    public static string Display(object v) => v switch
    {
        null or DBNull => null,
        DateTime d => d.TimeOfDay == TimeSpan.Zero ? d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) : d.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture),
        DateTimeOffset d => d.ToString("yyyy-MM-dd HH:mm:ss zzz", CultureInfo.InvariantCulture),
        bool b => b ? "1" : "0",
        byte[] bytes => "0x" + Convert.ToHexString(bytes),
        IFormattable f => f.ToString(null, CultureInfo.InvariantCulture),
        _ => v.ToString(),
    };

    /// <summary>Ключ для сравнения: 5, 5.0 и 5.00 равны, double округляется, строки как есть.</summary>
    public static string Key(object v) => v switch
    {
        null or DBNull => "\0NULL",
        decimal m => m.ToString("0.#############################", CultureInfo.InvariantCulture),
        double d => Math.Round(d, 6).ToString("0.######", CultureInfo.InvariantCulture),
        float f => Math.Round((double)f, 5).ToString("0.#####", CultureInfo.InvariantCulture),
        byte or short or int or long => Convert.ToInt64(v, CultureInfo.InvariantCulture).ToString(CultureInfo.InvariantCulture),
        _ => Display(v),
    };

    /// <summary>Последний набор строк скрипта (то, что ученик видит последним).</summary>
    public static SqlResultSet LastSet(SqlScriptResult r) => r?.Sets.LastOrDefault();

    /// <summary>Сравнение наборов: число столбцов, число строк и значения. Без ORDER BY порядок строк не важен.</summary>
    public static (bool Ok, string Why) Compare(SqlResultSet expected, SqlResultSet actual, bool ordered)
    {
        if (expected == null && actual == null) return (true, null);
        if (actual == null) return (false, "Запрос не вернул таблицу результатов (нет SELECT в конце?)");
        if (expected == null) return (false, "Ожидалось, что запрос ничего не вернет, а он вернул таблицу");
        if (actual.Columns.Count != expected.Columns.Count)
            return (false, $"Столбцов: ожидалось {expected.Columns.Count} ({string.Join(", ", expected.Columns)}), получено {actual.Columns.Count} ({string.Join(", ", actual.Columns)})");
        if (actual.RowCount != expected.RowCount)
            return (false, $"Строк: ожидалось {expected.RowCount}, получено {actual.RowCount}");
        var e = expected.Keys.Select(r => string.Join("\u0001", r)).ToList();
        var a = actual.Keys.Select(r => string.Join("\u0001", r)).ToList();
        if (ordered)
        {
            for (int i = 0; i < e.Count; i++)
                if (e[i] != a[i])
                    return (false, e.OrderBy(x => x, StringComparer.Ordinal).SequenceEqual(a.OrderBy(x => x, StringComparer.Ordinal), StringComparer.Ordinal)
                        ? "Строки правильные, но порядок другой: проверь ORDER BY"
                        : $"Отличие в строке {i + 1}");
            return (true, null);
        }
        e.Sort(StringComparer.Ordinal);
        a.Sort(StringComparer.Ordinal);
        for (int i = 0; i < e.Count; i++)
            if (e[i] != a[i]) return (false, "Набор строк отличается от ожидаемого");
        return (true, null);
    }

    /// <summary>Короткая текстовая табличка для показа в результатах проверки.</summary>
    public static string Format(SqlResultSet set, int maxRows = 15)
    {
        if (set == null) return "(нет результата)";
        var sb = new StringBuilder();
        sb.AppendLine(string.Join(" | ", set.Columns));
        foreach (var r in set.Rows.Take(maxRows)) sb.AppendLine(string.Join(" | ", r.Select(v => v ?? "NULL")));
        if (set.RowCount > maxRows) sb.AppendLine($"... всего строк: {set.RowCount}");
        return sb.ToString().TrimEnd();
    }
}

/// <summary>Проверка SQL-задач: каждый тест в свежей копии базы, ответ сравнивается с эталонным решением.
/// Вердикт SE значит "сервер недоступен": попытка ученику не засчитывается.</summary>
public sealed class SqlJudge(ISqlEngine engine, IWebHostEnvironment env, FunctionJudge functionJudge,
    CompilerService compiler, RunnerService runner)
{
    /// <summary>Строка подключения к копии базы передается коду ученика в этой переменной окружения.</summary>
    public const string DbVariable = "SL_DB";

    /// <summary>Задачи на C# (ADO.NET, EF Core): юнит-тесты запускаются на свежей копии базы.</summary>
    public async Task<SubmitResultDto> JudgeDataAsync(Problem p, string code)
    {
        if (!engine.Available || !compiler.DataAvailable)
            return new SubmitResultDto("SE", 0, 0, p.Tests.Count, new(), new(),
                engine.Available ? "Сервер собран без библиотек ADO.NET и EF Core. Собери проект обычной командой dotnet run." : engine.Status);
        SubmitResultDto result = null;
        var run = await engine.RunWithAsync(p.Tests.FirstOrDefault()?.Setup, async cs =>
            result = await functionJudge.JudgeAsync(p, code, new Dictionary<string, string> { [DbVariable] = cs }));
        if (run.EngineError != null)
            return new SubmitResultDto("SE", 0, 0, p.Tests.Count, new(), new(), run.EngineError);
        if (result == null)
            return new SubmitResultDto("SE", 0, 0, p.Tests.Count, new(), new(),
                "Не удалось подготовить данные задачи: " + run.Steps.FirstOrDefault(s => s != null && !s.Ok)?.Error);
        return result;
    }

    /// <summary>Запуск консольной программы на C# с доступом к свежей копии базы (уроки ADO.NET и EF Core).</summary>
    public async Task<object> RunProgramAsync(string code, string input)
    {
        if (!engine.Available || !compiler.DataAvailable)
            return new { engineError = engine.Available ? "Сервер собран без библиотек ADO.NET и EF Core. Собери проект обычной командой dotnet run." : engine.Status };
        var compiled = compiler.Compile(CodeProfile.DataProgram, code, null, debug: true);
        if (!compiled.Success)
            return new { status = "ce", diagnostics = compiled.Diagnostics, compileMs = compiled.TimeMs };
        object response = null;
        var run = await engine.RunWithAsync(null, async cs =>
        {
            var dll = runner.Prepare(compiled.Assembly);
            try
            {
                var r = await runner.RunAsync(dll, input ?? "", 15000, new Dictionary<string, string> { [DbVariable] = cs }, host: true);
                response = new
                {
                    status = r.Status, stdout = r.Stdout.Length > 200_000 ? r.Stdout[..200_000] + "\n... (вывод обрезан)" : r.Stdout,
                    stderr = r.Stderr, exitCode = r.ExitCode, timeMs = r.TimeMs, hint = r.Hint,
                    diagnostics = compiled.Diagnostics, compileMs = compiled.TimeMs,
                };
            }
            finally { runner.Cleanup(dll); }
        });
        return run.EngineError != null ? new { engineError = run.EngineError } : response;
    }

    readonly Dictionary<string, SqlResultSet> _expected = new();
    readonly string _cacheDir = Path.Combine(env.ContentRootPath, "data", "sql", "expected");

    public async Task<SubmitResultDto> JudgeAsync(Problem p, string code, SqlDatabase db)
    {
        if (!engine.Available)
            return new SubmitResultDto("SE", 0, 0, p.Tests.Count, new(), new(), engine.Status);
        if (string.IsNullOrWhiteSpace(code))
            return new SubmitResultDto("CE", 0, 0, p.Tests.Count, new(), new(), "Пустое решение");

        var plain = System.Text.RegularExpressions.Regex.Replace(code, @"--[^\n]*|/\*[\s\S]*?\*/", " ");
        foreach (var rule in p.Forbid)
            if (System.Text.RegularExpressions.Regex.IsMatch(plain, rule.Pattern, System.Text.RegularExpressions.RegexOptions.IgnoreCase))
                return new SubmitResultDto("WA", 0, 0, p.Tests.Count, new(), new(), rule.Message);

        var tests = new List<TestResultDto>();
        int passed = 0;
        string verdict = "AC", message = null;
        for (int i = 0; i < p.Tests.Count; i++)
        {
            var t = p.Tests[i];
            SqlResultSet expected;
            try
            {
                expected = await ExpectedAsync(p, t, db);
            }
            catch (Exception e)
            {
                return new SubmitResultDto("SE", 0, passed, p.Tests.Count, new(), tests, "Не удалось получить эталонный ответ: " + e.Message);
            }

            var run = await engine.RunAsync(new[] { t.Setup, code, t.Check });
            if (run.EngineError != null)
                return new SubmitResultDto("SE", 0, passed, p.Tests.Count, new(), tests, run.EngineError);

            var user = run.Steps.ElementAtOrDefault(1);
            var check = run.Steps.ElementAtOrDefault(2);
            string v, hint = null, actualText = null;
            long ms = user?.TimeMs ?? 0;
            if (user == null || user.TimedOut) { v = "TLE"; hint = "Запрос выполнялся слишком долго"; }
            else if (user.Error != null) { v = "RE"; hint = LineHint(user); }
            else if (t.Check != null && check != null && check.Error != null) { v = "WA"; hint = "Проверочный запрос упал после твоего скрипта: " + check.Error; }
            else
            {
                var actual = t.Check != null ? SqlCore.LastSet(check) : SqlCore.LastSet(user);
                var (ok, why) = SqlCore.Compare(expected, actual, p.Ordered);
                v = ok ? "AC" : "WA";
                hint = why;
                actualText = SqlCore.Format(actual);
            }

            if (v == "AC") passed++;
            else if (verdict == "AC") { verdict = v; message = $"Тест \"{t.Name}\": {hint}"; }
            tests.Add(new TestResultDto(i + 1, v, ms, true, t.Setup ?? "-- учебные данные без изменений",
                v == "AC" ? null : SqlCore.Format(expected), v == "AC" ? null : actualText, null, v == "AC" ? null : hint) { Name = t.Name });
        }
        int score = p.Tests.Count == 0 ? 0 : 100 * passed / p.Tests.Count;
        return new SubmitResultDto(verdict, score, passed, p.Tests.Count, new(), tests,
            verdict == "AC" ? "Все тесты пройдены" : message);
    }

    static string LineHint(SqlScriptResult r) =>
        r.ErrorLine is int line ? $"Ошибка SQL в строке {line}: {r.Error}" : "Ошибка SQL: " + r.Error;

    async Task<SqlResultSet> ExpectedAsync(Problem p, TestCase t, SqlDatabase db)
    {
        var key = SqlCore.Sha(string.Join("\n--\n", db.Hash, t.Setup, p.Solution, t.Check));
        lock (_expected)
            if (_expected.TryGetValue(key, out var cached)) return cached;
        var file = Path.Combine(_cacheDir, key + ".json");
        if (File.Exists(file))
        {
            var fromDisk = JsonSerializer.Deserialize<SqlResultSet>(File.ReadAllText(file), ContentService.Compact);
            lock (_expected) _expected[key] = fromDisk;
            return fromDisk;
        }
        var run = await engine.RunAsync(new[] { t.Setup, p.Solution, t.Check });
        if (run.EngineError != null) throw new InvalidOperationException(run.EngineError);
        var bad = run.Steps.FirstOrDefault(s => s != null && !s.Ok);
        if (bad != null) throw new InvalidOperationException($"эталон упал: {bad.Error ?? "таймаут"}");
        var set = t.Check != null ? SqlCore.LastSet(run.Steps[2]) : SqlCore.LastSet(run.Steps[1]);
        Directory.CreateDirectory(_cacheDir);
        File.WriteAllText(file, JsonSerializer.Serialize(set, ContentService.Compact));
        lock (_expected) _expected[key] = set;
        return set;
    }

    /// <summary>Самопроверка контента: эталон и альтернативное решение проходят, заготовка нет.</summary>
    public async Task<List<object>> SelfCheckAsync(IEnumerable<Problem> problems, SqlDatabase db)
    {
        var report = new List<object>();
        foreach (var p in problems)
        {
            Func<string, Task<SubmitResultDto>> judge = p.Data ? code => JudgeDataAsync(p, code) : code => JudgeAsync(p, code, db);
            var r1 = await judge(p.Solution);
            var r2 = string.IsNullOrWhiteSpace(p.Alt) ? null : await judge(p.Alt);
            var r3 = await judge(p.Starter);
            bool ok = r1.Verdict == "AC" && (r2 == null || r2.Verdict == "AC") && r3.Verdict != "AC";
            report.Add(new
            {
                p.Id, ok,
                solution = r1.Verdict + (r1.Verdict == "AC" ? "" : ": " + r1.Message),
                alt = r2 == null ? null : r2.Verdict + (r2.Verdict == "AC" ? "" : ": " + r2.Message),
                starter = r3.Verdict,
            });
        }
        return report;
    }
}
