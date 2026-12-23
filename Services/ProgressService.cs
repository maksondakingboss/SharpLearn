using System.Text.Json;

namespace SharpLearn.Services;

public sealed class ProgressData
{
    public Dictionary<string, ProblemProgress> Problems { get; set; } = new();
    public HashSet<string> LessonsRead { get; set; } = new();
    /// <summary>Номера задач LeetCode, отмеченных как решенные на самом LeetCode.</summary>
    public HashSet<int> LeetcodeSolved { get; set; } = new();
    public Dictionary<string, string> Drafts { get; set; } = new();
    public Dictionary<string, string> Settings { get; set; } = new();
    /// <summary>Раздел "Проект": сколько подсказок открыто в каждом шаге.</summary>
    public Dictionary<string, int> ProjectHints { get; set; } = new();
}

public sealed class ProblemProgress
{
    public string Status { get; set; } = "attempted"; // attempted | solved
    public int Attempts { get; set; }
    public int BestScore { get; set; }
    public DateTime? SolvedAt { get; set; }
    public List<AttemptInfo> History { get; set; } = new();
}

public sealed class AttemptInfo
{
    public DateTime At { get; set; }
    public string Verdict { get; set; }
    public int Score { get; set; }
    public string Code { get; set; }
}

/// <summary>Прогресс хранится в data/progress.json рядом с проектом.</summary>
public sealed class ProgressService
{
    readonly string _file;
    readonly object _lock = new();
    readonly ProgressData _data;
    Timer _saveTimer;

    public ProgressService(IWebHostEnvironment env)
    {
        var dir = Path.Combine(env.ContentRootPath, "data");
        Directory.CreateDirectory(dir);
        _file = Path.Combine(dir, "progress.json");
        _data = Load();
    }

    ProgressData Load()
    {
        try
        {
            if (File.Exists(_file))
                return JsonSerializer.Deserialize<ProgressData>(File.ReadAllText(_file), ContentService.Json) ?? new();
        }
        catch
        {
            // Битый файл не теряем: откладываем копию
            try { File.Copy(_file, _file + ".broken-" + DateTime.Now.ToString("yyyyMMdd-HHmmss"), true); } catch { }
        }
        return new ProgressData();
    }

    public T Read<T>(Func<ProgressData, T> f)
    {
        lock (_lock) return f(_data);
    }

    public void Update(Action<ProgressData> f, bool saveNow = true)
    {
        lock (_lock)
        {
            f(_data);
            if (saveNow) SaveLocked();
            else
            {
                _saveTimer?.Dispose();
                _saveTimer = new Timer(_ => { lock (_lock) SaveLocked(); }, null, 1500, Timeout.Infinite);
            }
        }
    }

    void SaveLocked()
    {
        var tmp = _file + ".tmp";
        File.WriteAllText(tmp, JsonSerializer.Serialize(_data, ContentService.Json));
        File.Move(tmp, _file, overwrite: true);
    }

    public void Flush()
    {
        lock (_lock)
        {
            _saveTimer?.Dispose();
            SaveLocked();
        }
    }
}
