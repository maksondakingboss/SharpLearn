using System.Collections.Concurrent;
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace SharpLearn.Services;

public sealed record CustomCaseDto(
    int Index, string Input, string Output, string Expected, bool? Match,
    string Error, string Stdout, double Ms);

public sealed record CustomRunDto(
    string Status, string Message, List<DiagnosticDto> Diagnostics, List<CustomCaseDto> Cases, string Stderr, string Hint);

/// <summary>
/// Проверка задач "реализуй метод" (LeetCode) и Exercism (xUnit):
/// код ученика компилируется вместе с Harness/Runner.cs, тесты идут через stdin.
/// </summary>
public sealed class FunctionJudge(CompilerService compiler, RunnerService runner)
{
    readonly ConcurrentDictionary<string, string> _referenceDlls = new();

    // ------------------------------------------------------------------ Проверка (Отправить)

    /// <param name="env">Переменные окружения для запуска (для задач с базой: строка подключения SL_DB).</param>
    public async Task<SubmitResultDto> JudgeAsync(Problem p, string code, IReadOnlyDictionary<string, string> env = null)
    {
        var compiled = compiler.Compile(p.Profile, code, p.TestsSource);
        if (!compiled.Success)
            return new SubmitResultDto("CE", 0, 0, p.Tests.Count, compiled.Diagnostics, new(),
                "Ошибка компиляции: исправь ошибки, отмеченные в редакторе.");

        var spec = BuildSpec(p, p.Tests.Select(t => t.Args));
        var (lines, outcome, fatal) = await RunHarness(compiled.Assembly, spec, p, env);
        if (fatal != null)
            return new SubmitResultDto("CE", 0, 0, p.Tests.Count, compiled.Diagnostics, new(), fatal);

        int total = p.Kind == "xunit" ? Math.Max(lines.Count, p.Tests.Count) : p.Tests.Count;
        var results = new List<TestResultDto>();
        bool brokenSeen = false;
        for (int i = 0; i < total; i++)
        {
            var t = i < p.Tests.Count ? p.Tests[i] : null;
            bool sample = t?.Sample ?? false;
            var line = lines.FirstOrDefault(l => (int)l["i"] == i);
            string name = p.Kind == "xunit" ? Humanize((string)line?["name"] ?? t?.Name ?? $"Тест {i + 1}") : null;

            if (line == null)
            {
                // Процесс прервался на этом тесте
                string v = brokenSeen ? "SKIP" : outcome.Status switch { "tle" => "TLE", "ole" => "OLE", _ => "RE" };
                results.Add(new TestResultDto(i, v, 0, sample,
                    sample ? FormatArgs(p, t) : null, sample ? Compact(t.Expected) : null, null,
                    brokenSeen ? null : Trunc(outcome.Stderr, 3000),
                    brokenSeen ? "Не запускался: проверка остановилась на предыдущем тесте." : outcome.Hint) { Name = name });
                brokenSeen = true;
                continue;
            }

            double ms = line["ms"] is JsonNode msn ? (double)msn : 0;
            string stdout = (string)line["stdout"];
            bool ok = line["ok"] is JsonNode okn && (bool)okn;
            string verdict, error = (string)line["error"] ?? (string)line["inputError"], actual = null;
            if (!ok)
            {
                verdict = error != null && error.StartsWith("Assert.") ? "WA" : "RE";
            }
            else if (p.Kind == "xunit")
            {
                verdict = "AC";
            }
            else
            {
                var res = line["result"];
                actual = res?.ToJsonString(ContentService.Compact) ?? "null";
                verdict = JsonCompare.Equal(JsonNode.Parse(t.Expected.GetRawText()), res, p.Compare, 1e-5) ? "AC" : "WA";
            }
            if (verdict == "AC" && ms > p.TimeLimitMs) verdict = "TLE";

            bool show = sample || p.Kind == "xunit";
            results.Add(new TestResultDto(i, verdict, (long)Math.Round(ms), sample,
                show && t?.Args.ValueKind == JsonValueKind.Array ? FormatArgs(p, t) : null,
                show && t != null && t.Expected.ValueKind != JsonValueKind.Undefined ? Compact(t.Expected) : null,
                show ? actual : null,
                error,
                verdict == "RE" ? RunnerService.ExplainErrorText(error) : null)
            { Name = name, Stdout = sample ? stdout : null });
        }

        int passed = results.Count(r => r.Verdict == "AC");
        int score = total == 0 ? 0 : (int)Math.Round(100.0 * passed / total);
        var firstBad = results.FirstOrDefault(r => r.Verdict != "AC");
        var verdictAll = firstBad?.Verdict ?? "AC";
        string where = firstBad == null ? "" : firstBad.Name != null ? $" в тесте \"{firstBad.Name}\"" : $" на тесте {firstBad.Index + 1}";
        var msg = verdictAll switch
        {
            "AC" => "Принято! Все тесты пройдены.",
            "WA" => "Неправильный ответ" + where + ".",
            "TLE" => "Превышено время" + where + ".",
            "RE" => "Ошибка во время выполнения" + where + ".",
            "OLE" => "Слишком большой вывод" + where + ".",
            _ => ""
        };
        return new SubmitResultDto(verdictAll, score, passed, total, compiled.Diagnostics, results, msg);
    }

