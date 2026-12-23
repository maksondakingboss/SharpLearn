using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace SharpLearn.Services;

/// <summary>
/// "Проверить шаг": шлет запросы на API ученика, запущенный на localhost, и сверяет ответы с базой Warehouse.
/// Проверка шага N повторяет проверки всех предыдущих шагов. Работает только со своими товарами (артикул SLCHK-...),
/// после проверки данные возвращаются в исходное состояние.
/// </summary>
public sealed class ProjectChecker(IWarehouseDb db, ProgressService progress, ILogger<ProjectChecker> log)
{
    public const string DefaultUrl = "http://localhost:5100";
    const int TimeoutSec = 10;
    const int ShowChars = 1500;

    readonly SemaphoreSlim _gate = new(1, 1);

    public string ApiUrl => progress.Read(pd => pd.Settings.GetValueOrDefault("projectApiUrl")) is { Length: > 0 } s ? s : DefaultUrl;

    /// <summary>Разрешены только адреса этого компьютера: сервер не должен слать запросы куда попало.</summary>
    public static Uri ParseUrl(string url, out string error)
    {
        error = null;
        if (!Uri.TryCreate((url ?? "").Trim().TrimEnd('/') + "/", UriKind.Absolute, out var u) || u.Scheme is not ("http" or "https"))
            error = $"Адрес API \"{url}\" не похож на адрес. Пример: {DefaultUrl}";
        else if (!IsLocal(u))
            error = "Проверка работает только с адресами localhost и 127.0.0.1.";
        else if (u.AbsolutePath != "/" || u.Query != "" || u.UserInfo != "")
            error = $"Укажи только адрес и порт, без пути. Пример: {DefaultUrl}";
        return error == null ? u : null;
    }

    static bool IsLocal(Uri u) => u.Host is "localhost" or "127.0.0.1";

    static HttpClient Client(Uri url) => new(new SocketsHttpHandler
    {
        UseProxy = false,
        AllowAutoRedirect = false,
        // сертификат разработчика на localhost может быть не доверенным
        SslOptions = { RemoteCertificateValidationCallback = (_, _, _, _) => true },
    })
    { BaseAddress = url, Timeout = TimeSpan.FromSeconds(TimeoutSec) };

    /// <summary>Отвечает ли хоть что-нибудь по адресу API (для индикатора на странице).</summary>
    public async Task<(bool Up, string Error)> PingAsync()
    {
        var url = ParseUrl(ApiUrl, out var error);
        if (url == null) return (false, error);
        using var http = Client(url);
        http.Timeout = TimeSpan.FromSeconds(3);
        try { using var r = await http.GetAsync("api/health"); return (true, null); }
        catch { return (false, null); }
    }

    public async Task<ProjectCheckResult> CheckAsync(int step)
    {
        ProjectCheckResult Stop(string message) => new("SE", message, new());
        var url = ParseUrl(ApiUrl, out var error);
        if (url == null) return Stop(error);

        await _gate.WaitAsync();
        try
        {
            using var http = Client(url);
            try { using var ping = await http.GetAsync("api/health"); }
            catch (OperationCanceledException) { return Stop($"{url} не отвечает {TimeoutSec} секунд. Проверь, что API запущен и не остановлен на точке останова."); }
            catch (HttpRequestException)
            {
                return Stop($"API не запущен: по адресу {url} никто не отвечает. Запусти свой проект (dotnet run) и проверь порт в launchSettings.json.");
            }

            IWarehouseSession session = null;
            if (step >= 3)
            {
                var st = await db.StateAsync();
                if (st.Error != null) return Stop(st.Error);
                if (!st.Exists) return Stop("База Warehouse еще не создана. Открой страницу проекта и нажми \"Создать базу\".");
                try { session = await db.OpenAsync(); }
                catch (Exception e) { return Stop("Не удалось прочитать базу Warehouse: " + e.Message + " Если ты менял таблицы вручную, сбрось базу."); }
            }

            var run = new Run(http, session);
            string restoreError = null;
            try
            {
                await run.StepsAsync(step);
            }
            finally
            {
                if (session != null)
                {
                    try
                    {
                        var changed = await session.RestoreAsync();
                        if (changed > 0) run.ForeignRows(changed);
                    }
                    catch (Exception e)
                    {
                        restoreError = e.Message;
                        log.LogWarning("Не удалось вернуть данные Warehouse: {Err}", e.Message);
                    }
                    await session.DisposeAsync();
                }
            }

            var bad = run.Checks.FirstOrDefault(c => c.Status == "fail");
            var message = bad == null ? "Шаг готов: все проверки пройдены"
                : bad.Step < step ? $"Сломалось то, что работало на шаге {bad.Step}: {bad.Name}"
                : $"Не пройдено: {bad.Name}";
            if (restoreError != null) message += ". Внимание: данные базы вернуть не удалось, сбрось базу (" + restoreError + ")";
            return new(bad == null ? "AC" : "WA", message, run.Checks);
        }
        finally { _gate.Release(); }
    }

