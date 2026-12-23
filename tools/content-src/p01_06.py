"""Проект "Склад", шаги 1-6: каркас, Swagger, EF Core, товары."""
from projfw import step

MSL = 'https://learn.microsoft.com/ru-ru'

PROGRAM_1 = '''
var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();

var app = builder.Build();

app.MapControllers();

app.Run();
'''

step('Каркас проекта', 'Репозиторий, решение и первый адрес /api/health', r'''
Ты начинаешь настоящий проект: Web API для склада. Он живет в **твоем отдельном репозитории**, SharpLearn его не видит
и не хранит. Здесь ты читаешь задание, пишешь код в Visual Studio или Rider, запускаешь API и жмешь **Проверить шаг**.

## Что такое Web API

Консольная программа читает ввод и печатает вывод. Web API ждет **HTTP-запросы** и отвечает на них, обычно в формате JSON.
Запрос это метод (`GET` прочитать, `POST` создать, `PUT` заменить, `DELETE` удалить) и адрес, например `GET /api/health`.
Ответ это **код** (200 все хорошо, 404 не найдено, 500 ошибка в коде) и тело.

В ASP.NET Core на запросы отвечают **контроллеры**: классы, методы которых привязаны к адресам.

```csharp
[ApiController]
[Route("api/[controller]")]          // [controller] это имя класса без слова Controller
public class PingController : ControllerBase
{
    [HttpGet]                        // GET /api/ping
    public IActionResult Get() => Ok(new { message = "pong" });
}
```

`Program.cs` собирает приложение: сначала регистрируются сервисы (`builder.Services...`), потом строится `app`
и настраивается, что делать с запросом.

## Задание

1. Создай папку `Warehouse`, git-репозиторий, решение и проект Web API с контроллерами:

```powershell
mkdir Warehouse
cd Warehouse
git init
dotnet new gitignore
dotnet new sln -n Warehouse
dotnet new webapi -n Warehouse.Api -f net10.0 --use-controllers --no-https
dotnet sln add Warehouse.Api
```

2. Удали пример с погодой: `WeatherForecast.cs` и `Controllers/WeatherForecastController.cs`.
3. В `Properties/launchSettings.json` поставь `"applicationUrl": "http://localhost:5100"`.
4. Напиши контроллер, который на `GET /api/health` отвечает `{ "status": "ok" }`.
5. Запусти: `dotnet run --project Warehouse.Api`. Открой `http://localhost:5100/api/health` в браузере.
6. Создай репозиторий на GitHub и сделай первый коммит. Дальше **один шаг гайда - один или несколько коммитов**.

> Почему без HTTPS: на `localhost` он требует сертификата разработчика и только мешает учиться. На настоящем сервере HTTPS обязателен.
''', [
    'API запускается на `http://localhost:5100`',
    '`GET /api/health` отвечает 200 и `{"status":"ok"}`',
    'примера с погодой в проекте больше нет',
], [
    'Имя класса `HealthController` и маршрут `[Route("api/[controller]")]` вместе дают адрес `/api/health`.',
    'Верни анонимный объект: `Ok(new { status = "ok" })`. ASP.NET Core сам превратит его в JSON.',
    'API запустился на другом порту? Смотри `Properties/launchSettings.json`: порт берется из `applicationUrl` того профиля, который запускаешь.',
], {
    'Warehouse.Api/Program.cs': PROGRAM_1,
    'Warehouse.Api/Controllers/HealthController.cs': '''
using Microsoft.AspNetCore.Mvc;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class HealthController : ControllerBase
{
    [HttpGet]
    public IActionResult Get() => Ok(new { status = "ok" });
}
''',
    'Warehouse.Api/Properties/launchSettings.json': '''
{
  "$schema": "https://json.schemastore.org/launchsettings.json",
  "profiles": {
    "http": {
      "commandName": "Project",
      "dotnetRunMessages": true,
      "launchBrowser": false,
      "applicationUrl": "http://localhost:5100",
      "environmentVariables": {
        "ASPNETCORE_ENVIRONMENT": "Development"
      }
    }
  }
}
''',
}, '''
* Адрес проверки здоровья есть почти в каждом сервисе: по нему мониторинг понимает, что приложение живо.
* `[ApiController]` включает полезное поведение: сам проверяет входные данные и отвечает 400, если они неправильные. Понадобится на шаге 6.
* Из `Program.cs` убраны авторизация и перенаправление на HTTPS: в этом проекте их нет, а лишние строки мешают понимать код.
''', [
    ('Чем контроллеры отличаются от minimal API?', 'Контроллер это класс с методами и атрибутами маршрутов, удобен для больших проектов. Minimal API описывает адреса прямо в `Program.cs` через `app.MapGet`, меньше кода для маленьких сервисов. Возможности почти одинаковые.'),
    ('Что происходит с запросом до контроллера?', 'Он проходит конвейер middleware: обработка ошибок, маршрутизация, авторизация и так далее. Порядок в `Program.cs` это порядок обработки.'),
], links=[('Microsoft Learn: Web API на контроллерах', f'{MSL}/aspnet/core/tutorials/first-web-api')])