    // ------------------------------------------------------------------ Свой запуск (Запустить)

    public async Task<CustomRunDto> RunCustomAsync(Problem p, string code, string input)
    {
        List<JsonElement> cases;
        try
        {
            cases = ParseCases(p, input);
        }
        catch (Exception e)
        {
            return new CustomRunDto("input", e.Message, new(), new(), null, null);
        }
        if (cases.Count == 0)
            return new CustomRunDto("input", "Поле \"Тесткейсы\" пустое. Каждое значение на своей строке, как на LeetCode.", new(), new(), null, null);

        var compiled = compiler.Compile(p.Profile, code, null, debug: true);
        if (!compiled.Success)
            return new CustomRunDto("ce", "Ошибка компиляции", compiled.Diagnostics, new(), null, null);

        var spec = BuildSpec(p, cases);
        var userTask = RunHarness(compiled.Assembly, spec, p);
        var refTask = RunReference(p, spec);
        await Task.WhenAll(userTask, refTask);
        var (lines, outcome, fatal) = userTask.Result;
        if (fatal != null)
            return new CustomRunDto("ce", fatal, compiled.Diagnostics, new(), null, null);
        var refLines = refTask.Result;

        var list = new List<CustomCaseDto>();
        for (int i = 0; i < cases.Count; i++)
        {
            var fake = new TestCase { Args = cases[i] };
            var line = lines.FirstOrDefault(l => (int)l["i"] == i);
            var rl = refLines?.FirstOrDefault(l => (int)l["i"] == i);
            string expected = rl != null && rl["ok"] is JsonNode rok && (bool)rok ? rl["result"]?.ToJsonString(ContentService.Compact) ?? "null" : null;
            string refError = rl != null && rl["ok"] is JsonNode rok2 && !(bool)rok2 ? (string)rl["inputError"] ?? (string)rl["error"] : null;
            if (line == null)
            {
                list.Add(new CustomCaseDto(i, FormatArgs(p, fake), null, expected, false,
                    outcome.Status == "tle" ? "Превышено время (бесконечный цикл?)" : Trunc(outcome.Stderr, 3000), null, 0));
                continue;
            }
            bool ok = line["ok"] is JsonNode okn && (bool)okn;
            string output = ok ? line["result"]?.ToJsonString(ContentService.Compact) ?? "null" : null;
            bool? match = ok && expected != null
                ? JsonCompare.Equal(JsonNode.Parse(expected), line["result"], p.Compare, 1e-5)
                : null;
            string error = (string)line["inputError"] ?? (string)line["error"];
            if (error == null && refError != null && expected == null) error = "Эталонное решение не смогло обработать этот ввод: " + refError;
            list.Add(new CustomCaseDto(i, FormatArgs(p, fake), output, expected, match, error,
                (string)line["stdout"], line["ms"] is JsonNode m ? (double)m : 0));
        }
        return new CustomRunDto("ok", null, compiled.Diagnostics, list, null, null);
    }

