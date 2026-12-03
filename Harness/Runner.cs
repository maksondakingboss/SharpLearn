// SharpLearn: запускалка тестов для задач в формате "реализуй метод" (как на LeetCode)
// и для задач Exercism (тесты xUnit). Компилируется вместе с кодом ученика.
// Протокол: на stdin JSON со спецификацией, на stdout по одной JSON-строке на тест.
// SL_LINKED определен, когда подключены ListNode/TreeNode (Prelude.cs).
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

internal static class __SharpLearnRunner
{
    static TextWriter _out;
    const int StdoutCap = 4000;
    const int MaxNodes = 200_000;

    public static int Main()
    {
        _out = Console.Out;
        JsonElement spec;
        try
        {
            spec = JsonDocument.Parse(Console.In.ReadToEnd()).RootElement;
        }
        catch (Exception e)
        {
            Fatal("Внутренняя ошибка: не удалось прочитать спецификацию тестов: " + e.Message);
            return 2;
        }

        string kind = spec.GetProperty("kind").GetString();
        try
        {
            return kind switch
            {
                "function" => RunFunction(spec),
                "design" => RunDesign(spec),
                "xunit" => RunXunit(),
                _ => Fail("Неизвестный тип задачи: " + kind),
            };
        }
        finally
        {
            _out.Flush();
        }
    }

    static int Fail(string msg) { Fatal(msg); return 2; }

    static void Fatal(string message)
    {
        var o = new JsonObject { ["fatal"] = message };
        _out.WriteLine(o.ToJsonString());
        _out.Flush();
    }

    static void Emit(JsonObject o)
    {
        _out.WriteLine(o.ToJsonString());
        _out.Flush();
    }

    // ------------------------------------------------------------------ function

    static Type FindType(string name)
    {
        var asm = typeof(__SharpLearnRunner).Assembly;
        return asm.GetType(name) ?? asm.GetTypes().FirstOrDefault(t => t.Name == name);
    }

    static int RunFunction(JsonElement spec)
    {
        string className = spec.GetProperty("className").GetString();
        string methodName = spec.GetProperty("method").GetString();
        int paramCount = spec.GetProperty("paramCount").GetInt32();
        int outputParam = spec.TryGetProperty("outputParam", out var op) && op.ValueKind == JsonValueKind.Number ? op.GetInt32() : -1;
        string transform = spec.TryGetProperty("transform", out var tr) && tr.ValueKind == JsonValueKind.String ? tr.GetString() : null;

        var type = FindType(className);
        if (type == null) return Fail($"Не найден класс {className}. Не переименовывай его: проверка ищет класс с этим именем.");
        var method = type.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static)
            .Where(m => m.Name == methodName && m.DeclaringType == type)
            .OrderBy(m => m.GetParameters().Length == paramCount ? 0 : 1)
            .FirstOrDefault();
        if (method == null) return Fail($"В классе {className} не найден метод {methodName}. Проверь имя и не удаляй его.");
        if (method.GetParameters().Length != paramCount)
            return Fail($"Метод {methodName} должен принимать параметров: {paramCount}. Не меняй сигнатуру из заготовки.");

