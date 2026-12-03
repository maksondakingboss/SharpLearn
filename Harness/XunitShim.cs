// Мини-реализация xUnit для задач Exercism: атрибуты [Fact] и класс Assert.
// Сообщения об ошибках на русском, чтобы было понятно, что пошло не так.
global using Xunit;

using System.Collections;
using System.Globalization;
using System.Text.RegularExpressions;

namespace Xunit
{
    [AttributeUsage(AttributeTargets.Method)]
    public class FactAttribute : Attribute
    {
        public string Skip { get; set; }
        public string DisplayName { get; set; }
        public int Timeout { get; set; }
    }

    public class AssertFailedException : Exception
    {
        public AssertFailedException(string message) : base(message) { }
    }

    public static class Assert
    {
        static string Show(object v)
        {
            switch (v)
            {
                case null: return "null";
                case string s: return "\"" + s + "\"";
                case char c: return "'" + c + "'";
                case bool b: return b ? "true" : "false";
                case double d: return d.ToString("R", CultureInfo.InvariantCulture);
                case float f: return f.ToString("R", CultureInfo.InvariantCulture);
                case decimal m: return m.ToString(CultureInfo.InvariantCulture);
                case IDictionary dict:
                {
                    var parts = new List<string>();
                    foreach (DictionaryEntry kv in dict) parts.Add($"[{Show(kv.Key)}] = {Show(kv.Value)}");
                    return "{ " + string.Join(", ", parts) + " }";
                }
                case IEnumerable seq:
                {
                    var parts = new List<string>();
                    int n = 0;
                    foreach (var x in seq)
                    {
                        if (++n > 50) { parts.Add("..."); break; }
                        parts.Add(Show(x));
                    }
                    return "[" + string.Join(", ", parts) + "]";
                }
                default: return Convert.ToString(v, CultureInfo.InvariantCulture);
            }
        }

        static void Fail(string what, string details) => throw new AssertFailedException($"{what}\n{details}");

        static bool DeepEquals(object a, object b)
        {
            if (a == null || b == null) return a == null && b == null;
            if (a is string || b is string) return Equals(a, b);
            if (a is IDictionary da && b is IDictionary db)
            {
                if (da.Count != db.Count) return false;
                foreach (DictionaryEntry kv in da)
                {
                    if (!db.Contains(kv.Key) || !DeepEquals(kv.Value, db[kv.Key])) return false;
                }
                return true;
            }
            if (a is IEnumerable ea && b is IEnumerable eb && !(a is string))
            {
                var la = ea.Cast<object>().ToList();
                var lb = eb.Cast<object>().ToList();
                if (la.Count != lb.Count) return false;
                for (int i = 0; i < la.Count; i++)
                    if (!DeepEquals(la[i], lb[i])) return false;
                return true;
            }
            if (IsNumber(a) && IsNumber(b) && a.GetType() != b.GetType())
                return Convert.ToDecimal(a, CultureInfo.InvariantCulture) == Convert.ToDecimal(b, CultureInfo.InvariantCulture);
            return a.Equals(b);
        }

        static bool IsNumber(object o) => o is int or long or short or byte or uint or ulong or decimal or double or float;

        public static void Equal<T>(T expected, T actual)
        {
            if (!DeepEquals(expected, actual))
                Fail("Assert.Equal: значения не совпадают", $"Ожидалось: {Show(expected)}\nПолучено:  {Show(actual)}");
        }

        public static void Equal<T>(IEnumerable<T> expected, IEnumerable<T> actual)
        {
            if (!DeepEquals(expected, actual))
                Fail("Assert.Equal: коллекции не совпадают", $"Ожидалось: {Show(expected)}\nПолучено:  {Show(actual)}");
        }

        public static void Equal(string expected, string actual)
        {
            if (expected == actual) return;
            int i = 0;
            if (expected != null && actual != null)
                while (i < expected.Length && i < actual.Length && expected[i] == actual[i]) i++;
            Fail("Assert.Equal: строки не совпадают" + (expected != null && actual != null ? $" (первое отличие в позиции {i})" : ""),
                $"Ожидалось: {Show(expected)}\nПолучено:  {Show(actual)}");
        }