PROGRAM_2 = '''
var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddOpenApi();

var app = builder.Build();

app.MapOpenApi();
app.UseSwaggerUI(options => options.SwaggerEndpoint("/openapi/v1.json", "Warehouse API"));
app.MapControllers();

app.Run();
'''

step('Swagger', 'Описание API и страница, на которой его можно попробовать', r'''
Чтобы пользоваться чужим API, нужно знать его адреса, параметры и ответы. **OpenAPI** это стандартное описание в JSON,
а **Swagger UI** это страница, которая показывает его людям и позволяет отправлять запросы кнопкой.

В .NET 10 описание умеет строить сам ASP.NET Core (`AddOpenApi` и `MapOpenApi`), в шаблоне оно уже подключено.
А страницу Swagger UI нужно добавить пакетом.

## Задание

1. Добавь пакет со страницей и обнови пакет с описанием:

```powershell
dotnet add Warehouse.Api package Swashbuckle.AspNetCore.SwaggerUI
dotnet add Warehouse.Api package Microsoft.AspNetCore.OpenApi --version 10.0.*
```

   Второй пакет уже есть в шаблоне, но старая версия тянет за собой библиотеку с известной уязвимостью. При сборке это видно как предупреждение `NU1903`.

2. Сделай так, чтобы `/openapi/v1.json` отдавал описание API.
3. Подключи страницу Swagger UI по адресу `/swagger` и укажи ей, где лежит описание.
4. Открой `http://localhost:5100/swagger`, найди `/api/health` и нажми **Try it out**, затем **Execute**.

> В шаблоне `MapOpenApi` стоит внутри `if (app.Environment.IsDevelopment())`: на рабочем сервере описание обычно не показывают всем.
> Можно оставить так же, при запуске через `dotnet run` окружение как раз `Development`.
''', [
    '`/openapi/v1.json` содержит `/api/health`',
    'страница `/swagger` открывается и показывает твой адрес',
], [
    'Нужны две строки после `builder.Build()`: одна публикует описание (`MapOpenApi`), вторая подключает страницу (`UseSwaggerUI`).',
    'Swagger UI по умолчанию ищет описание по старому адресу. Подскажи новый: `options.SwaggerEndpoint("/openapi/v1.json", "Warehouse API")`.',
], {'Warehouse.Api/Program.cs': PROGRAM_2}, '''
* Описание строится из твоих контроллеров, поэтому не устаревает: поменял метод, поменялся и Swagger.
* В старых проектах встретишь `AddSwaggerGen` и `UseSwagger` из пакета Swashbuckle. Это то же самое, но описание строит пакет, а не ASP.NET Core.
''', [
    ('Чем OpenAPI отличается от Swagger?', 'OpenAPI это стандарт описания API. Swagger это набор инструментов вокруг него, в том числе страница Swagger UI. Раньше стандарт тоже назывался Swagger, отсюда путаница.'),
    ('Зачем описание, если есть код?', 'По нему фронтенд и другие сервисы узнают контракт без чтения кода, а генераторы создают готовых клиентов.'),
], commands='dotnet add Warehouse.Api package Swashbuckle.AspNetCore.SwaggerUI\ndotnet add Warehouse.Api package Microsoft.AspNetCore.OpenApi --version 10.0.*',
    links=[('Microsoft Learn: OpenAPI в ASP.NET Core', f'{MSL}/aspnet/core/fundamentals/openapi/overview')])