        int index = 0;
        foreach (var test in spec.GetProperty("tests").EnumerateArray())
        {
            var res = new JsonObject { ["i"] = index++ };
            object[] args;
            try
            {
                args = BuildArgs(method.GetParameters(), test, transform);
            }
            catch (Exception e)
            {
                res["ok"] = false;
                res["inputError"] = "Не удалось разобрать входные данные: " + e.Message;
                Emit(res);
                continue;
            }

            object instance = null;
            if (!method.IsStatic)
            {
                try { instance = Activator.CreateInstance(type, nonPublic: true); }
                catch (Exception e) { return Fail($"Не удалось создать {className}: {Unwrap(e).Message}"); }
            }

            var (ok, result, error, ms, stdout) = Invoke(() => method.Invoke(instance, args));
            res["ms"] = Math.Round(ms, 2);
            if (stdout.Length > 0) res["stdout"] = stdout;
            if (!ok)
            {
                res["ok"] = false;
                res["error"] = error;
            }
            else
            {
                res["ok"] = true;
                try
                {
                    res["result"] = outputParam >= 0
                        ? ToJsonTyped(args[outputParam], method.GetParameters()[outputParam].ParameterType)
                        : ToJsonTyped(result, method.ReturnType);
                }
                catch (Exception e)
                {
                    res["ok"] = false;
                    res["error"] = "Не удалось прочитать результат: " + e.Message;
                }
            }
            Emit(res);
        }
        return 0;
    }

    static object[] BuildArgs(ParameterInfo[] ps, JsonElement test, string transform)
    {
        var arr = test.GetProperty("args").EnumerateArray().ToArray();
#if SL_LINKED
        if (transform == "listCycle")
        {
            // [список, pos]: хвост списка указывает на узел с индексом pos (или -1)
            var head = (ListNode)FromJson(arr[0], typeof(ListNode));
            int pos = arr[1].GetInt32();
            if (pos >= 0 && head != null)
            {
                ListNode target = null, tail = head;
                int k = 0;
                for (var n = head; n != null; n = n.next, k++)
                {
                    if (k == pos) target = n;
                    tail = n;
                }
                tail.next = target;
            }
            return new object[] { head };
        }
#endif
        if (arr.Length != ps.Length)
            throw new ArgumentException($"ожидается значений: {ps.Length}, получено: {arr.Length}");
        var args = new object[ps.Length];
        for (int i = 0; i < ps.Length; i++)
            args[i] = FromJson(arr[i], ps[i].ParameterType);
        return args;
    }

    static (bool ok, object result, string error, double ms, string stdout) Invoke(Func<object> call)
    {
        var capture = new StringWriter();
        Console.SetOut(capture);
        var sw = Stopwatch.StartNew();
        object result = null;
        string error = null;
        try
        {
            result = call();
        }
        catch (Exception e)
        {
            error = Describe(Unwrap(e));
        }
        finally
        {
            sw.Stop();
            Console.SetOut(_out);
        }
        var text = capture.ToString();
        if (text.Length > StdoutCap) text = text[..StdoutCap] + "\n... (обрезано)";
        return (error == null, result, error, sw.Elapsed.TotalMilliseconds, text);
    }

    static Exception Unwrap(Exception e)
    {
        while (e is TargetInvocationException { InnerException: not null } t) e = t.InnerException;
        return e;
    }

    static string Describe(Exception e)
    {
        if (e.GetType().Name == "AssertFailedException") return e.Message;
        var sb = new StringBuilder();
        sb.Append(e.GetType().FullName).Append(": ").Append(e.Message);
        foreach (var line in (e.StackTrace ?? "").Split('\n'))
        {
            var l = line.Trim();
            if (l.Contains("__SharpLearnRunner") || l.Contains("System.Reflection") || l.Contains("System.RuntimeMethodHandle") || l.Contains("InvokeStub_")) continue;
            if (l.Length > 0) sb.Append('\n').Append("   ").Append(l);
        }
        return sb.ToString();
    }

    // ------------------------------------------------------------------ design

    static int RunDesign(JsonElement spec)
    {
        string className = spec.GetProperty("className").GetString();
        var type = FindType(className);
        if (type == null) return Fail($"Не найден класс {className}. Не переименовывай его.");

        int index = 0;
        foreach (var test in spec.GetProperty("tests").EnumerateArray())
        {
            var res = new JsonObject { ["i"] = index++ };
            var a = test.GetProperty("args").EnumerateArray().ToArray();
            var ops = a[0].EnumerateArray().Select(x => x.GetString()).ToArray();
            var opArgs = a[1].EnumerateArray().ToArray();
            var outputs = new JsonArray();
            object instance = null;
            var allStdout = new StringBuilder();
            double total = 0;
            string error = null;

            for (int k = 0; k < ops.Length && error == null; k++)
            {
                var argsJson = opArgs[k].EnumerateArray().ToArray();
                if (k == 0)
                {
                    var ctor = type.GetConstructors().FirstOrDefault(c => c.GetParameters().Length == argsJson.Length);
                    if (ctor == null) { error = $"Нет конструктора {className} с параметрами: {argsJson.Length}"; break; }
                    var cargs = Convert(ctor.GetParameters(), argsJson);
                    var (ok, obj, err, ms, so) = Invoke(() => ctor.Invoke(cargs));
                    total += ms; allStdout.Append(so);
                    if (!ok) { error = err; break; }
                    instance = obj;
                    outputs.Add(null);
                    continue;
                }
                string name = ops[k];
                var m = type.GetMethods(BindingFlags.Public | BindingFlags.Instance)
                    .FirstOrDefault(x => string.Equals(x.Name, name, StringComparison.OrdinalIgnoreCase) && x.GetParameters().Length == argsJson.Length);
                if (m == null) { error = $"В классе {className} нет метода {name} с параметрами: {argsJson.Length}"; break; }
                var margs = Convert(m.GetParameters(), argsJson);
                var (ok2, r, err2, ms2, so2) = Invoke(() => m.Invoke(instance, margs));
                total += ms2; allStdout.Append(so2);
                if (!ok2) { error = $"{name}(...): {err2}"; break; }
                outputs.Add(m.ReturnType == typeof(void) ? null : ToJsonTyped(r, m.ReturnType));
            }

            res["ms"] = Math.Round(total, 2);
            if (allStdout.Length > 0) res["stdout"] = allStdout.Length > StdoutCap ? allStdout.ToString(0, StdoutCap) : allStdout.ToString();
            if (error != null) { res["ok"] = false; res["error"] = error; }
            else { res["ok"] = true; res["result"] = outputs; }
            Emit(res);
        }
        return 0;
    }

    static object[] Convert(ParameterInfo[] ps, JsonElement[] values)
    {
        var r = new object[ps.Length];
        for (int i = 0; i < ps.Length; i++) r[i] = FromJson(values[i], ps[i].ParameterType);
        return r;
    }

    // ------------------------------------------------------------------ JSON <-> C#

    static object FromJson(JsonElement e, Type t)
    {
        var nullable = Nullable.GetUnderlyingType(t);
        if (nullable != null)
            return e.ValueKind == JsonValueKind.Null ? null : FromJson(e, nullable);
        if (e.ValueKind == JsonValueKind.Null && !t.IsValueType) return null;

        if (t == typeof(int)) return e.GetInt32();
        if (t == typeof(long)) return e.GetInt64();
        if (t == typeof(double)) return e.GetDouble();
        if (t == typeof(float)) return e.GetSingle();
        if (t == typeof(decimal)) return e.GetDecimal();
        if (t == typeof(bool)) return e.GetBoolean();
        if (t == typeof(string)) return e.GetString();
        if (t == typeof(char))
        {
            var s = e.GetString();
            if (string.IsNullOrEmpty(s)) throw new FormatException("пустой символ");
            return s[0];
        }
        if (t == typeof(object)) return JsonSerializer.Deserialize<object>(e.GetRawText());
#if SL_LINKED
        if (t == typeof(ListNode)) return BuildList(e);
        if (t == typeof(TreeNode)) return BuildTree(e);
#endif
        if (t.IsArray)
        {
            var et = t.GetElementType();
            var items = e.EnumerateArray().ToArray();
            var arr = Array.CreateInstance(et, items.Length);
            for (int i = 0; i < items.Length; i++) arr.SetValue(FromJson(items[i], et), i);
            return arr;
        }
        if (t.IsGenericType)
        {
            var def = t.GetGenericTypeDefinition();
            var args = t.GetGenericArguments();
            if (args.Length == 1 && (def == typeof(IList<>) || def == typeof(List<>) || def == typeof(IEnumerable<>) ||
                                     def == typeof(ICollection<>) || def == typeof(IReadOnlyList<>) || def == typeof(IReadOnlyCollection<>)))
            {
                var list = (System.Collections.IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(args[0]));
                foreach (var x in e.EnumerateArray()) list.Add(FromJson(x, args[0]));
                return list;
            }
        }
        throw new NotSupportedException("тип параметра " + t.Name + " не поддерживается проверкой");
    }

