using System.Text.Encodings.Web;
using System.Text.Json;

namespace SharpLearn.Services;

public sealed class CourseModule
{
    public string Id { get; set; }
    public string Title { get; set; }
    public string Description { get; set; }
    public List<Lesson> Lessons { get; set; } = new();
    public List<Problem> Problems { get; set; } = new();
}

public sealed class Lesson
{
    public string Id { get; set; }
    public string Title { get; set; }
    public string Md { get; set; }
    public string Starter { get; set; }
    /// <summary>Язык заготовки урока: null (по разделу), "sql" или "csharp" (C# с доступом к учебной базе).</summary>
    public string Lang { get; set; }
    public List<SourceLink> Links { get; set; } = new();
    /// <summary>Задачи LeetCode, которые можно решить после урока.</summary>
    public List<LeetCodeRef> Leetcode { get; set; } = new();
}

public sealed class SourceLink
{
    public string Title { get; set; }
    public string Url { get; set; }
}

public sealed class LeetCodeRef
{
    public int Num { get; set; }
    public string Title { get; set; }
    public string Slug { get; set; }
    public string Difficulty { get; set; } = "Easy";
    public string Url => $"https://leetcode.com/problems/{Slug}/";
}

public sealed class ParamDef
{
    public string Name { get; set; }
    public string Type { get; set; }
}

public sealed class Problem
{
    public string Id { get; set; }
    public string Title { get; set; }
    public int Difficulty { get; set; } = 1;
    public string Statement { get; set; }
    public string InputFormat { get; set; }
    public string OutputFormat { get; set; }
    public string Notes { get; set; }
    public string Starter { get; set; }
    public List<string> Hints { get; set; } = new();
    public string Solution { get; set; }
    public string Checker { get; set; } = "lines"; // lines | tokens | float
    public double Eps { get; set; } = 1e-6;
    public int TimeLimitMs { get; set; } = 2000;
    public List<TestCase> Tests { get; set; } = new();

    // --- Раздел "Задачи" (формат LeetCode) и Exercism
    /// <summary>program (ввод/вывод) | function (метод) | design (класс с операциями) | xunit (Exercism)</summary>
    public string Kind { get; set; } = "program";
    public string Topic { get; set; }
    /// <summary>Модули курса, которые стоит пройти перед задачей.</summary>
    public List<string> Lessons { get; set; } = new();
    public LeetCodeRef Leetcode { get; set; }
    public string Constraints { get; set; }
    public string ClassName { get; set; } = "Solution";
    public string Method { get; set; }
    public List<ParamDef> Params { get; set; } = new();
    public string ReturnType { get; set; }
    /// <summary>exact | unordered | unorderedNested | float</summary>
    public string Compare { get; set; } = "exact";
    public string Transform { get; set; }
    public int? OutputParam { get; set; }
    public string TestsSource { get; set; }
    public string SourceUrl { get; set; }
    public string SourceName { get; set; }
    public string Section { get; set; } = "course"; // course | tasks | exercism | sql

    // --- Раздел SQL
    /// <summary>Второе эталонное решение другим способом: для самопроверки контента.</summary>
    public string Alt { get; set; }
    /// <summary>Важен ли порядок строк результата (в задаче требуется ORDER BY).</summary>
    public bool Ordered { get; set; }
    /// <summary>Запрещенные конструкции в решении (например, функция над столбцом в WHERE).</summary>
    public List<ForbidRule> Forbid { get; set; } = new();
    /// <summary>Задача на C# с доступом к учебной базе (ADO.NET, EF Core): тесты получают строку подключения из SL_DB.</summary>
    public bool Data { get; set; }

    public bool IsFunctionLike => Kind is "function" or "design";
    public CodeProfile Profile => Kind switch
    {
        "function" or "design" => CodeProfile.Function,
        "xunit" => Data ? CodeProfile.Data : CodeProfile.Xunit,
        _ => CodeProfile.Program
    };
}

public sealed class ForbidRule
{
    /// <summary>Регулярное выражение (без учета регистра), проверяется по коду без комментариев.</summary>
    public string Pattern { get; set; }
    public string Message { get; set; }
}

public sealed class TestCase
{
    public string In { get; set; } = "";
    public string Out { get; set; } = "";
    public bool Sample { get; set; }
    /// <summary>Аргументы метода (JSON-массив) для задач-функций.</summary>
    public JsonElement Args { get; set; }
    public JsonElement Expected { get; set; }
    /// <summary>Для Exercism и SQL: имя теста.</summary>
    public string Name { get; set; }
    /// <summary>SQL: скрипт, который выполняется перед решением (дополнительные данные).</summary>
    public string Setup { get; set; }
    /// <summary>SQL: проверочный запрос после решения (для INSERT/UPDATE/CREATE и т.п.).</summary>
    public string Check { get; set; }
}

public sealed class Topic
{
    public string Id { get; set; }
    public string Title { get; set; }
    public string Intro { get; set; }
    public List<string> Lessons { get; set; } = new();
}

public sealed class ProblemSet
{
    public string Title { get; set; }
    public string Intro { get; set; }
    public List<Topic> Topics { get; set; } = new();
    public List<Problem> Problems { get; set; } = new();
}