ENTITIES = '''
namespace Warehouse.Api.Data;

public class Category
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
    public int? ParentId { get; set; }
}

public class Supplier
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
    public string City { get; set; } = "";
    public string? Phone { get; set; }
    public byte? Rating { get; set; }
}

public class Product
{
    public int Id { get; set; }
    public string Sku { get; set; } = "";
    public string Name { get; set; } = "";
    public int CategoryId { get; set; }
    public Category Category { get; set; } = null!;
    public int? SupplierId { get; set; }
    public Supplier? Supplier { get; set; }
    public decimal Price { get; set; }
    public decimal? WeightKg { get; set; }
    public bool IsActive { get; set; }
    public DateOnly CreatedAt { get; set; }
}

// Имя Warehouse занято пространством имен Warehouse.Api, поэтому класс называется иначе
public class WarehouseSite
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
    public string City { get; set; } = "";
}

public class StockItem
{
    public int WarehouseId { get; set; }
    public int ProductId { get; set; }
    public Product Product { get; set; } = null!;
    public int Quantity { get; set; }
}

public class Customer
{
    public int Id { get; set; }
    public string Name { get; set; } = "";
    public string? Email { get; set; }
    public string? City { get; set; }
    public DateOnly RegisteredAt { get; set; }
}

public class Order
{
    public int Id { get; set; }
    public int CustomerId { get; set; }
    public int WarehouseId { get; set; }
    public DateOnly OrderDate { get; set; }
    public string Status { get; set; } = "new";
    public List<OrderItem> Items { get; set; } = new();
}

public class OrderItem
{
    public int OrderId { get; set; }
    public int ProductId { get; set; }
    public Product Product { get; set; } = null!;
    public int Quantity { get; set; }
    public decimal UnitPrice { get; set; }
}

public class StockMovement
{
    public int Id { get; set; }
    public int WarehouseId { get; set; }
    public int ProductId { get; set; }
    public int Delta { get; set; }
    public string Reason { get; set; } = "";
    public DateTime MovedAt { get; set; }
}
'''

DBCONTEXT = '''
using Microsoft.EntityFrameworkCore;

namespace Warehouse.Api.Data;

public class WarehouseDbContext(DbContextOptions<WarehouseDbContext> options) : DbContext(options)
{
    public DbSet<Category> Categories => Set<Category>();
    public DbSet<Supplier> Suppliers => Set<Supplier>();
    public DbSet<Product> Products => Set<Product>();
    public DbSet<WarehouseSite> Warehouses => Set<WarehouseSite>();
    public DbSet<StockItem> Stock => Set<StockItem>();
    public DbSet<Customer> Customers => Set<Customer>();
    public DbSet<Order> Orders => Set<Order>();
    public DbSet<OrderItem> OrderItems => Set<OrderItem>();
    public DbSet<StockMovement> StockMovements => Set<StockMovement>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        // Составные ключи EF Core сам не угадает
        model.Entity<StockItem>().HasKey(s => new { s.WarehouseId, s.ProductId });
        model.Entity<OrderItem>().HasKey(i => new { i.OrderId, i.ProductId });

        model.Entity<Product>().Property(p => p.Price).HasPrecision(10, 2);
        model.Entity<Product>().Property(p => p.WeightKg).HasPrecision(8, 3);
        model.Entity<OrderItem>().Property(i => i.UnitPrice).HasPrecision(10, 2);

        // Дату движения ставит сама база
        model.Entity<StockMovement>().Property(m => m.MovedAt).HasDefaultValueSql("SYSDATETIME()");
    }
}
'''

PROGRAM_3 = '''
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddOpenApi();
builder.Services.AddDbContext<WarehouseDbContext>(options =>
    options.UseSqlServer(builder.Configuration.GetConnectionString("Warehouse")));

var app = builder.Build();

app.MapOpenApi();
app.UseSwaggerUI(options => options.SwaggerEndpoint("/openapi/v1.json", "Warehouse API"));
app.MapControllers();

app.Run();
'''

