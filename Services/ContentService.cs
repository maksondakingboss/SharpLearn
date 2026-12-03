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
    public List<SourceLink> Links { get; set; } = new();
}

public sealed class SourceLink
{
    public string Title { get; set; }
    public string Url { get; set; }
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
}

public sealed class TestCase
{
    public string In { get; set; } = "";
    public string Out { get; set; } = "";
    public bool Sample { get; set; }
}

/// <summary>Загружает курс из папки Content (*.json, сортировка по имени файла).</summary>
public sealed class ContentService
{
    public static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web) { WriteIndented = true };

    readonly string _dir;
    readonly ILogger<ContentService> _log;
    List<CourseModule> _modules = new();
    Dictionary<string, Problem> _problems = new();
    Dictionary<string, Lesson> _lessons = new();
    Dictionary<string, string> _moduleOf = new();

    public ContentService(IWebHostEnvironment env, ILogger<ContentService> log)
    {
        _dir = Path.Combine(env.ContentRootPath, "Content");
        _log = log;
        Reload();
    }

    public IReadOnlyList<CourseModule> Modules => _modules;

    public void Reload()
    {
        var modules = new List<CourseModule>();
        if (Directory.Exists(_dir))
        {
            foreach (var file in Directory.GetFiles(_dir, "*.json").OrderBy(f => f, StringComparer.Ordinal))
            {
                try
                {
                    var m = JsonSerializer.Deserialize<CourseModule>(File.ReadAllText(file), Json);
                    if (m?.Id != null) modules.Add(m);
                }
                catch (Exception e)
                {
                    _log.LogError("Не удалось прочитать {File}: {Err}", file, e.Message);
                }
            }
        }
        _modules = modules;
        _problems = modules.SelectMany(m => m.Problems).ToDictionary(p => p.Id);
        _lessons = modules.SelectMany(m => m.Lessons).ToDictionary(l => l.Id);
        _moduleOf = modules.SelectMany(m => m.Lessons.Select(l => (l.Id, m.Id)).Concat(m.Problems.Select(p => (p.Id, m.Id))))
                           .ToDictionary(x => x.Item1, x => x.Item2);
        _log.LogInformation("Курс: {M} модулей, {L} уроков, {P} задач", modules.Count, _lessons.Count, _problems.Count);
    }

    public Problem GetProblem(string id) => id != null && _problems.TryGetValue(id, out var p) ? p : null;
    public Lesson GetLesson(string id) => id != null && _lessons.TryGetValue(id, out var l) ? l : null;
    public string ModuleOf(string id) => id != null && _moduleOf.TryGetValue(id, out var m) ? m : null;
}