/// <summary>
/// Загружает контент: курс (Content/*.json), задачи в формате LeetCode (Tasks/*.json)
/// и задачи Exercism (Exercism/*.json).
/// </summary>
public sealed class ContentService
{
    public static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        WriteIndented = true,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    public static readonly JsonSerializerOptions Compact = new(JsonSerializerDefaults.Web)
    {
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };

    readonly string _root;
    readonly ILogger<ContentService> _log;
    List<CourseModule> _modules = new();
    ProblemSet _tasks = new();
    ProblemSet _exercism = new();
    List<CourseModule> _sqlModules = new();
    SqlDatabase _sqlDb = new();
    ProjectGuide _project = new();
    Dictionary<string, Problem> _problems = new();
    Dictionary<string, Lesson> _lessons = new();
    Dictionary<string, string> _moduleOf = new();

    public ContentService(IWebHostEnvironment env, ILogger<ContentService> log)
    {
        _root = env.ContentRootPath;
        _log = log;
        Reload();
    }

    public IReadOnlyList<CourseModule> Modules => _modules;
    public ProblemSet Tasks => _tasks;
    public ProblemSet Exercism => _exercism;
    /// <summary>Раздел SQL: модули с уроками и задачами (Sql/*.json) и учебная база (Sql/database.json).</summary>
    public IReadOnlyList<CourseModule> SqlModules => _sqlModules;
    public SqlDatabase SqlDb => _sqlDb;
    /// <summary>Раздел "Проект": шаги гайда (Project/guide.json).</summary>
    public ProjectGuide Project => _project;
    public ProjectStep GetStep(string id) => _project.Steps.FirstOrDefault(s => s.Id == id);

    public void Reload()
    {
        var modules = LoadAll<CourseModule>("Content").Where(m => m.Id != null).ToList();
        var tasks = Merge(LoadAll<ProblemSet>("Tasks"));
        var exercism = Merge(LoadAll<ProblemSet>("Exercism"));
        foreach (var p in tasks.Problems) p.Section = "tasks";
        foreach (var p in exercism.Problems) p.Section = "exercism";
        var sqlModules = LoadAll<CourseModule>("Sql").Where(m => m.Id != null).ToList();
        foreach (var p in sqlModules.SelectMany(m => m.Problems)) p.Section = "sql";
        var dbFile = Path.Combine(_root, "Sql", "database.json");
        var sqlDb = File.Exists(dbFile) ? JsonSerializer.Deserialize<SqlDatabase>(File.ReadAllText(dbFile), Json) : new SqlDatabase();

        _modules = modules;
        _tasks = tasks;
        _exercism = exercism;
        _sqlModules = sqlModules;
        _sqlDb = sqlDb;
        _project = LoadAll<ProjectGuide>("Project").FirstOrDefault() ?? new ProjectGuide();
        var allModules = modules.Concat(sqlModules).ToList();
        _problems = allModules.SelectMany(m => m.Problems).Concat(tasks.Problems).Concat(exercism.Problems)
            .GroupBy(p => p.Id).ToDictionary(g => g.Key, g => g.First());
        _lessons = allModules.SelectMany(m => m.Lessons).ToDictionary(l => l.Id);
        _moduleOf = allModules.SelectMany(m => m.Lessons.Select(l => (l.Id, m.Id)).Concat(m.Problems.Select(p => (p.Id, m.Id))))
                           .ToDictionary(x => x.Item1, x => x.Item2);
        _log.LogInformation("Курс: {M} модулей, {L} уроков, {P} задач; Задачи: {T}; Exercism: {E}; SQL: {S} задач",
            modules.Count, _lessons.Count, modules.Sum(m => m.Problems.Count), tasks.Problems.Count, exercism.Problems.Count,
            sqlModules.Sum(m => m.Problems.Count));
    }

    List<T> LoadAll<T>(string folder)
    {
        var list = new List<T>();
        var dir = Path.Combine(_root, folder);
        if (!Directory.Exists(dir)) return list;
        foreach (var file in Directory.GetFiles(dir, "*.json").OrderBy(f => f, StringComparer.Ordinal))
        {
            try
            {
                var item = JsonSerializer.Deserialize<T>(File.ReadAllText(file), Json);
                if (item != null) list.Add(item);
            }
            catch (Exception e)
            {
                _log.LogError("Не удалось прочитать {File}: {Err}", file, e.Message);
            }
        }
        return list;
    }

    static ProblemSet Merge(List<ProblemSet> sets)
    {
        var r = new ProblemSet();
        foreach (var s in sets)
        {
            r.Title ??= s.Title;
            r.Intro ??= s.Intro;
            r.Topics.AddRange(s.Topics);
            r.Problems.AddRange(s.Problems);
        }
        return r;
    }

    public Problem GetProblem(string id) => id != null && _problems.TryGetValue(id, out var p) ? p : null;
    public Lesson GetLesson(string id) => id != null && _lessons.TryGetValue(id, out var l) ? l : null;
    public string ModuleOf(string id) => id != null && _moduleOf.TryGetValue(id, out var m) ? m : null;
}