    sealed class CheckFail(string message) : Exception(message);
    /// <summary>Дальше в этом шаге проверять нечего: не прошла проверка, от которой зависят остальные.</summary>
    sealed class StepStop : Exception;

    sealed class Resp
    {
        public string Request;
        public int Status;
        public string Text = "";
        public string ContentType = "";
        public Uri Location;
        public string NetError;
        JsonElement? _json;

        public JsonElement Json
        {
            get
            {
                if (_json == null)
                {
                    try { _json = JsonDocument.Parse(Text).RootElement.Clone(); }
                    catch (JsonException) { throw new CheckFail("ответ не JSON"); }
                }
                return _json.Value;
            }
        }

        public string Show()
        {
            if (NetError != null) return NetError;
            var body = Text;
            try { body = JsonSerializer.Serialize(JsonDocument.Parse(Text).RootElement, ContentService.Json); } catch { }
            if (body.Length > ShowChars) body = body[..ShowChars] + "\n... (обрезано)";
            return $"{Status} {(HttpStatusCode)Status}" + (body.Length > 0 ? "\n" + body : "");
        }
    }

    sealed class Run(HttpClient http, IWarehouseSession session)
    {
        public List<ProjectCheck> Checks { get; } = new();
        readonly string _prefix = "SLCHK-" + Guid.NewGuid().ToString("N")[..6] + "-";
        int _step, _sku;
        int _warehouse, _customer, _category;

        public void ForeignRows(int n) => Checks.Add(new(Checks.Count > 0 ? Checks[^1].Step : 3, "Чужие данные не тронуты", "fail", null,
            "меняются только те строки, о которых говорит запрос", $"изменено или удалено посторонних строк: {n}",
            "Похоже, в UPDATE или DELETE не хватает условия. SharpLearn вернул эти строки, данные не потеряны."));

        public async Task StepsAsync(int last)
        {
            var steps = new Func<Task>[] { Step1, Step2, Step3, Step4, Step5, Step6, Step7, Step8, Step9, Step10, Step11 };
            if (last >= 11)
            {
                // Первым делом: без столбца MinStock код шага 11 падает на любом запросе к товарам, и причина была бы непонятна
                _step = 11;
                try { await Migrations(); }
                catch (StepStop) { return; }
            }
            for (_step = 1; _step <= Math.Min(last, steps.Length); _step++)
            {
                try { await steps[_step - 1](); }
                catch (StepStop) { }
                if (Checks.Any(c => c.Status == "fail"))
                {
                    if (_step < last) Checks.Add(new(last, "Остальные проверки", "skip", null, null, null, $"Сначала исправь шаг {_step}"));
                    return;
                }
            }
        }

        // ------------------------------------------------------------ Инструменты

        async Task<Resp> Send(string method, string path, object body = null)
        {
            var json = body == null ? null : JsonSerializer.Serialize(body, ContentService.Compact);
            var r = new Resp { Request = $"{method} /{path}" + (json == null ? "" : "\n" + json) };
            var url = new Uri(http.BaseAddress!, path);
            try
            {
                for (int hop = 0; ; hop++)
                {
                    using var msg = new HttpRequestMessage(new HttpMethod(method), url);
                    msg.Headers.Accept.ParseAdd("application/json");
                    msg.Headers.Accept.ParseAdd("*/*;q=0.5");
                    if (json != null) msg.Content = new StringContent(json, Encoding.UTF8, "application/json");
                    using var res = await http.SendAsync(msg);
                    r.Status = (int)res.StatusCode;
                    r.Location = res.Headers.Location;
                    r.ContentType = res.Content.Headers.ContentType?.MediaType ?? "";
                    r.Text = await res.Content.ReadAsStringAsync();
                    if (method != "GET" || r.Status is not (301 or 302 or 307 or 308) || r.Location == null || hop >= 3) return r;
                    var next = new Uri(url, r.Location);
                    if (!IsLocal(next)) return r;
                    url = next;
                }
            }
            catch (OperationCanceledException) { r.NetError = $"нет ответа за {TimeoutSec} секунд"; }
            catch (HttpRequestException e) { r.NetError = "соединение оборвалось: " + e.Message; }
            return r;
        }

        /// <summary>Записывает проверку. verify бросает CheckFail, если что-то не так.</summary>
        async Task<bool> Check(string name, Resp r, string expected, Func<Task> verify, bool stop = false)
        {
            string why = null;
            try
            {
                if (r?.NetError != null) throw new CheckFail(r.NetError);
                await verify();
            }
            catch (CheckFail e) { why = e.Message; }
            Checks.Add(new(_step, name, why == null ? "ok" : "fail", r?.Request, expected, r?.Show(), why));
            if (why != null && stop) throw new StepStop();
            return why == null;
        }

        Task<bool> Check(string name, Resp r, string expected, Action verify, bool stop = false) =>
            Check(name, r, expected, () => { verify(); return Task.CompletedTask; }, stop);