    async Task<List<JsonObject>> RunReference(Problem p, string spec)
    {
        try
        {
            var dll = _referenceDlls.GetOrAdd(p.Id, _ =>
            {
                var c = compiler.Compile(p.Profile, p.Solution, null);
                return c.Success ? runner.Prepare(c.Assembly) : null;
            });
            if (dll == null || !File.Exists(dll)) return null;
            var r = await runner.RunAsync(dll, spec, p.TimeLimitMs + 3000);
            return ParseLines(r.Stdout);
        }
        catch { return null; }
    }

    // ------------------------------------------------------------------ Общее

    async Task<(List<JsonObject> lines, RunOutcome outcome, string fatal)> RunHarness(byte[] asm, string spec, Problem p,
        IReadOnlyDictionary<string, string> env = null)
    {
        var dll = runner.Prepare(asm);
        try
        {
            int limit = Math.Min(30000, p.TimeLimitMs + 3000);
            var outcome = await runner.RunAsync(dll, spec, limit, env, host: CompilerService.NeedsHost(p.Profile));
            var lines = ParseLines(outcome.Stdout);
            var fatal = lines.Select(l => (string)l["fatal"]).FirstOrDefault(f => f != null);
            return (lines.Where(l => l["i"] != null).ToList(), outcome, fatal);
        }
        finally
        {
            runner.Cleanup(dll);
        }
    }

    static List<JsonObject> ParseLines(string stdout)
    {
        var list = new List<JsonObject>();
        foreach (var raw in (stdout ?? "").Split('\n'))
        {
            var line = raw.Trim();
            if (line.Length == 0 || line[0] != '{') continue;
            try
            {
                if (JsonNode.Parse(line) is JsonObject o) list.Add(o);
            }
            catch { /* строка от программы, не от запускалки */ }
        }
        return list;
    }

    static string BuildSpec(Problem p, IEnumerable<JsonElement> argsList)
    {
        var tests = new JsonArray();
        foreach (var a in argsList)
            tests.Add(new JsonObject { ["args"] = a.ValueKind == JsonValueKind.Undefined ? new JsonArray() : JsonNode.Parse(a.GetRawText()) });
        var spec = new JsonObject
        {
            ["kind"] = p.Kind,
            ["className"] = p.ClassName,
            ["method"] = p.Method,
            ["paramCount"] = p.Params.Count,
            ["outputParam"] = p.OutputParam,
            ["transform"] = p.Transform,
            ["tests"] = tests,
        };
        return spec.ToJsonString();
    }

    /// <summary>Тесткейсы в формате LeetCode: по одному значению на строку, параметры по порядку.</summary>
    static List<JsonElement> ParseCases(Problem p, string input)
    {
        var values = new List<JsonElement>();
        int lineNo = 0;
        foreach (var raw in (input ?? "").Replace("\r\n", "\n").Split('\n'))
        {
            lineNo++;
            var line = raw.Trim();
            if (line.Length == 0) continue;
            // Разрешаем "nums = [1,2]" как в описании примера
            int eq = line.IndexOf('=');
            if (eq > 0 && System.Text.RegularExpressions.Regex.IsMatch(line[..eq].Trim(), @"^[A-Za-z_]\w*$"))
                line = line[(eq + 1)..].Trim();
            try
            {
                values.Add(JsonDocument.Parse(line).RootElement.Clone());
            }
            catch
            {
                throw new FormatException($"Строка {lineNo}: не удалось прочитать значение \"{Trunc(line, 60)}\". " +
                    "Пиши как на LeetCode: числа 5, строки в кавычках \"abc\", массивы [1,2,3], true/false.");
            }
        }
        int per = p.Kind == "design" ? 2 : p.Transform == "listCycle" ? 2 : p.Params.Count;
        if (per == 0) throw new FormatException("У задачи нет параметров.");
        if (values.Count % per != 0)
            throw new FormatException($"Значений {values.Count}, а на один тесткейс нужно {per} (по строке на каждый параметр).");
        var cases = new List<JsonElement>();
        for (int i = 0; i < values.Count; i += per)
        {
            var arr = new JsonArray(values.Skip(i).Take(per).Select(v => JsonNode.Parse(v.GetRawText())).ToArray());
            cases.Add(JsonDocument.Parse(arr.ToJsonString()).RootElement.Clone());
        }
        if (cases.Count > 30) throw new FormatException("Слишком много тесткейсов за раз (максимум 30).");
        return cases;
    }

