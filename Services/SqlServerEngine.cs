using System.Diagnostics;
using Microsoft.Data.SqlClient;

namespace SharpLearn.Services;

/// <summary>
/// Выполнение SQL на SQL Server (по умолчанию LocalDB). Учебная база один раз создается из схемы и данных,
/// сохраняется в резервную копию (.bak), и каждый запуск получает свою свежую копию через RESTORE.
/// Так любые INSERT, DROP и транзакции ученика не портят базу для следующих запусков.
/// </summary>
public sealed class SqlServerEngine : ISqlEngine
{
    const string DefaultServer = @"(localdb)\MSSQLLocalDB";
    const int CommandTimeoutSec = 10;
    const int MaxRows = 1000;

    readonly ContentService _content;
    readonly ProgressService _progress;
    readonly ILogger<SqlServerEngine> _log;
    readonly string _dir;
    readonly SemaphoreSlim _templateLock = new(1, 1);
    readonly SemaphoreSlim _runGate = new(2, 2);
    string _readyBackup;
    string _status = "SQL Server еще не использовался";

    public SqlServerEngine(ContentService content, ProgressService progress, IWebHostEnvironment env, ILogger<SqlServerEngine> log)
    {
        _content = content;
        _progress = progress;
        _log = log;
        _dir = Path.Combine(env.ContentRootPath, "data", "sql");
        Directory.CreateDirectory(_dir);
    }

    public bool Available => true;
    public string Status => _status;

    string Server => _progress.Read(pd => pd.Settings.GetValueOrDefault("sqlServer")) is { Length: > 0 } s ? s : DefaultServer;

    string ConnectionString(string database, bool pooling) => new SqlConnectionStringBuilder
    {
        DataSource = Server,
        InitialCatalog = database,
        IntegratedSecurity = true,
        TrustServerCertificate = true,
        ConnectTimeout = 60,          // первый запуск LocalDB может занять несколько секунд
        Pooling = pooling,
        ApplicationName = "SharpLearn",
    }.ConnectionString;

    static string Quote(string path) => path.Replace("'", "''");