        static void Status(Resp r, params int[] allowed)
        {
            if (allowed.Contains(r.Status)) return;
            var hint = r.Status switch
            {
                404 when !allowed.Contains(404) => ": проверь маршрут и то, что запись существует",
                405 => ": маршрут есть, но не для этого метода",
                415 => ": API не принимает JSON",
                500 => ": исключение в твоем коде, смотри консоль API",
                _ => "",
            };
            throw new CheckFail($"код {r.Status}, а нужен {string.Join(" или ", allowed)}{hint}");
        }

        Task<bool> CheckStatus(string name, Resp r, int code) => Check(name, r, $"код {code}", () => Status(r, code));

        static void That(bool ok, string why) { if (!ok) throw new CheckFail(why); }

        static JsonElement Prop(JsonElement e, string name)
        {
            That(e.ValueKind == JsonValueKind.Object, $"ожидался объект с полем \"{name}\", а пришло: {e.ValueKind}");
            foreach (var p in e.EnumerateObject())
                if (p.Name.Equals(name, StringComparison.OrdinalIgnoreCase)) return p.Value;
            throw new CheckFail($"в ответе нет поля \"{name}\"");
        }

        static JsonElement[] Items(JsonElement e)
        {
            That(e.ValueKind == JsonValueKind.Array, $"ожидался массив, а пришло: {e.ValueKind}");
            return e.EnumerateArray().ToArray();
        }

        /// <summary>Значение в виде строки, одинаковой для JSON и для базы: 5, 5.0 и 5.00 равны.</summary>
        static string Norm(object v) => v switch
        {
            null or DBNull => "null",
            JsonElement j => j.ValueKind switch
            {
                JsonValueKind.Null => "null",
                JsonValueKind.True => "true",
                JsonValueKind.False => "false",
                JsonValueKind.Number => j.TryGetDecimal(out var d) ? Norm(d) : j.GetRawText(),
                JsonValueKind.String => j.GetString(),
                _ => j.GetRawText(),
            },
            bool b => b ? "true" : "false",
            decimal d => d.ToString("0.############", CultureInfo.InvariantCulture),
            byte or short or int or long => Convert.ToInt64(v).ToString(CultureInfo.InvariantCulture),
            DateTime t => t.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
            _ => v.ToString(),
        };

        static void Field(JsonElement obj, string name, object expected)
        {
            var got = Norm(Prop(obj, name));
            That(got == Norm(expected), $"поле \"{name}\": ожидалось {Norm(expected)}, пришло {got}");
        }

        static int Int(JsonElement obj, string name)
        {
            var p = Prop(obj, name);
            That(p.ValueKind == JsonValueKind.Number && p.TryGetInt32(out _), $"поле \"{name}\" должно быть целым числом");
            return p.GetInt32();
        }

        async Task<object> One(string sql, params (string, object)[] args) => (await session.RowsAsync(sql, args)).FirstOrDefault()?[0];
        async Task<int> Count(string sql, params (string, object)[] args) => Convert.ToInt32(await One(sql, args) is { } v and not DBNull ? v : 0);

        string NewSku() => _prefix + ++_sku;

        async Task LoadIds()
        {
            if (_category != 0) return;
            _category = await Count("SELECT MIN(Id) FROM Categories");
            _warehouse = await Count("SELECT MIN(Id) FROM Warehouses");
            _customer = await Count("SELECT MIN(Id) FROM Customers");
            if (_category == 0 || _warehouse == 0 || _customer == 0)
                await Check("Начальные данные на месте", null, "в базе есть категории, склады и клиенты",
                    () => That(false, "таблицы пустые: сбрось базу к начальным данным"), stop: true);
        }

        /// <summary>Создает товар через API ученика. Если не вышло, шаг дальше не проверяется.</summary>
        async Task<int> NewProduct(decimal price)
        {
            await LoadIds();
            var r = await Send("POST", "api/products", new { sku = NewSku(), name = "Проверка SharpLearn", categoryId = _category, price });
            int id = 0;
            if (r.Status != 201 || r.NetError != null)
                await Check("Подготовка: создать товар", r, "код 201", () => Status(r, 201), stop: true);
            else
                try { id = Int(r.Json, "id"); }
                catch (CheckFail e) { await Check("Подготовка: создать товар", r, "товар с полем id", () => throw e, stop: true); }
            return id;
        }

        async Task Receive(int product, int quantity)
        {
            var r = await Send("POST", "api/stock/receive", new { warehouseId = _warehouse, productId = product, quantity });
            if (r.Status != 200 || r.NetError != null)
                await Check("Подготовка: принять товар на склад", r, "код 200", () => Status(r, 200), stop: true);
        }

        Task<Resp> NewOrder(params (int Product, int Quantity)[] items) => Send("POST", "api/orders", new
        {
            customerId = _customer,
            warehouseId = _warehouse,
            items = items.Select(i => new { productId = i.Product, quantity = i.Quantity }),
        });