step('EF Core и база', 'Сущности, DbContext и первые данные из SQL Server', r'''
Теперь API нужны настоящие данные. База `Warehouse` это тот же склад, что в разделе SQL, но **постоянная**: изменения в ней остаются.
Создай ее кнопкой на [странице проекта](#/project).

## Как соединить ASP.NET Core и EF Core

Ты уже писал `DbContext` в модуле [Entity Framework Core](#/sql-lesson/s11-l1). Отличие одно: контекст не создают через `new`,
его выдает **контейнер зависимостей** (DI). Ты один раз описываешь, как создать контекст, а потом просишь его в конструкторе:

```csharp
// Program.cs: регистрация
builder.Services.AddDbContext<ShopDbContext>(o => o.UseSqlServer(builder.Configuration.GetConnectionString("Shop")));

// контроллер: контекст приходит сам, свой на каждый запрос
public class CitiesController(ShopDbContext db) : ControllerBase
{
    [HttpGet]
    public async Task<List<CityDto>> Get() =>
        await db.Cities.Select(c => new CityDto(c.Id, c.Name)).ToListAsync();
}
```

**DTO** (data transfer object) это отдельный класс для ответа. Наружу отдают его, а не сущность: так структура таблиц
не становится частью контракта, и лишние поля не утекают.

## Задание

1. Добавь пакет EF Core для SQL Server:

```powershell
dotnet add Warehouse.Api package Microsoft.EntityFrameworkCore.SqlServer --version 10.0.*
```

   Версия указана не зря: первое число должно совпадать с версией .NET проекта. Без нее поставится самая новая, и она может не подойти к .NET 10.
2. Создай сущности для всех девяти таблиц и `WarehouseDbContext`. Схему смотри в разделе [SQL](#/sql).
3. Строку подключения положи в `appsettings.json`:

```json
"ConnectionStrings": {
  "Warehouse": "Server=(localdb)\\MSSQLLocalDB;Database=Warehouse;Trusted_Connection=True;TrustServerCertificate=True"
}
```

4. Сделай `GET /api/categories`: массив всех категорий.

```json
[ { "id": 1, "name": "Продукты", "parentId": null } ]
```

> **Ловушка с именем.** Проект называется `Warehouse.Api`, значит `Warehouse` это уже пространство имен. Класс `Warehouse` будет с ним
> конфликтовать, и компилятор выдаст непонятную ошибку. Назови сущность иначе, например `WarehouseSite`.
''', [
    'в `WarehouseDbContext` есть все девять таблиц',
    '`GET /api/categories` возвращает все категории с полями `id`, `name`, `parentId`',
    'строка подключения лежит в `appsettings.json`, а не в коде',
], [
    'EF Core сопоставляет таблицу по имени свойства `DbSet`: `DbSet<StockItem> Stock` это таблица `Stock`.',
    'У `Stock` и `OrderItems` ключ из двух столбцов. Опиши его в `OnModelCreating`: `HasKey(x => new { x.OrderId, x.ProductId })`.',
    'Столбцы, которые в схеме `NULL`, должны быть `int?`, `string?` и так далее. Иначе EF Core упадет, встретив NULL.',
    'Предупреждение про `decimal`? Укажи точность как в базе: `HasPrecision(10, 2)`.',
], {
    'Warehouse.Api/Program.cs': PROGRAM_3,
    'Warehouse.Api/appsettings.json': r'''
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*",
  "ConnectionStrings": {
    "Warehouse": "Server=(localdb)\\MSSQLLocalDB;Database=Warehouse;Trusted_Connection=True;TrustServerCertificate=True"
  }
}
''',
    'Warehouse.Api/Data/Entities.cs': ENTITIES,
    'Warehouse.Api/Data/WarehouseDbContext.cs': DBCONTEXT,
    'Warehouse.Api/Dtos/CategoryDto.cs': '''
namespace Warehouse.Api.Dtos;

public record CategoryDto(int Id, string Name, int? ParentId);
''',
    'Warehouse.Api/Controllers/CategoriesController.cs': '''
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class CategoriesController(WarehouseDbContext db) : ControllerBase
{
    [HttpGet]
    public async Task<List<CategoryDto>> GetAll() =>
        await db.Categories
            .OrderBy(c => c.Id)
            .Select(c => new CategoryDto(c.Id, c.Name, c.ParentId))
            .ToListAsync();
}
''',
}, '''
* `Select` в DTO прямо в запросе: из базы читаются только нужные столбцы.
* Все сущности сложены в один файл, чтобы гайд был короче. В своем проекте лучше по файлу на класс.
* Строка подключения без пароля, поэтому ее можно хранить в репозитории. Пароли туда класть нельзя: для них есть `dotnet user-secrets` и переменные окружения.
''', [
    ('Какой срок жизни у DbContext в ASP.NET Core?', 'Scoped: один контекст на один HTTP-запрос. Делать его Singleton нельзя: контекст не потокобезопасен и копит отслеживаемые объекты.'),
    ('Зачем DTO, если можно вернуть сущность?', 'Чтобы контракт API не зависел от таблиц, не отдавать лишние поля и не получить бесконечный цикл при превращении связанных сущностей в JSON.'),
], commands='dotnet add Warehouse.Api package Microsoft.EntityFrameworkCore.SqlServer --version 10.0.*',
    links=[('Microsoft Learn: EF Core в ASP.NET Core', f'{MSL}/ef/core/dbcontext-configuration/'),
           ('Microsoft Learn: внедрение зависимостей', f'{MSL}/aspnet/core/fundamentals/dependency-injection')])