        public static void Equal(double expected, double actual, int precision)
        {
            if (Math.Round(expected, precision) != Math.Round(actual, precision))
                Fail($"Assert.Equal: числа не совпадают с точностью {precision} знаков",
                    $"Ожидалось: {Show(expected)}\nПолучено:  {Show(actual)}");
        }

        public static void Equal(decimal expected, decimal actual, int precision)
        {
            if (Math.Round(expected, precision) != Math.Round(actual, precision))
                Fail($"Assert.Equal: числа не совпадают с точностью {precision} знаков",
                    $"Ожидалось: {Show(expected)}\nПолучено:  {Show(actual)}");
        }

        public static void Equal(double expected, double actual, double tolerance)
        {
            if (Math.Abs(expected - actual) > tolerance)
                Fail($"Assert.Equal: числа отличаются больше чем на {tolerance}",
                    $"Ожидалось: {Show(expected)}\nПолучено:  {Show(actual)}");
        }

        public static void NotEqual<T>(T expected, T actual)
        {
            if (DeepEquals(expected, actual))
                Fail("Assert.NotEqual: значения не должны совпадать", $"Оба равны: {Show(actual)}");
        }

        public static void True(bool condition, string userMessage = null)
        {
            if (!condition) Fail("Assert.True: ожидалось true, получено false", userMessage ?? "");
        }

        public static void True(bool? condition, string userMessage = null)
        {
            if (condition != true) Fail($"Assert.True: ожидалось true, получено {Show(condition)}", userMessage ?? "");
        }

        public static void False(bool condition, string userMessage = null)
        {
            if (condition) Fail("Assert.False: ожидалось false, получено true", userMessage ?? "");
        }

        public static void False(bool? condition, string userMessage = null)
        {
            if (condition != false) Fail($"Assert.False: ожидалось false, получено {Show(condition)}", userMessage ?? "");
        }

        public static void Null(object value)
        {
            if (value != null) Fail("Assert.Null: ожидался null", $"Получено: {Show(value)}");
        }

        public static void NotNull(object value)
        {
            if (value == null) Fail("Assert.NotNull: значение не должно быть null", "");
        }

        public static void Empty(IEnumerable collection)
        {
            if (collection == null) Fail("Assert.Empty: коллекция равна null", "");
            if (collection.Cast<object>().Any()) Fail("Assert.Empty: коллекция должна быть пустой", $"Получено: {Show(collection)}");
        }

        public static void NotEmpty(IEnumerable collection)
        {
            if (collection == null || !collection.Cast<object>().Any()) Fail("Assert.NotEmpty: коллекция не должна быть пустой", "");
        }

        public static T Single<T>(IEnumerable<T> collection)
        {
            var list = collection.ToList();
            if (list.Count != 1) Fail("Assert.Single: ожидался ровно один элемент", $"Получено элементов: {list.Count}");
            return list[0];
        }

        public static void Contains<T>(T expected, IEnumerable<T> collection)
        {
            if (!collection.Any(x => DeepEquals(x, expected)))
                Fail("Assert.Contains: элемент не найден", $"Искали: {Show(expected)}\nВ коллекции: {Show(collection)}");
        }

        public static void Contains(string expectedSubstring, string actual)
        {
            if (actual == null || !actual.Contains(expectedSubstring))
                Fail("Assert.Contains: подстрока не найдена", $"Искали: {Show(expectedSubstring)}\nВ строке: {Show(actual)}");
        }

        public static void DoesNotContain<T>(T expected, IEnumerable<T> collection)
        {
            if (collection.Any(x => DeepEquals(x, expected)))
                Fail("Assert.DoesNotContain: элемента быть не должно", $"Найден: {Show(expected)}");
        }