        async Task<int> OrderId(Resp r)
        {
            int id = 0;
            await Check("Заказ создается", r, "код 201 и поле id", () => { Status(r, 201); id = Int(r.Json, "id"); }, stop: true);
            return id;
        }

        Task<int> StockOf(int product) => Count("SELECT Quantity FROM Stock WHERE WarehouseId = @w AND ProductId = @p", ("@w", _warehouse), ("@p", product));

        async Task ThatStock(int product, int expected)
        {
            var got = await StockOf(product);
            That(got == expected, $"остаток в базе {got}, а должен быть {expected}");
        }

        async Task ThatMovement(int product, string reason, int delta, int count = 1)
        {
            var rows = await session.RowsAsync("SELECT Delta FROM StockMovements WHERE ProductId = @p AND WarehouseId = @w AND Reason = @r",
                ("@p", product), ("@w", _warehouse), ("@r", reason));
            That(rows.Count == count, $"в StockMovements строк с причиной \"{reason}\": {rows.Count}, а должно быть {count}");
            That(Convert.ToInt32(rows[^1][0]) == delta, $"в StockMovements Delta = {rows[^1][0]}, а должно быть {delta}");
        }

        // ------------------------------------------------------------ Шаги

        async Task Step1()
        {
            var r = await Send("GET", "api/health");
            await Check("API отвечает", r, "код 200 и {\"status\":\"ok\"}", () => { Status(r, 200); Field(r.Json, "status", "ok"); });
        }

        async Task Step2()
        {
            var r = await Send("GET", "openapi/v1.json");
            await Check("Описание OpenAPI", r, "код 200, в paths есть /api/health", () =>
            {
                Status(r, 200);
                That(Prop(r.Json, "paths").EnumerateObject().Any(p => p.Name.Equals("/api/health", StringComparison.OrdinalIgnoreCase)),
                    "в описании нет пути /api/health");
            });
            var ui = await Send("GET", "swagger");
            await Check("Страница Swagger UI", ui, "код 200, HTML-страница", () =>
            {
                Status(ui, 200);
                That(ui.ContentType == "text/html", "это не HTML-страница");
                That(ui.Text.Contains("swagger", StringComparison.OrdinalIgnoreCase), "страница открылась, но это не Swagger UI");
            });
        }

        async Task Step3()
        {
            await LoadIds();
            var rows = await session.RowsAsync("SELECT Id, Name, ParentId FROM Categories ORDER BY Id");
            var r = await Send("GET", "api/categories");
            await Check("Все категории из базы", r, $"код 200, массив из {rows.Count} категорий с полями id, name, parentId", () =>
            {
                Status(r, 200);
                var items = Items(r.Json).OrderBy(i => Int(i, "id")).ToArray();
                That(items.Length == rows.Count, $"категорий {items.Length}, а в базе {rows.Count}");
                for (int i = 0; i < rows.Count; i++)
                {
                    Field(items[i], "id", rows[i][0]);
                    Field(items[i], "name", rows[i][1]);
                    Field(items[i], "parentId", rows[i][2]);
                }
            });
        }

        const string ProductSql = """
            SELECT p.Id, p.Sku, p.Name, p.CategoryId, c.Name, p.SupplierId, p.Price, p.WeightKg, p.IsActive
            FROM Products p JOIN Categories c ON c.Id = p.CategoryId
            """;
        static readonly string[] ProductFields = { "id", "sku", "name", "categoryId", "categoryName", "supplierId", "price", "weightKg", "isActive" };

        static void SameProduct(JsonElement e, object[] row)
        {
            for (int i = 0; i < ProductFields.Length; i++) Field(e, ProductFields[i], row[i]);
        }

        /// <summary>На шаге 4 список это массив, с шага 5 объект с items: принимаем оба варианта.</summary>
        static JsonElement[] ListItems(JsonElement e) => Items(e.ValueKind == JsonValueKind.Array ? e : Prop(e, "items"));

        async Task Step4()
        {
            var rows = await session.RowsAsync(ProductSql + " ORDER BY p.Id");
            // товар с поставщиком и весом и товар, у которого что-то из этого не заполнено
            var full = rows.FirstOrDefault(x => x[5] is not DBNull && x[7] is not DBNull) ?? rows[0];
            var holes = rows.FirstOrDefault(x => x[5] is DBNull || x[7] is DBNull) ?? rows[^1];
            foreach (var row in new[] { full, holes })
            {
                var r = await Send("GET", $"api/products/{row[0]}");
                await Check($"Товар {row[0]}", r, "код 200 и поля " + string.Join(", ", ProductFields), () => { Status(r, 200); SameProduct(r.Json, row); });
            }
            await CheckStatus("Несуществующий товар", await Send("GET", "api/products/999999999"), 404);
            var list = await Send("GET", "api/products");
            await Check("Список товаров", list, "код 200, товары с теми же полями", () =>
            {
                Status(list, 200);
                var items = ListItems(list.Json);
                That(items.Length > 0, "список пустой");
                foreach (var it in items)
                    SameProduct(it, rows.FirstOrDefault(x => (int)x[0] == Int(it, "id")) ?? throw new CheckFail("в списке товар, которого нет в базе"));
            });
        }