    /// <summary>"nums = [2,7,11,15]\ntarget = 9" как в условии на LeetCode.</summary>
    public static string FormatArgs(Problem p, TestCase t)
    {
        if (t == null || t.Args.ValueKind != JsonValueKind.Array) return null;
        var a = t.Args.EnumerateArray().ToArray();
        var names = p.Kind == "design" ? new[] { "operations", "arguments" }
            : p.Transform == "listCycle" ? new[] { p.Params.FirstOrDefault()?.Name ?? "head", "pos" }
            : p.Params.Select(x => x.Name).ToArray();
        return string.Join("\n", a.Select((v, i) => $"{(i < names.Length ? names[i] : "arg" + i)} = {Compact(v)}"));
    }

    /// <summary>Значения по строкам для поля "Тесткейсы".</summary>
    public static string RawArgs(TestCase t) =>
        t.Args.ValueKind == JsonValueKind.Array ? string.Join("\n", t.Args.EnumerateArray().Select(Compact)) : "";

    public static string Compact(JsonElement e) =>
        e.ValueKind == JsonValueKind.Undefined ? null : JsonSerializer.Serialize(e, ContentService.Compact);

    static string Trunc(string s, int n) => s == null ? null : s.Length <= n ? s : s[..n] + "...";

    static string Humanize(string name) => name.Replace('_', ' ');
}

/// <summary>Сравнение ответов: точное, без учета порядка, с допуском для дробных.</summary>
public static class JsonCompare
{
    public static bool Equal(JsonNode expected, JsonNode actual, string mode, double eps)
    {
        switch (mode)
        {
            case "unordered":
                return SortedEqual(expected, actual, eps, nested: false);
            case "unorderedNested":
                return SortedEqual(expected, actual, eps, nested: true);
            default:
                return Deep(expected, actual, mode == "float" ? eps : 0);
        }
    }

    static bool SortedEqual(JsonNode a, JsonNode b, double eps, bool nested)
    {
        if (a is not JsonArray aa || b is not JsonArray bb) return Deep(a, b, eps);
        if (aa.Count != bb.Count) return false;
        var la = aa.Select(x => Canon(x, nested)).OrderBy(x => x, StringComparer.Ordinal).ToList();
        var lb = bb.Select(x => Canon(x, nested)).OrderBy(x => x, StringComparer.Ordinal).ToList();
        return la.SequenceEqual(lb);
    }

    static string Canon(JsonNode n, bool sortInner)
    {
        if (n is JsonArray arr && sortInner)
            return "[" + string.Join(",", arr.Select(x => Canon(x, false)).OrderBy(x => x, StringComparer.Ordinal)) + "]";
        if (n is JsonValue v && v.TryGetValue<double>(out var d))
            return d.ToString("R", CultureInfo.InvariantCulture);
        return n?.ToJsonString() ?? "null";
    }

    static bool Deep(JsonNode a, JsonNode b, double eps)
    {
        if (a == null || b == null) return a == null && b == null;
        if (a is JsonArray aa)
        {
            if (b is not JsonArray bb || aa.Count != bb.Count) return false;
            for (int i = 0; i < aa.Count; i++)
                if (!Deep(aa[i], bb[i], eps)) return false;
            return true;
        }
        if (a is JsonObject ao)
        {
            if (b is not JsonObject bo || ao.Count != bo.Count) return false;
            foreach (var (k, v) in ao)
                if (!bo.TryGetPropertyValue(k, out var bv) || !Deep(v, bv, eps)) return false;
            return true;
        }
        var va = (JsonValue)a;
        if (b is not JsonValue vb) return false;
        var ka = va.GetValueKind();
        var kb = vb.GetValueKind();
        if (ka == JsonValueKind.Number && kb == JsonValueKind.Number)
        {
            double x = va.GetValue<double>(), y = vb.GetValue<double>();
            if (eps > 0) return Math.Abs(x - y) <= eps * Math.Max(1, Math.Abs(x));
            if (va.TryGetValue<long>(out var lx) && vb.TryGetValue<long>(out var ly)) return lx == ly;
            return x == y;
        }
        if (ka != kb) return false;
        return a.ToJsonString() == b.ToJsonString();
    }
}
