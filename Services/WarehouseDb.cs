using Microsoft.Data.SqlClient;

namespace SharpLearn.Services;

/// <summary>База Warehouse на SQL Server ученика: та же схема и данные, что в разделе SQL.</summary>
public sealed class WarehouseDb(ContentService content, ProgressService progress) : IWarehouseDb
{
    public const string Name = "Warehouse";
    /// <summary>Метка в свойствах базы. Без нее SharpLearn базу не удаляет: это может быть чужая база с тем же именем.</summary>
    const string Mark = "SharpLearnProject";

    readonly SemaphoreSlim _lock = new(1, 1);

    public string Server => progress.Read(pd => pd.Settings.GetValueOrDefault("sqlServer")) is { Length: > 0 } s ? s : @"(localdb)\MSSQLLocalDB";

    SqlConnection Connect(string database) => new(new SqlConnectionStringBuilder
    {
        DataSource = Server,
        InitialCatalog = database,
        IntegratedSecurity = true,
        TrustServerCertificate = true,
        ConnectTimeout = 30,
        Pooling = false,
        ApplicationName = "SharpLearn",
    }.ConnectionString);

    static async Task<object> ScalarAsync(SqlConnection conn, string sql)
    {
        await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = 60 };
        return await cmd.ExecuteScalarAsync();
    }

    public async Task<WarehouseState> StateAsync()
    {
        try
        {
            await using var conn = Connect("master");
            await conn.OpenAsync();
            if (await ScalarAsync(conn, $"SELECT DB_ID(N'{Name}')") is null or DBNull) return new(false, false, null);
            var ours = await ScalarAsync(conn, $"SELECT COUNT(*) FROM [{Name}].sys.extended_properties WHERE class = 0 AND name = N'{Mark}'");
            return new(true, Convert.ToInt32(ours) > 0, null);
        }
        catch (Exception e)
        {
            return new(false, false, $"SQL Server ({Server}) недоступен: {e.Message}");
        }
    }

    public async Task CreateAsync()
    {
        await _lock.WaitAsync();
        try
        {
            var st = await StateAsync();
            if (st.Error != null) throw new InvalidOperationException(st.Error);
            if (st.Exists) throw new InvalidOperationException($"База {Name} уже есть.");
            await CreateCoreAsync();
        }
        finally { _lock.Release(); }
    }

    public async Task ResetAsync()
    {
        await _lock.WaitAsync();
        try
        {
            var st = await StateAsync();
            if (st.Error != null) throw new InvalidOperationException(st.Error);
            if (st.Exists && !st.Ours)
                throw new InvalidOperationException($"База {Name} создана не в SharpLearn, поэтому сбрасывать ее нельзя. Переименуй или удали ее сам, если она не нужна.");
            if (st.Exists) await DropAsync();
            await CreateCoreAsync();
        }
        finally { _lock.Release(); }
    }

    async Task DropAsync()
    {
        await using var conn = Connect("master");
        await conn.OpenAsync();
        await ScalarAsync(conn, $"ALTER DATABASE [{Name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{Name}];");
    }

    async Task CreateCoreAsync()
    {
        await using (var master = Connect("master"))
        {
            await master.OpenAsync();
            await ScalarAsync(master, $"CREATE DATABASE [{Name}]");
        }
        try
        {
            await using var conn = Connect(Name);
            await conn.OpenAsync();
            // метка ставится первой: если дальше что-то упадет, базу можно будет сбросить кнопкой
            await ScalarAsync(conn, $"EXEC sys.sp_addextendedproperty @name = N'{Mark}', @value = N'1'");
            foreach (var script in new[] { content.SqlDb.Schema, content.SqlDb.Seed })
                foreach (var (sql, _) in SqlCore.SplitBatches(script))
                    await ScalarAsync(conn, sql);
        }
        catch
        {
            try { await DropAsync(); } catch { }
            throw;
        }
    }

    public async Task<IWarehouseSession> OpenAsync()
    {
        var conn = Connect(Name);
        try
        {
            await conn.OpenAsync();
            var s = new Session(conn);
            await s.SnapshotAsync();
            return s;
        }
        catch
        {
            await conn.DisposeAsync();
            throw;
        }
    }

    sealed class Session(SqlConnection conn) : IWarehouseSession
    {
        // Порядок важен: сначала таблицы, на которые ссылаются остальные
        static readonly (string Table, string[] Keys, bool Identity)[] Tables =
        {
            ("Products", new[] { "Id" }, true),
            ("Orders", new[] { "Id" }, true),
            ("OrderItems", new[] { "OrderId", "ProductId" }, false),
            ("Stock", new[] { "WarehouseId", "ProductId" }, false),
            ("StockMovements", new[] { "Id" }, true),
        };

        readonly Dictionary<string, string[]> _columns = new();

        public async Task SnapshotAsync()
        {
            foreach (var (t, _, _) in Tables)
            {
                await ExecAsync($"SELECT * INTO #snap_{t} FROM dbo.{t}");
                _columns[t] = (await RowsAsync($"SELECT name FROM sys.columns WHERE object_id = OBJECT_ID(N'dbo.{t}') AND is_computed = 0 ORDER BY column_id"))
                    .Select(r => (string)r[0]).ToArray();
            }
        }

        public async Task<List<object[]>> RowsAsync(string sql, params (string Name, object Value)[] args)
        {
            await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = 15 };
            foreach (var (n, v) in args) cmd.Parameters.AddWithValue(n, v ?? DBNull.Value);
            await using var reader = await cmd.ExecuteReaderAsync();
            var rows = new List<object[]>();
            while (await reader.ReadAsync())
            {
                var row = new object[reader.FieldCount];
                reader.GetValues(row);
                rows.Add(row);
            }
            return rows;
        }

        async Task<int> ExecAsync(string sql)
        {
            await using var cmd = new SqlCommand(sql, conn) { CommandTimeout = 30 };
            return await cmd.ExecuteNonQueryAsync();
        }

        public async Task<int> RestoreAsync()
        {
            int fixedRows = 0;
            await ExecAsync("SET XACT_ABORT ON; BEGIN TRANSACTION");
            foreach (var (t, keys, _) in Tables.Reverse())
                await ExecAsync($"DELETE t FROM dbo.{t} t WHERE NOT EXISTS (SELECT 1 FROM #snap_{t} s WHERE {On(keys)})");
            foreach (var (t, keys, identity) in Tables)
            {
                var all = _columns[t];
                var rest = all.Except(keys).ToArray();
                string List(string alias, string[] cols) => string.Join(", ", cols.Select(c => $"{alias}[{c}]"));
                fixedRows += await ExecAsync($"""
                    UPDATE t SET {string.Join(", ", rest.Select(c => $"[{c}] = s.[{c}]"))}
                    FROM dbo.{t} t JOIN #snap_{t} s ON {On(keys)}
                    WHERE EXISTS (SELECT {List("t.", rest)} EXCEPT SELECT {List("s.", rest)})
                    """);
                var insert = $"INSERT INTO dbo.{t} ({List("", all)}) SELECT {List("s.", all)} FROM #snap_{t} s WHERE NOT EXISTS (SELECT 1 FROM dbo.{t} t WHERE {On(keys)})";
                fixedRows += await ExecAsync(identity ? $"SET IDENTITY_INSERT dbo.{t} ON; {insert}; SET IDENTITY_INSERT dbo.{t} OFF;" : insert);
            }
            await ExecAsync("COMMIT");
            return fixedRows;

            static string On(string[] keys) => string.Join(" AND ", keys.Select(k => $"t.[{k}] = s.[{k}]"));
        }

        public ValueTask DisposeAsync() => conn.DisposeAsync();
    }
}
