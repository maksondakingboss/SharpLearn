using System.Text.Json;

namespace SharpLearn.Services;

/// <summary>Раздел "Проект": пошаговый гайд, по которому ученик пишет свой Web API в отдельном репозитории.</summary>
public sealed class ProjectGuide
{
    public string Title { get; set; } = "Проект";
    public string Intro { get; set; } = "";
    public List<ProjectStep> Steps { get; set; } = new();
}

public sealed class ProjectStep
{
    public string Id { get; set; }
    public int Num { get; set; }
    public string Title { get; set; }
    public string Summary { get; set; }
    /// <summary>Теория и задание.</summary>
    public string Md { get; set; }
    /// <summary>Критерии готовности: короткий список для самопроверки.</summary>
    public List<string> Criteria { get; set; } = new();
    public List<string> Hints { get; set; } = new();
    public string Solution { get; set; }
    public List<SourceLink> Links { get; set; } = new();
    /// <summary>Шаг нельзя проверить по HTTP: ученик отмечает его сам.</summary>
    public bool Manual { get; set; }
    /// <summary>Решение открывается после всех подсказок (а не после неудачной проверки).</summary>
    public bool SolutionAfterHints { get; set; }
}

/// <summary>Состояние базы Warehouse. Ours: база создана кнопкой в SharpLearn, а не кем-то другим.</summary>
public sealed record WarehouseState(bool Exists, bool Ours, string Error);

/// <summary>Постоянная база проекта "Склад". В отличие от раздела SQL это не копия на один запуск.</summary>
public interface IWarehouseDb
{
    string Server { get; }
    Task<WarehouseState> StateAsync();
    Task CreateAsync();
    Task ResetAsync();
    /// <summary>Открывает соединение и запоминает данные, чтобы после проверки вернуть все как было.</summary>
    Task<IWarehouseSession> OpenAsync();
}

public interface IWarehouseSession : IAsyncDisposable
{
    Task<List<object[]>> RowsAsync(string sql, params (string Name, object Value)[] args);
    /// <summary>Возвращает данные к состоянию на момент OpenAsync. Результат: сколько старых строк пришлось исправить.</summary>
    Task<int> RestoreAsync();
}

/// <summary>Заглушка для сборки без Microsoft.Data.SqlClient.</summary>
public sealed class UnavailableWarehouseDb : IWarehouseDb
{
    const string Text = "Сервер собран без поддержки SQL Server. Собери проект обычной командой dotnet run.";
    public string Server => "";
    public Task<WarehouseState> StateAsync() => Task.FromResult(new WarehouseState(false, false, Text));
    public Task CreateAsync() => throw new InvalidOperationException(Text);
    public Task ResetAsync() => throw new InvalidOperationException(Text);
    public Task<IWarehouseSession> OpenAsync() => throw new InvalidOperationException(Text);
}

/// <summary>Одна проверка: что отправили, чего ждали, что получили. Status: ok | fail | skip.</summary>
public sealed record ProjectCheck(int Step, string Name, string Status, string Request, string Expected, string Actual, string Why);

/// <summary>Verdict: AC | WA | SE (проверка не состоялась: API не запущен, нет базы; попытка не считается).</summary>
public sealed record ProjectCheckResult(string Verdict, string Message, List<ProjectCheck> Checks);