PRODUCT_DTO = '''
namespace Warehouse.Api.Dtos;

public record ProductDto(
    int Id, string Sku, string Name, int CategoryId, string CategoryName,
    int? SupplierId, decimal Price, decimal? WeightKg, bool IsActive);
'''

step('Чтение товаров', 'Список и один товар, код 404', r'''
`GET /api/products` возвращает список, `GET /api/products/5` один товар. Второй адрес содержит **параметр маршрута**:

```csharp
[HttpGet("{id:int}")]                                  // :int значит, что подходит только число
public async Task<ActionResult<CityDto>> GetById(int id)
{
    var city = await db.Cities.Where(c => c.Id == id)
        .Select(c => new CityDto(c.Id, c.Name))
        .FirstOrDefaultAsync();
    return city == null ? NotFound() : city;           // 404 или 200
}
```

`ActionResult<T>` позволяет вернуть и данные, и код ошибки. Для списка пустой результат это **200 и пустой массив**,
а не 404: список есть, просто в нем ничего нет.

## Задание

Товар в ответе выглядит так. Обрати внимание: рядом с `categoryId` есть **название категории** из другой таблицы.

```json
{
  "id": 1, "sku": "TLS-001", "name": "Молоток", "categoryId": 6, "categoryName": "Инструменты",
  "supplierId": 2, "price": 245.00, "weightKg": 0.8, "isActive": true
}
```

1. `GET /api/products/{id}`: товар или 404.
2. `GET /api/products`: пока просто массив всех товаров. Товары, снятые с продажи (`isActive = false`), тоже показывай: у них есть признак.
''', [
    'в ответе есть `categoryName`',
    'у товара без поставщика или веса эти поля равны `null`',
    'несуществующий id дает 404',
], [
    'Название категории бери через навигационное свойство: `p.Category.Name` внутри `Select`. EF Core сам сделает `JOIN`.',
    '`Include` не нужен: внутри `Select` связанные данные подтягиваются и без него.',
], {
    'Warehouse.Api/Dtos/ProductDto.cs': PRODUCT_DTO,
    'Warehouse.Api/Controllers/ProductsController.cs': '''
using System.Linq.Expressions;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ProductsController(WarehouseDbContext db) : ControllerBase
{
    // Одна проекция на все методы: поля не разойдутся
    static readonly Expression<Func<Product, ProductDto>> ToDto = p => new ProductDto(
        p.Id, p.Sku, p.Name, p.CategoryId, p.Category.Name, p.SupplierId, p.Price, p.WeightKg, p.IsActive);

    [HttpGet]
    public async Task<List<ProductDto>> GetAll() =>
        await db.Products.OrderBy(p => p.Id).Select(ToDto).ToListAsync();

    [HttpGet("{id:int}")]
    public async Task<ActionResult<ProductDto>> GetById(int id)
    {
        var product = await db.Products.Where(p => p.Id == id).Select(ToDto).FirstOrDefaultAsync();
        return product == null ? NotFound() : product;
    }
}
''',
}, '''
* Проекция вынесена в `Expression`, а не в обычный метод. Обычный метод EF Core не сможет перевести в SQL.
* `Where(...).Select(...).FirstOrDefaultAsync()` читает одну строку и только нужные столбцы. `FindAsync` прочитал бы всю сущность, а название категории пришлось бы искать вторым запросом.
''', [
    ('Что такое проблема N+1?', 'Один запрос за списком и еще по запросу на каждый элемент, например за названием категории. Лечится проекцией в `Select` или `Include`.'),
    ('Когда вернуть 404, а когда 200 с пустым списком?', '404 - когда нет самого ресурса по адресу (`/products/999`). Пустой список это нормальный ответ на вопрос "какие товары есть".'),
], links=[('Microsoft Learn: маршрутизация к контроллерам', f'{MSL}/aspnet/core/mvc/controllers/routing')])