        async Task Page(string name, string query, string where, int page, int size, params (string, object)[] args)
        {
            var total = await Count("SELECT COUNT(*) FROM Products p WHERE " + where, args);
            var ids = (await session.RowsAsync($"SELECT p.Id FROM Products p WHERE {where} ORDER BY p.Id OFFSET {(page - 1) * size} ROWS FETCH NEXT {size} ROWS ONLY", args))
                .Select(x => (int)x[0]).ToArray();
            var r = await Send("GET", "api/products" + query);
            await Check(name, r, $"код 200, total = {total}, page = {page}, pageSize = {size}, id: {string.Join(", ", ids)}", () =>
            {
                Status(r, 200);
                Field(r.Json, "total", total);
                Field(r.Json, "page", page);
                Field(r.Json, "pageSize", size);
                var got = Items(Prop(r.Json, "items")).Select(i => Int(i, "id")).ToArray();
                That(got.SequenceEqual(ids), got.Order().SequenceEqual(ids) ? "товары правильные, но порядок другой: нужна сортировка по id" : "пришли id: " + string.Join(", ", got));
            });
        }

        async Task Step5()
        {
            await Page("Страница по умолчанию", "", "1 = 1", 1, 20);
            await Page("Вторая страница", "?page=2&pageSize=7", "1 = 1", 2, 7);
            await Page("Страница за концом списка", "?page=1000&pageSize=10", "1 = 1", 1000, 10);
            var cat = await Count("SELECT TOP 1 CategoryId FROM Products GROUP BY CategoryId ORDER BY COUNT(*) DESC, CategoryId");
            await Page("Фильтр по категории", $"?categoryId={cat}", "p.CategoryId = @c", 1, 20, ("@c", cat));
            var sample = (await session.RowsAsync("SELECT TOP 1 Sku, Name FROM Products WHERE LEN(Name) >= 4 ORDER BY Id"))[0];
            var word = ((string)sample[1])[..4].Trim();
            const string like = "(p.Name LIKE N'%' + @s + N'%' OR p.Sku LIKE N'%' + @s + N'%')";
            await Page("Поиск по названию", "?search=" + Uri.EscapeDataString(word), like, 1, 20, ("@s", word));
            var sku = ((string)sample[0]).Split('-')[0];
            await Page("Поиск по артикулу", "?search=" + Uri.EscapeDataString(sku), like, 1, 20, ("@s", sku));
            await Page("Поиск вместе с категорией", $"?search={Uri.EscapeDataString(sku)}&categoryId={cat}&pageSize=3", like + " AND p.CategoryId = @c", 1, 3, ("@s", sku), ("@c", cat));
            await CheckStatus("page = 0", await Send("GET", "api/products?page=0"), 400);
            await CheckStatus("pageSize = 0", await Send("GET", "api/products?pageSize=0"), 400);
            await CheckStatus("pageSize = 101", await Send("GET", "api/products?pageSize=101"), 400);
        }