#if SL_LINKED
    static ListNode BuildList(JsonElement e)
    {
        ListNode dummy = new ListNode(), cur = dummy;
        foreach (var x in e.EnumerateArray())
        {
            cur.next = new ListNode(x.GetInt32());
            cur = cur.next;
        }
        return dummy.next;
    }

    static TreeNode BuildTree(JsonElement e)
    {
        var items = e.EnumerateArray().ToArray();
        if (items.Length == 0 || items[0].ValueKind == JsonValueKind.Null) return null;
        var root = new TreeNode(items[0].GetInt32());
        var queue = new Queue<TreeNode>();
        queue.Enqueue(root);
        int i = 1;
        while (queue.Count > 0 && i < items.Length)
        {
            var node = queue.Dequeue();
            if (i < items.Length && items[i].ValueKind != JsonValueKind.Null)
            {
                node.left = new TreeNode(items[i].GetInt32());
                queue.Enqueue(node.left);
            }
            i++;
            if (i < items.Length && items[i].ValueKind != JsonValueKind.Null)
            {
                node.right = new TreeNode(items[i].GetInt32());
                queue.Enqueue(node.right);
            }
            i++;
        }
        return root;
    }
#endif

    /// <summary>Пустой список или дерево LeetCode показывает как [], а не null.</summary>
    static JsonNode ToJsonTyped(object v, Type declared)
    {
#if SL_LINKED
        if (v == null && (declared == typeof(ListNode) || declared == typeof(TreeNode))) return new JsonArray();
#endif
        return ToJson(v);
    }

    static JsonNode ToJson(object v)
    {
        switch (v)
        {
            case null: return null;
            case bool b: return JsonValue.Create(b);
            case int i: return JsonValue.Create(i);
            case long l: return JsonValue.Create(l);
            case short s: return JsonValue.Create(s);
            case byte by: return JsonValue.Create(by);
            case uint ui: return JsonValue.Create(ui);
            case ulong ul: return JsonValue.Create(ul);
            case double d: return double.IsFinite(d) ? JsonValue.Create(d) : JsonValue.Create(d.ToString(CultureInfo.InvariantCulture));
            case float f: return JsonValue.Create((double)f);
            case decimal m: return JsonValue.Create(m);
            case char c: return JsonValue.Create(c.ToString());
            case string str: return JsonValue.Create(str);
#if SL_LINKED
            case ListNode ln:
            {
                var a = new JsonArray();
                int count = 0;
                for (var n = ln; n != null; n = n.next)
                {
                    if (++count > MaxNodes) throw new InvalidOperationException("в списке цикл или слишком много узлов");
                    a.Add(n.val);
                }
                return a;
            }
            case TreeNode tn:
            {
                var a = new List<JsonNode>();
                var q = new Queue<TreeNode>();
                q.Enqueue(tn);
                int count = 0;
                while (q.Count > 0)
                {
                    var n = q.Dequeue();
                    if (++count > MaxNodes * 2) throw new InvalidOperationException("в дереве цикл или слишком много узлов");
                    if (n == null) { a.Add(null); continue; }
                    a.Add(JsonValue.Create(n.val));
                    q.Enqueue(n.left);
                    q.Enqueue(n.right);
                }
                while (a.Count > 0 && a[^1] == null) a.RemoveAt(a.Count - 1);
                return new JsonArray(a.ToArray());
            }
#endif
            case System.Collections.IDictionary dict:
            {
                var o = new JsonObject();
                foreach (System.Collections.DictionaryEntry kv in dict) o[kv.Key.ToString()] = ToJson(kv.Value);
                return o;
            }
            case System.Collections.IEnumerable seq:
            {
                var a = new JsonArray();
                int count = 0;
                foreach (var x in seq)
                {
                    if (++count > MaxNodes * 5) throw new InvalidOperationException("слишком длинная последовательность");
                    a.Add(ToJson(x));
                }
                return a;
            }
            default:
                return JsonValue.Create(v.ToString());
        }
    }

    // ------------------------------------------------------------------ xunit

    static int RunXunit()
    {
#if !SL_XUNIT
        return Fail("Тесты xUnit не подключены.");
#else
        var asm = typeof(__SharpLearnRunner).Assembly;
        var tests = asm.GetTypes()
            .Where(t => t.IsClass && !t.IsAbstract)
            .SelectMany(t => t.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly)
                .Where(m => m.GetCustomAttribute<Xunit.FactAttribute>() != null)
                .Select(m => (t, m)))
            .OrderBy(x => x.m.MetadataToken)
            .ToList();
        if (tests.Count == 0) return Fail("Тесты не найдены.");

        int index = 0;
        foreach (var (t, m) in tests)
        {
            var res = new JsonObject { ["i"] = index++, ["name"] = m.Name };
            object instance = null;
            if (!m.IsStatic)
            {
                try { instance = Activator.CreateInstance(t); }
                catch (Exception e)
                {
                    res["ok"] = false;
                    res["error"] = Describe(Unwrap(e));
                    Emit(res);
                    continue;
                }
            }
            var (ok, result, error, ms, stdout) = Invoke(() =>
            {
                var r = m.Invoke(instance, null);
                if (r is Task task) task.GetAwaiter().GetResult();
                return null;
            });
            res["ms"] = Math.Round(ms, 2);
            if (stdout.Length > 0) res["stdout"] = stdout;
            res["ok"] = ok;
            if (!ok) res["error"] = error;
            Emit(res);
        }
        return 0;
#endif
    }
}