step('Фильтры и страницы', 'Поиск, категория, page и pageSize', r'''
Тридцать товаров можно отдать целиком, а сто тысяч нельзя: ответ будет огромным. Поэтому списки отдают **страницами**.

## Параметры запроса

Все, что после `?` в адресе, приходит в параметры метода. `[ApiController]` сам проверяет атрибуты и отвечает 400:

```csharp
// GET /api/cities?name=киев&limit=10
[HttpGet]
public async Task<List<CityDto>> Get(string? name, [Range(1, 50)] int limit = 10)
```

Запрос удобно собирать по частям: пока нет `ToListAsync`, в базу ничего не уходит.

```csharp
var query = db.Cities.AsQueryable();
if (!string.IsNullOrWhiteSpace(name)) query = query.Where(c => c.Name.Contains(name));
var total = await query.CountAsync();                                       // сколько всего подошло
var page = await query.OrderBy(c => c.Id).Skip(20).Take(10).ToListAsync();  // третья страница по 10
```

## Задание

Измени `GET /api/products`, теперь он возвращает объект:

```json
{ "items": [ ... ], "total": 30, "page": 1, "pageSize": 20 }
```

| Параметр | Что делает | По умолчанию |
|---|---|---|
| `search` | часть названия **или** артикула | без фильтра |
| `categoryId` | товары категории | без фильтра |
| `page` | номер страницы с 1, меньше 1 это 400 | 1 |
| `pageSize` | от 1 до 100, иначе 400 | 20 |

Сортировка по `id`. `total` это количество **после** фильтров, но **до** разбивки на страницы.
''', [
    'фильтры работают по отдельности и вместе',
    '`total` считается с учетом фильтров',
    'страница за концом списка это 200 и пустой `items`',
    '`page=0` и `pageSize=101` дают 400',
], [
    'Пропустить нужно `(page - 1) * pageSize` строк.',
    'Сначала фильтры, потом `CountAsync`, потом `OrderBy`, `Skip` и `Take`. Если посчитать после `Take`, `total` будет равен размеру страницы.',
    'Для ответа сделай обобщенный record: `PagedResult<T>(List<T> Items, int Total, int Page, int PageSize)`. Пригодится и для других списков.',
], {
    'Warehouse.Api/Dtos/PagedResult.cs': '''
namespace Warehouse.Api.Dtos;

public record PagedResult<T>(List<T> Items, int Total, int Page, int PageSize);
''',
    'Warehouse.Api/Controllers/ProductsController.cs': '''
using System.ComponentModel.DataAnnotations;
using System.Linq.Expressions;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ProductsController(WarehouseDbContext db) : ControllerBase
{
    static readonly Expression<Func<Product, ProductDto>> ToDto = p => new ProductDto(
        p.Id, p.Sku, p.Name, p.CategoryId, p.Category.Name, p.SupplierId, p.Price, p.WeightKg, p.IsActive);

    [HttpGet]
    public async Task<PagedResult<ProductDto>> GetPage(
        string? search,
        int? categoryId,
        [Range(1, 1_000_000)] int page = 1,
        [Range(1, 100)] int pageSize = 20)
    {
        var query = db.Products.AsQueryable();
        if (!string.IsNullOrWhiteSpace(search))
            query = query.Where(p => p.Name.Contains(search) || p.Sku.Contains(search));
        if (categoryId != null)
            query = query.Where(p => p.CategoryId == categoryId);

        var total = await query.CountAsync();
        var items = await query
            .OrderBy(p => p.Id)
            .Skip((page - 1) * pageSize)
            .Take(pageSize)
            .Select(ToDto)
            .ToListAsync();
        return new PagedResult<ProductDto>(items, total, page, pageSize);
    }

    [HttpGet("{id:int}")]
    public async Task<ActionResult<ProductDto>> GetById(int id)
    {
        var product = await db.Products.Where(p => p.Id == id).Select(ToDto).FirstOrDefaultAsync();
        return product == null ? NotFound() : product;
    }
}
''',
}, '''
* `pageSize` ограничен сверху: иначе кто-нибудь попросит миллион строк и положит сервер.
* `OrderBy` обязателен: без него SQL Server не обещает порядок, и один товар может попасть на две страницы.
* `Contains` превращается в `LIKE '%...%'`. Индекс такому поиску не помогает, вспомни модуль про индексы. Для склада это нормально, для большого каталога берут полнотекстовый поиск.
''', [
    ('Чем IQueryable отличается от IEnumerable?', '`IQueryable` хранит выражение и переводится в SQL, фильтры выполняет база. С `IEnumerable` данные сначала приедут в память, а фильтровать будет C#.'),
    ('Чем плох Skip/Take на больших таблицах?', 'Базе приходится прочитать и выбросить все пропущенные строки. На далеких страницах берут keyset pagination: `WHERE Id > последний_id`.'),
], links=[('Microsoft Learn: разбивка на страницы в EF Core', f'{MSL}/ef/core/querying/pagination')])