        async Task Step6()
        {
            await LoadIds();
            var supplier = await Count("SELECT MIN(Id) FROM Suppliers");
            string sku = NewSku(), sku2 = NewSku();
            var r = await Send("POST", "api/products", new { sku, name = "Проверка SharpLearn", categoryId = _category, supplierId = supplier, price = 12.5m, weightKg = 0.25m });
            int id = 0;
            await Check("Создание товара", r, "код 201, заголовок Location, созданный товар в теле", () =>
            {
                Status(r, 201);
                id = Int(r.Json, "id");
                Field(r.Json, "sku", sku);
                Field(r.Json, "price", 12.5m);
                Field(r.Json, "isActive", true);
                That(r.Location != null, "нет заголовка Location: верни CreatedAtAction");
            }, stop: true);
            await Check("Location ведет на новый товар", r, $"/api/products/{id}", () =>
                That(new Uri(http.BaseAddress!, r.Location!).AbsolutePath.Equals($"/api/products/{id}", StringComparison.OrdinalIgnoreCase), $"Location: {r.Location}"));
            var get = await Send("GET", $"api/products/{id}");
            await Check("Товар сохранился в базе", get, "код 200 и те же данные", async () =>
            {
                var rows = await session.RowsAsync(ProductSql + " WHERE p.Sku = @s", ("@s", sku));
                That(rows.Count == 1, "в таблице Products нет такого товара");
                Status(get, 200);
                SameProduct(get.Json, rows[0]);
                That(Norm(rows[0][5]) == Norm(supplier) && Norm(rows[0][7]) == "0.25", "поставщик или вес не сохранились");
            });

            object Body(string s, string name, int category, decimal price) => new { sku = s, name, categoryId = category, price, isActive = true };
            var bad = await Send("POST", "api/products", Body(NewSku(), "", _category, 1));
            await Check("Пустое название", bad, "код 400", () => Status(bad, 400));
            await Check("Ошибка в формате ProblemDetails", bad, "JSON с полями title и status", () => { Prop(bad.Json, "title"); Field(bad.Json, "status", 400); });
            await CheckStatus("Отрицательная цена", await Send("POST", "api/products", Body(NewSku(), "Тест", _category, -1)), 400);
            await CheckStatus("Несуществующая категория", await Send("POST", "api/products", Body(NewSku(), "Тест", 999999999, 1)), 400);
            await CheckStatus("Занятый артикул", await Send("POST", "api/products", Body(sku, "Тест", _category, 1)), 409);

            var put = await Send("PUT", $"api/products/{id}", new { sku, name = "Новое название", categoryId = _category, supplierId = (int?)null, price = 99.9m, weightKg = (decimal?)null, isActive = true });
            await Check("Изменение товара", put, "код 204, в базе новые значения", async () =>
            {
                Status(put, 204);
                var row = (await session.RowsAsync("SELECT Name, Price, SupplierId, WeightKg FROM Products WHERE Id = @id", ("@id", id)))[0];
                That((string)row[0] == "Новое название", $"название в базе: {row[0]}");
                That(Norm(row[1]) == "99.9", $"цена в базе: {Norm(row[1])}");
                That(row[2] is DBNull && row[3] is DBNull, "supplierId и weightKg должны стать NULL: PUT заменяет товар целиком");
            });
            await CheckStatus("Изменение несуществующего товара", await Send("PUT", "api/products/999999999", Body(sku2, "Тест", _category, 1)), 404);
            var other = await Send("POST", "api/products", Body(sku2, "Тест", _category, 1));
            if (await CheckStatus("Второй товар", other, 201))
                await CheckStatus("PUT с чужим артикулом", await Send("PUT", $"api/products/{id}", Body(sku2, "Тест", _category, 1)), 409);

            var del = await Send("DELETE", $"api/products/{id}");
            await Check("Удаление товара", del, "код 204, IsActive = 0, строка остается в таблице", async () =>
            {
                Status(del, 204);
                var active = await One("SELECT IsActive FROM Products WHERE Id = @id", ("@id", id));
                That(active != null, "строка удалена из таблицы, а должна остаться с IsActive = 0");
                That(active is false, "IsActive не изменился");
            });
            await CheckStatus("Удаление несуществующего товара", await Send("DELETE", "api/products/999999999"), 404);
        }

        /// <summary>Шаг 7 меняет только устройство кода: снаружи виден лишь результат шагов 1-6.</summary>
        Task Step7()
        {
            Checks.Add(new(_step, "Поведение не изменилось", "ok", null, "все проверки шагов 1-6 проходят", "проходят", null));
            return Task.CompletedTask;
        }

        async Task Step8()
        {
            var p = await NewProduct(10);
            async Task Got(string name, int quantity, int expected, int movements)
            {
                var r = await Send("POST", "api/stock/receive", new { warehouseId = _warehouse, productId = p, quantity });
                await Check(name, r, $"код 200, quantity = {expected}, в StockMovements строка с причиной receive и Delta = {quantity}", async () =>
                {
                    Status(r, 200);
                    Field(r.Json, "quantity", expected);
                    await ThatStock(p, expected);
                    var rows = await session.RowsAsync("SELECT Delta FROM StockMovements WHERE ProductId = @p AND Reason = N'receive' ORDER BY Id", ("@p", p));
                    That(rows.Count == movements, $"в StockMovements строк с причиной receive: {rows.Count}, а должно быть {movements}");
                    That((int)rows[^1][0] == quantity, $"Delta = {rows[^1][0]}, а должно быть {quantity}");
                }, stop: true);
            }
            await Got("Первая приемка товара", 10, 10, 1);
            await Got("Вторая приемка добавляет к остатку", 5, 15, 2);

            var get = await Send("GET", $"api/stock?warehouseId={_warehouse}&productId={p}");
            await Check("Остаток по складу и товару", get, "массив из одной строки: warehouseId, productId, productName, quantity", () =>
            {
                Status(get, 200);
                var items = Items(get.Json);
                That(items.Length == 1, $"строк {items.Length}, а должна быть одна");
                Field(items[0], "warehouseId", _warehouse);
                Field(items[0], "productId", p);
                Field(items[0], "productName", "Проверка SharpLearn");
                Field(items[0], "quantity", 15);
            });
            var expectedRows = await Count("SELECT COUNT(*) FROM Stock WHERE WarehouseId = @w", ("@w", _warehouse));
            var byWarehouse = await Send("GET", $"api/stock?warehouseId={_warehouse}");
            await Check("Остатки одного склада", byWarehouse, $"код 200, строк: {expectedRows}", () =>
            {
                Status(byWarehouse, 200);
                var items = Items(byWarehouse.Json);
                That(items.All(i => Int(i, "warehouseId") == _warehouse), "есть строки другого склада");
                That(items.Length == expectedRows, $"строк {items.Length}, а в базе {expectedRows}");
            });
            async Task Bad(string name, int warehouse, int product, int quantity)
            {
                var r = await Send("POST", "api/stock/receive", new { warehouseId = warehouse, productId = product, quantity });
                await Check(name, r, "код 400, остаток не изменился", async () => { Status(r, 400); await ThatStock(p, 15); });
            }
            await Bad("Приемка нуля", _warehouse, p, 0);
            await Bad("Приемка отрицательного количества", _warehouse, p, -5);
            await Bad("Несуществующий товар", _warehouse, 999999999, 1);
            await Bad("Несуществующий склад", 999999999, p, 1);
        }