        public static void Contains<T>(IEnumerable<T> collection, Predicate<T> filter)
        {
            if (!collection.Any(x => filter(x)))
                Fail("Assert.Contains: нет ни одного подходящего элемента", $"В коллекции: {Show(collection)}");
        }

        public static void DoesNotContain<T>(IEnumerable<T> collection, Predicate<T> filter)
        {
            var found = collection.Where(x => filter(x)).ToList();
            if (found.Count > 0)
                Fail("Assert.DoesNotContain: таких элементов быть не должно", $"Найдено: {Show(found)}");
        }

        public static void InRange<T>(T actual, T low, T high) where T : IComparable
        {
            if (actual.CompareTo(low) < 0 || actual.CompareTo(high) > 0)
                Fail("Assert.InRange: значение вне диапазона", $"Ожидалось от {Show(low)} до {Show(high)}\nПолучено: {Show(actual)}");
        }

        public static void Matches(string pattern, string actual)
        {
            if (actual == null || !Regex.IsMatch(actual, pattern))
                Fail("Assert.Matches: строка не подходит под шаблон", $"Шаблон: {pattern}\nСтрока: {Show(actual)}");
        }

        public static void All<T>(IEnumerable<T> collection, Action<T> action)
        {
            int i = 0;
            foreach (var x in collection)
            {
                try { action(x); }
                catch (AssertFailedException e) { Fail($"Assert.All: элемент {i} не прошел проверку", e.Message); }
                i++;
            }
        }

        public static T IsType<T>(object value)
        {
            if (value == null || value.GetType() != typeof(T))
                Fail($"Assert.IsType: ожидался тип {typeof(T).Name}", $"Получено: {value?.GetType().Name ?? "null"}");
            return (T)value;
        }

        public static T IsAssignableFrom<T>(object value)
        {
            if (value is not T t)
            {
                Fail($"Assert.IsAssignableFrom: ожидался тип {typeof(T).Name}", $"Получено: {value?.GetType().Name ?? "null"}");
                return default;
            }
            return t;
        }

        public static void Same(object expected, object actual)
        {
            if (!ReferenceEquals(expected, actual)) Fail("Assert.Same: ожидался тот же самый объект", "");
        }

        static T CheckThrows<T>(Exception thrown, bool exact) where T : Exception
        {
            if (thrown == null)
                Fail($"Assert.Throws: ожидалось исключение {typeof(T).Name}", "Но код выполнился без исключения.");
            bool match = exact ? thrown.GetType() == typeof(T) : thrown is T;
            if (!match)
                Fail($"Assert.Throws: ожидалось исключение {typeof(T).Name}", $"Получено: {thrown.GetType().Name}: {thrown.Message}");
            return (T)thrown;
        }

        static Exception Capture(Action a)
        {
            try { a(); return null; }
            catch (Exception e) { return e; }
        }

        public static T Throws<T>(Action testCode) where T : Exception => CheckThrows<T>(Capture(testCode), true);
        public static T Throws<T>(Func<object> testCode) where T : Exception => CheckThrows<T>(Capture(() => testCode()), true);
        public static T ThrowsAny<T>(Action testCode) where T : Exception => CheckThrows<T>(Capture(testCode), false);
        public static T ThrowsAny<T>(Func<object> testCode) where T : Exception => CheckThrows<T>(Capture(() => testCode()), false);

        public static async Task<T> ThrowsAsync<T>(Func<Task> testCode) where T : Exception
        {
            Exception thrown = null;
            try { await testCode(); }
            catch (Exception e) { thrown = e; }
            return CheckThrows<T>(thrown, true);
        }

        public static async Task<T> ThrowsAnyAsync<T>(Func<Task> testCode) where T : Exception
        {
            Exception thrown = null;
            try { await testCode(); }
            catch (Exception e) { thrown = e; }
            return CheckThrows<T>(thrown, false);
        }

        public static void NotSame(object expected, object actual)
        {
            if (ReferenceEquals(expected, actual)) Fail("Assert.NotSame: ожидались разные объекты", "");
        }
    }
}