PRODUCT_INPUT = '''
using System.ComponentModel.DataAnnotations;

namespace Warehouse.Api.Dtos;

public class ProductCreateDto
{
    [Required, StringLength(20)]
    public string Sku { get; set; } = "";

    [Required, StringLength(100)]
    public string Name { get; set; } = "";

    public int CategoryId { get; set; }
    public int? SupplierId { get; set; }

    [Range(0, 99_999_999)]
    public decimal Price { get; set; }

    [Range(0, 99_999)]
    public decimal? WeightKg { get; set; }
}

public class ProductUpdateDto : ProductCreateDto
{
    public bool IsActive { get; set; } = true;
}
'''

step('Создание и изменение', 'POST, PUT, DELETE, проверка данных и коды ошибок', r'''
Чтение не может испортить данные, а запись может. Поэтому половина работы здесь это **отказы**: понятный код и понятное сообщение.

| Код | Когда |
|---|---|
| 201 Created | создано; в заголовке `Location` адрес новой записи |
| 204 No Content | сделано, показать нечего |
| 400 Bad Request | запрос неправильный: пустое название, цена меньше нуля, нет такой категории |
| 404 Not Found | нет записи, на которую указывает **адрес** |
| 409 Conflict | запрос правильный, но мешает состояние данных: артикул уже занят |

Правило для всего проекта: **id в адресе не найден - 404, id в теле не найден - 400**.

## Проверка данных

Простые правила пишут атрибутами на DTO, `[ApiController]` проверит их до входа в метод. Правила, для которых нужна база, проверяют в коде:

```csharp
public class CityCreateDto
{
    [Required, StringLength(50)] public string Name { get; set; } = "";
    public int CountryId { get; set; }
}

[HttpPost]
public async Task<ActionResult<CityDto>> Create(CityCreateDto dto)
{
    if (!await db.Countries.AnyAsync(c => c.Id == dto.CountryId))
        return Problem(statusCode: 400, detail: "Такой страны нет");
    // ... Add и SaveChangesAsync
    return CreatedAtAction(nameof(GetById), new { id = city.Id }, result);   // 201 и Location
}
```

`Problem(...)` отвечает в стандартном формате **ProblemDetails**: поля `title`, `status`, `detail`.

## Задание

1. `POST /api/products` с телом `{ sku, name, categoryId, supplierId, price, weightKg }`: 201, `Location` и товар в ответе.
   Новый товар активен, `CreatedAt` это сегодня.
2. `PUT /api/products/{id}`: то же тело плюс `isActive`, ответ 204. PUT **заменяет** товар целиком: если `supplierId` не пришел, он становится `null`.
3. `DELETE /api/products/{id}`: 204. Строку из таблицы не удаляй, поставь `IsActive = false`.
   На товар ссылаются старые заказы, и удалить его не даст внешний ключ. Это называется **мягкое удаление**.
4. Ошибки: 400, 404 и 409 по таблице выше.
''', [
    'POST возвращает 201 и правильный `Location`',
    'плохие данные дают 400, занятый артикул 409 (и в POST, и в PUT)',
    'после DELETE строка остается в таблице с `IsActive = 0`',
], [
    'Для POST и PUT нужны разные DTO: в POST нет `isActive`. Можно унаследовать второй от первого.',
    'Для 201 используй `CreatedAtAction(nameof(GetById), new { id }, dto)`: он сам построит заголовок `Location`.',
    'При проверке артикула в PUT не забудь исключить сам товар: `p.Sku == dto.Sku && p.Id != id`.',
    'В PUT загрузи товар через `FindAsync`, поменяй свойства и вызови `SaveChangesAsync`: EF Core сам составит `UPDATE`.',
], {
    'Warehouse.Api/Dtos/ProductInput.cs': PRODUCT_INPUT,
    'Warehouse.Api/Controllers/ProductsController.cs': '''
using System.ComponentModel.DataAnnotations;
using System.Linq.Expressions;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ProductsController(WarehouseDbContext db) : ControllerBase
{
    static readonly Expression<Func<Product, ProductDto>> ToDto = p => new ProductDto(
        p.Id, p.Sku, p.Name, p.CategoryId, p.Category.Name, p.SupplierId, p.Price, p.WeightKg, p.IsActive);

    [HttpGet]
    public async Task<PagedResult<ProductDto>> GetPage(
        string? search,
        int? categoryId,
        [Range(1, 1_000_000)] int page = 1,
        [Range(1, 100)] int pageSize = 20)
    {
        var query = db.Products.AsQueryable();
        if (!string.IsNullOrWhiteSpace(search))
            query = query.Where(p => p.Name.Contains(search) || p.Sku.Contains(search));
        if (categoryId != null)
            query = query.Where(p => p.CategoryId == categoryId);

        var total = await query.CountAsync();
        var items = await query
            .OrderBy(p => p.Id)
            .Skip((page - 1) * pageSize)
            .Take(pageSize)
            .Select(ToDto)
            .ToListAsync();
        return new PagedResult<ProductDto>(items, total, page, pageSize);
    }

    [HttpGet("{id:int}")]
    public async Task<ActionResult<ProductDto>> GetById(int id)
    {
        var product = await db.Products.Where(p => p.Id == id).Select(ToDto).FirstOrDefaultAsync();
        return product == null ? NotFound() : product;
    }

    [HttpPost]
    public async Task<ActionResult<ProductDto>> Create(ProductCreateDto dto)
    {
        if (await FindProblem(dto, id: null) is { } problem) return problem;

        var product = new Product { IsActive = true, CreatedAt = DateOnly.FromDateTime(DateTime.Today) };
        Fill(product, dto);
        db.Products.Add(product);
        await db.SaveChangesAsync();

        var result = await db.Products.Where(p => p.Id == product.Id).Select(ToDto).FirstAsync();
        return CreatedAtAction(nameof(GetById), new { id = product.Id }, result);
    }

    [HttpPut("{id:int}")]
    public async Task<IActionResult> Update(int id, ProductUpdateDto dto)
    {
        var product = await db.Products.FindAsync(id);
        if (product == null) return NotFound();
        if (await FindProblem(dto, id) is { } problem) return problem;

        Fill(product, dto);
        product.IsActive = dto.IsActive;
        await db.SaveChangesAsync();
        return NoContent();
    }

    [HttpDelete("{id:int}")]
    public async Task<IActionResult> Delete(int id)
    {
        var product = await db.Products.FindAsync(id);
        if (product == null) return NotFound();
        product.IsActive = false;
        await db.SaveChangesAsync();
        return NoContent();
    }

    static void Fill(Product product, ProductCreateDto dto)
    {
        product.Sku = dto.Sku;
        product.Name = dto.Name;
        product.CategoryId = dto.CategoryId;
        product.SupplierId = dto.SupplierId;
        product.Price = dto.Price;
        product.WeightKg = dto.WeightKg;
    }

    // Проверки, для которых нужна база. null значит, что все в порядке
    async Task<ObjectResult?> FindProblem(ProductCreateDto dto, int? id)
    {
        if (!await db.Categories.AnyAsync(c => c.Id == dto.CategoryId))
            return Problem(statusCode: 400, detail: $"Категории {dto.CategoryId} нет");
        if (dto.SupplierId != null && !await db.Suppliers.AnyAsync(s => s.Id == dto.SupplierId))
            return Problem(statusCode: 400, detail: $"Поставщика {dto.SupplierId} нет");
        if (await db.Products.AnyAsync(p => p.Sku == dto.Sku && p.Id != id))
            return Problem(statusCode: 409, detail: $"Артикул {dto.Sku} уже занят");
        return null;
    }
}
''',
}, '''
* Проверка артикула заранее нужна ради понятного ответа. Последнее слово за ограничением `UNIQUE` в базе: если два одинаковых товара придут одновременно, второй запрос упадет на нем и данные останутся правильными.
* Контроллер разросся: он и отвечает на HTTP, и ходит в базу, и знает правила. Именно это исправит следующий шаг.
''', [
    ('Чем PUT отличается от PATCH?', 'PUT заменяет ресурс целиком, PATCH меняет только переданные поля.'),
    ('Какие методы HTTP идемпотентны?', 'GET, PUT и DELETE: повтор запроса приводит к тому же состоянию. POST нет: два одинаковых запроса создадут две записи.'),
    ('Зачем мягкое удаление?', 'Чтобы сохранить историю и связи: старые заказы должны показывать товар, который больше не продается. Минус: про `IsActive` надо помнить в запросах.'),
], links=[('Microsoft Learn: проверка модели', f'{MSL}/aspnet/core/mvc/models/validation'),
          ('Microsoft Learn: обработка ошибок в Web API', f'{MSL}/aspnet/core/web-api/handle-errors')])