        async Task Step9()
        {
            int a = await NewProduct(10.5m), b = await NewProduct(3);
            await Receive(a, 20);
            await Receive(b, 5);

            var r = await NewOrder((a, 2), (b, 3));
            int id = 0;
            await Check("Создание заказа", r, "код 201, status = new, total = 30", () =>
            {
                Status(r, 201);
                id = Int(r.Json, "id");
                Field(r.Json, "status", "new");
                Field(r.Json, "total", 30);
                That(r.Location != null, "нет заголовка Location: верни CreatedAtAction");
            }, stop: true);
            await Check("Остаток списан", r, "остатки 18 и 2, движения с причиной order", async () =>
            {
                await ThatStock(a, 18);
                await ThatStock(b, 2);
                await ThatMovement(a, "order", -2);
                await ThatMovement(b, "order", -3);
            });
            var get = await Send("GET", $"api/orders/{id}");
            await Check("Чтение заказа", get, "id, customerId, warehouseId, orderDate (yyyy-MM-dd), status, items, total", async () =>
            {
                Status(get, 200);
                var o = get.Json;
                Field(o, "id", id);
                Field(o, "customerId", _customer);
                Field(o, "warehouseId", _warehouse);
                Field(o, "total", 30);
                var date = Norm(Prop(o, "orderDate"));
                That(Regex.IsMatch(date, @"^\d{4}-\d{2}-\d{2}$"), $"orderDate = {date}, а нужен вид 2026-12-23: используй DateOnly");
                That(date == Norm(await One("SELECT OrderDate FROM Orders WHERE Id = @id", ("@id", id))), "orderDate не совпадает с базой");
                var items = Items(Prop(o, "items")).OrderBy(i => Int(i, "productId")).ToArray();
                That(items.Length == 2, $"строк заказа {items.Length}, а должно быть 2");
                Field(items[0], "productId", a);
                Field(items[0], "quantity", 2);
                Field(items[0], "unitPrice", 10.5m);
                Field(items[1], "productId", b);
                Field(items[1], "quantity", 3);
            });
            await CheckStatus("Несуществующий заказ", await Send("GET", "api/orders/999999999"), 404);

            var sku = (string)await One("SELECT Sku FROM Products WHERE Id = @id", ("@id", a));
            await Send("PUT", $"api/products/{a}", new { sku, name = "Проверка SharpLearn", categoryId = _category, price = 1000, isActive = true });
            var again = await Send("GET", $"api/orders/{id}");
            await Check("Цена в заказе не меняется вместе с товаром", again, "total = 30 после изменения цены товара", () => { Status(again, 200); Field(again.Json, "total", 30); });

            async Task Refused(string name, int code, object body)
            {
                var before = await Count("SELECT COUNT(*) FROM Orders");
                var res = await Send("POST", "api/orders", body);
                await Check(name, res, $"код {code}, база не изменилась", async () =>
                {
                    Status(res, code);
                    await ThatStock(a, 18);
                    await ThatStock(b, 2);
                    That(await Count("SELECT COUNT(*) FROM Orders") == before, "в таблице Orders появился лишний заказ: нужна транзакция");
                    await ThatMovement(a, "order", -2);
                });
            }
            object Order(int customer, int warehouse, params object[] items) => new { customerId = customer, warehouseId = warehouse, items };
            object Line(int product, int quantity) => new { productId = product, quantity };
            await Refused("Второго товара не хватает", 409, Order(_customer, _warehouse, Line(a, 1), Line(b, 100)));
            await Refused("Пустой список товаров", 400, Order(_customer, _warehouse));
            await Refused("Товар повторяется", 400, Order(_customer, _warehouse, Line(a, 1), Line(a, 1)));
            await Refused("Количество ноль", 400, Order(_customer, _warehouse, Line(a, 0)));
            await Refused("Несуществующий клиент", 400, Order(999999999, _warehouse, Line(a, 1)));
            await Refused("Несуществующий товар", 400, Order(_customer, _warehouse, Line(999999999, 1)));

            int c = await NewProduct(1);
            await Receive(c, 5);
            await Send("DELETE", $"api/products/{c}");
            var inactive = await NewOrder((c, 1));
            await Check("Товар снят с продажи", inactive, "код 409, остаток не изменился", async () => { Status(inactive, 409); await ThatStock(c, 5); });

            int d = await NewProduct(1);
            await Receive(d, 5);
            var many = await Task.WhenAll(Enumerable.Range(0, 10).Select(_ => NewOrder((d, 1))));
            var summary = new Resp { Request = "10 одновременных POST /api/orders, в каждом 1 штука, на складе 5", Text = "", Status = 200 };
            var codes = string.Join(", ", many.Select(x => x.NetError != null ? "нет ответа" : x.Status.ToString()).Order());
            string why = null;
            try
            {
                That(many.Count(x => x.Status == 201) == 5, $"создано заказов: {many.Count(x => x.Status == 201)}, а должно быть 5");
                That(many.All(x => x.Status is 201 or 409), "на отказ нужен код 409");
                await ThatStock(d, 0);
                await ThatMovement(d, "order", -1, 5);
            }
            catch (CheckFail e) { why = e.Message; }
            Checks.Add(new(_step, "Десять заказов одновременно", why == null ? "ok" : "fail", summary.Request,
                "пять ответов 201, пять ответов 409, остаток 0", "коды: " + codes, why));
        }