    async Task ExecMasterAsync(string sql, CancellationToken ct, int timeoutSec = 120)
    {
        await using var conn = new SqlConnection(ConnectionString("master", pooling: true));
        await conn.OpenAsync(ct);
        await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = timeoutSec };
        await cmd.ExecuteNonQueryAsync(ct);
    }

    /// <summary>Создает (один раз) резервную копию учебной базы для текущей схемы и данных.</summary>
    async Task<string> EnsureTemplateAsync(CancellationToken ct)
    {
        var db = _content.SqlDb;
        var backup = Path.Combine(_dir, $"template-{db.Hash}.bak");
        if (_readyBackup == backup && File.Exists(backup)) return backup;
        await _templateLock.WaitAsync(ct);
        try
        {
            if (File.Exists(backup)) { _readyBackup = backup; return backup; }
            var sw = Stopwatch.StartNew();
            await CleanupLeftoversAsync(ct);
            var name = "SL_tpl_" + db.Hash;
            var mdf = Path.Combine(_dir, name + ".mdf");
            var ldf = Path.Combine(_dir, name + "_log.ldf");
            await ExecMasterAsync($"IF DB_ID('{name}') IS NOT NULL BEGIN ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}]; END", ct);
            foreach (var f in new[] { mdf, ldf }) if (File.Exists(f)) File.Delete(f);
            await ExecMasterAsync($"CREATE DATABASE [{name}] ON (NAME = SL_data, FILENAME = '{Quote(mdf)}') LOG ON (NAME = SL_log, FILENAME = '{Quote(ldf)}')", ct);
            try
            {
                await using (var conn = new SqlConnection(ConnectionString(name, pooling: false)))
                {
                    await conn.OpenAsync(ct);
                    foreach (var script in new[] { db.Schema, db.Seed })
                        foreach (var (sql, _) in SqlCore.SplitBatches(script))
                        {
                            await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = 120 };
                            await cmd.ExecuteNonQueryAsync(ct);
                        }
                }
                await ExecMasterAsync($"BACKUP DATABASE [{name}] TO DISK = '{Quote(backup)}' WITH INIT, FORMAT", ct);
            }
            finally
            {
                await ExecMasterAsync($"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}];", CancellationToken.None);
            }
            foreach (var old in Directory.GetFiles(_dir, "template-*.bak").Where(f => f != backup)) File.Delete(old);
            _readyBackup = backup;
            _status = $"SQL Server: {Server}";
            _log.LogInformation("Учебная база SQL подготовлена за {Ms} мс", sw.ElapsedMilliseconds);
            return backup;
        }
        finally { _templateLock.Release(); }
    }

    /// <summary>Удаляет копии базы, оставшиеся после аварийной остановки.</summary>
    async Task CleanupLeftoversAsync(CancellationToken ct)
    {
        await ExecMasterAsync(@"
DECLARE @sql NVARCHAR(MAX) = N'';
SELECT @sql += N'ALTER DATABASE ' + QUOTENAME(name) + N' SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE ' + QUOTENAME(name) + N'; '
FROM sys.databases WHERE name LIKE N'SL[_]run[_]%';
EXEC sp_executesql @sql;", ct);
        foreach (var f in Directory.GetFiles(_dir, "SL_run_*")) { try { File.Delete(f); } catch { } }
    }

    public Task<SqlRunResult> RunAsync(IReadOnlyList<string> scripts, CancellationToken ct = default) =>
        RunCoreAsync(scripts, null, ct);

    public Task<SqlRunResult> RunWithAsync(string setup, Func<string, Task> body, CancellationToken ct = default) =>
        RunCoreAsync(new[] { setup }, body, ct);

    async Task<SqlRunResult> RunCoreAsync(IReadOnlyList<string> scripts, Func<string, Task> body, CancellationToken ct)
    {
        string backup;
        try
        {
            backup = await EnsureTemplateAsync(ct);
        }
        catch (Exception e)
        {
            _status = $"Не удалось подключиться к SQL Server ({Server}): {e.Message}";
            _log.LogWarning("SQL Server недоступен: {Err}", e.Message);
            return new SqlRunResult { EngineError = _status + "\nПроверь, что установлен SQL Server Express LocalDB (команда sqllocaldb info), или укажи другой сервер в настройках." };
        }

        await _runGate.WaitAsync(ct);
        var name = "SL_run_" + Guid.NewGuid().ToString("N")[..12];
        try
        {
            var mdf = Path.Combine(_dir, name + ".mdf");
            var ldf = Path.Combine(_dir, name + "_log.ldf");
            await ExecMasterAsync($"RESTORE DATABASE [{name}] FROM DISK = '{Quote(backup)}' WITH MOVE 'SL_data' TO '{Quote(mdf)}', MOVE 'SL_log' TO '{Quote(ldf)}', RECOVERY", ct);
            var result = new SqlRunResult();
            await using var conn = new SqlConnection(ConnectionString(name, pooling: false));
            await conn.OpenAsync(ct);
            _status = $"SQL Server: {Server}";
            bool ok = true;
            foreach (var script in scripts)
            {
                if (script == null) { result.Steps.Add(null); continue; }
                var step = await ExecuteScriptAsync(conn, script, ct);
                result.Steps.Add(step);
                if (!step.Ok) { ok = false; break; }
            }
            if (ok && body != null)
            {
                await conn.CloseAsync();
                await body(ConnectionString(name, pooling: false));
            }
            return result;
        }
        catch (Exception e)
        {
            return new SqlRunResult { EngineError = "Ошибка SQL Server при подготовке копии базы: " + e.Message };
        }
        finally
        {
            try { await ExecMasterAsync($"IF DB_ID('{name}') IS NOT NULL BEGIN ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}]; END", CancellationToken.None); }
            catch (Exception e) { _log.LogWarning("Не удалось удалить {Db}: {Err}", name, e.Message); }
            _runGate.Release();
        }
    }

    static async Task<SqlScriptResult> ExecuteScriptAsync(SqlConnection conn, string script, CancellationToken ct)
    {
        var res = new SqlScriptResult();
        var sw = Stopwatch.StartNew();
        void OnInfo(object s, SqlInfoMessageEventArgs e) { foreach (SqlError err in e.Errors) res.Messages.Add(err.Message); }
        conn.InfoMessage += OnInfo;
        try
        {
            foreach (var (sql, startLine) in SqlCore.SplitBatches(script))
            {
                try
                {
                    await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = CommandTimeoutSec };
                    await using var reader = await cmd.ExecuteReaderAsync(ct);
                    do
                    {
                        if (reader.FieldCount == 0)
                        {
                            if (reader.RecordsAffected >= 0) { }
                            continue;
                        }
                        var set = new SqlResultSet();
                        for (int i = 0; i < reader.FieldCount; i++)
                            set.Columns.Add(string.IsNullOrEmpty(reader.GetName(i)) ? "(без имени)" : reader.GetName(i));
                        while (await reader.ReadAsync(ct))
                        {
                            set.RowCount++;
                            var values = new object[reader.FieldCount];
                            reader.GetValues(values);
                            set.Keys.Add(values.Select(SqlCore.Key).ToArray());
                            if (set.Rows.Count < MaxRows) set.Rows.Add(values.Select(SqlCore.Display).ToArray());
                            else set.Truncated = true;
                        }
                        res.Sets.Add(set);
                    } while (await reader.NextResultAsync(ct));
                    if (reader.RecordsAffected > 0) res.Messages.Add($"Затронуто строк: {reader.RecordsAffected}");
                }
                catch (SqlException e) when (e.Number == -2)
                {
                    res.TimedOut = true;
                    res.Error = $"Превышено время выполнения ({CommandTimeoutSec} с)";
                    break;
                }
                catch (SqlException e)
                {
                    // Как в SSMS: ошибка прерывает текущий пакет, следующие пакеты (после GO) выполняются.
                    // В ответ попадает первая ошибка, и шаг все равно считается неуспешным.
                    if (res.Error == null)
                    {
                        res.Error = e.Errors.Count > 0 ? e.Errors[0].Message : e.Message;
                        res.ErrorLine = e.LineNumber > 0 ? startLine + e.LineNumber - 1 : null;
                    }
                    else res.Messages.Add("Ошибка: " + (e.Errors.Count > 0 ? e.Errors[0].Message : e.Message));
                }
            }
        }
        finally
        {
            conn.InfoMessage -= OnInfo;
            res.TimeMs = sw.ElapsedMilliseconds;
        }
        return res;
    }
}