        async Task Step10()
        {
            int p = await NewProduct(2);
            await Receive(p, 10);
            async Task Move(string name, int id, string action, bool ok, string status, int stock)
            {
                var r = await Send("POST", $"api/orders/{id}/{action}");
                await Check(name, r, $"{(ok ? "код 200 или 204" : "код 409")}, статус {status}, остаток {stock}", async () =>
                {
                    if (ok) Status(r, 200, 204); else Status(r, 409);
                    var got = (string)await One("SELECT Status FROM Orders WHERE Id = @id", ("@id", id));
                    That(got == status, $"статус в базе {got}, а должен быть {status}");
                    await ThatStock(p, stock);
                }, stop: ok);
            }
            int first = await OrderId(await NewOrder((p, 3)));
            await Move("Отгрузка неоплаченного", first, "ship", false, "new", 7);
            await Move("Оплата", first, "pay", true, "paid", 7);
            await Move("Повторная оплата", first, "pay", false, "paid", 7);
            await Move("Отгрузка", first, "ship", true, "shipped", 7);
            await Move("Отмена отгруженного", first, "cancel", false, "shipped", 7);

            int second = await OrderId(await NewOrder((p, 4)));
            await Move("Отмена нового возвращает товар", second, "cancel", true, "cancelled", 7);
            await Check("Движение при отмене", null, "в StockMovements строка с причиной cancel и Delta = 4", () => ThatMovement(p, "cancel", 4));
            await Move("Повторная отмена", second, "cancel", false, "cancelled", 7);
            await Move("Оплата отмененного", second, "pay", false, "cancelled", 7);

            int third = await OrderId(await NewOrder((p, 1)));
            await Move("Оплата третьего заказа", third, "pay", true, "paid", 6);
            await Move("Отмена оплаченного", third, "cancel", true, "cancelled", 7);
            foreach (var a in new[] { "pay", "ship", "cancel" })
                await CheckStatus($"Несуществующий заказ: {a}", await Send("POST", $"api/orders/999999999/{a}"), 404);
        }

        Task Migrations() =>
            Check("Миграции применены", null, "в __EFMigrationsHistory две миграции или больше, в Products есть столбец MinStock", async () =>
            {
                That(await One("SELECT OBJECT_ID(N'dbo.__EFMigrationsHistory')") is not (null or DBNull), "таблицы __EFMigrationsHistory нет: выполни dotnet ef database update");
                That(await One("SELECT COL_LENGTH(N'dbo.Products', N'MinStock')") is not (null or DBNull), "в Products нет столбца MinStock: выполни dotnet ef database update");
                That(await Count("SELECT COUNT(*) FROM dbo.__EFMigrationsHistory") >= 2, "нужны две миграции: базовая и с MinStock");
            }, stop: true);

        async Task Step11()
        {
            int low = await NewProduct(1), edge = await NewProduct(1);
            await Receive(low, 3);
            await Receive(edge, 5);
            await session.RowsAsync("UPDATE Products SET MinStock = 5 WHERE Id IN (@a, @b)", ("@a", low), ("@b", edge));
            var rows = await Count("SELECT COUNT(*) FROM Stock s JOIN Products p ON p.Id = s.ProductId WHERE s.WarehouseId = @w AND s.Quantity < p.MinStock", ("@w", _warehouse));
            var r = await Send("GET", $"api/stock/low?warehouseId={_warehouse}");
            await Check("Товары, которые заканчиваются", r, $"массив из {rows} строк: остаток 3 при минимуме 5 есть, остаток 5 при минимуме 5 нет", () =>
            {
                Status(r, 200);
                var items = Items(r.Json);
                var mine = items.Where(i => Int(i, "productId") == low).ToArray();
                That(mine.Length == 1, "нет товара с остатком 3 при минимуме 5");
                Field(mine[0], "quantity", 3);
                Field(mine[0], "minStock", 5);
                That(items.All(i => Int(i, "productId") != edge), "остаток равен минимуму: такой товар еще не заканчивается");
                That(items.Length == rows, $"строк {items.Length}, а должно быть {rows}");
            });
        }
    }
}
