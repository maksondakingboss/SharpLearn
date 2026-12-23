"""Проект "Склад", шаги 7-12: слои, остатки, заказы, миграции, тесты."""
from projfw import step
from p01_06 import MSL, ENTITIES, DBCONTEXT


def program(*services):
    regs = '\n'.join(f'builder.Services.AddScoped<{s}>();' for s in services)
    return f'''
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Errors;
using Warehouse.Api.Repositories;
using Warehouse.Api.Services;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddOpenApi();
builder.Services.AddProblemDetails();
builder.Services.AddExceptionHandler<ApiExceptionHandler>();
builder.Services.AddDbContext<WarehouseDbContext>(options =>
    options.UseSqlServer(builder.Configuration.GetConnectionString("Warehouse")));

{regs}

var app = builder.Build();

app.UseExceptionHandler();
app.MapOpenApi();
app.UseSwaggerUI(options => options.SwaggerEndpoint("/openapi/v1.json", "Warehouse API"));
app.MapControllers();

app.Run();
'''


REG7 = ('ICategoryRepository, CategoryRepository', 'IProductRepository, ProductRepository', 'ProductService')
REG8 = REG7 + ('IStockRepository, StockRepository', 'IUnitOfWork, UnitOfWork', 'StockService')
REG9 = REG8 + ('IOrderRepository, OrderRepository', 'OrderService')

IPRODUCTS_7 = '''
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public interface IProductRepository
{
    Task<PagedResult<ProductDto>> GetPageAsync(string? search, int? categoryId, int page, int pageSize);
    Task<ProductDto?> GetDtoAsync(int id);
    Task<Product?> FindAsync(int id);
    Task<bool> SkuExistsAsync(string sku, int? exceptId);
    Task<bool> SupplierExistsAsync(int id);
    void Add(Product product);
    Task SaveAsync();
}
'''
PRODUCTS_7 = '''
using System.Linq.Expressions;
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public class ProductRepository(WarehouseDbContext db) : IProductRepository
{
    static readonly Expression<Func<Product, ProductDto>> ToDto = p => new ProductDto(
        p.Id, p.Sku, p.Name, p.CategoryId, p.Category.Name, p.SupplierId, p.Price, p.WeightKg, p.IsActive);

    public async Task<PagedResult<ProductDto>> GetPageAsync(string? search, int? categoryId, int page, int pageSize)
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

    public Task<ProductDto?> GetDtoAsync(int id) =>
        db.Products.Where(p => p.Id == id).Select(ToDto).FirstOrDefaultAsync();

    public async Task<Product?> FindAsync(int id) => await db.Products.FindAsync(id);

    public Task<bool> SkuExistsAsync(string sku, int? exceptId) =>
        db.Products.AnyAsync(p => p.Sku == sku && p.Id != exceptId);

    public Task<bool> SupplierExistsAsync(int id) => db.Suppliers.AnyAsync(s => s.Id == id);

    public void Add(Product product) => db.Products.Add(product);

    public Task SaveAsync() => db.SaveChangesAsync();
}
'''

step('Repository, сервисы и DI', 'Разложить код по слоям и ничего не сломать', r'''
Контроллер товаров делает три дела сразу: отвечает на HTTP, проверяет правила и ходит в базу. Проверить правила юнит-тестом нельзя:
для этого нужна настоящая база. Разнесем обязанности, это буква S из модуля [SOLID](#/lesson/m14-l2).

| Слой | Знает | Не знает |
|---|---|---|
| Controller | адреса, коды ответов, JSON | как устроена база |
| Service | правила склада | что такое HTTP и SQL |
| Repository | запросы EF Core | зачем они нужны |

Зависимости идут через **интерфейсы**: сервис просит `IProductRepository`, а какой класс подставить, решает контейнер.

```csharp
builder.Services.AddScoped<ICityRepository, CityRepository>();   // просят интерфейс, получают класс
builder.Services.AddScoped<CityService>();

public class CityService(ICityRepository cities) { ... }
```

## Как сервису сообщить об ошибке

Сервис не знает про коды HTTP, поэтому бросает **свое исключение**: `NotFoundException`, `ConflictException`, `BadRequestException`.
Один общий обработчик превращает их в 404, 409 и 400:

```csharp
public class ApiExceptionHandler : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext context, Exception e, CancellationToken ct)
    {
        // вернуть false, если это не наше исключение: тогда будет обычный 500
    }
}
```

В `Program.cs` его подключают `AddExceptionHandler<ApiExceptionHandler>()`, `AddProblemDetails()` и `app.UseExceptionHandler()`.

## Задание

1. Папки `Repositories`, `Services`, `Errors`.
2. `IProductRepository` и `ProductRepository`: все запросы к товарам. Категории тоже вынеси в репозиторий.
3. `ProductService`: правила создания, изменения и удаления.
4. В контроллерах не осталось `WarehouseDbContext` и `if` с правилами.

> **Кнопка проверяет только поведение.** SharpLearn видит ответы API, но не твой код. Она скажет, что ничего не сломалось,
> а разложен ли код по слоям, проверь сам по списку ниже.
''', [
    'в папке `Controllers` нет ни одного упоминания `WarehouseDbContext`',
    'в `Services` нет `using Microsoft.EntityFrameworkCore` и `Microsoft.AspNetCore`',
    'все проверки шагов 1-6 проходят',
], [
    'Двигайся маленькими шагами: сначала перенеси чтение, проверь, потом создание, проверь.',
    'Ошибка `Unable to resolve service for type ...` значит, что класс или интерфейс не зарегистрирован в `Program.cs`.',
    'Репозиторий, сервис и контекст регистрируй как Scoped: у всех один и тот же срок жизни, один HTTP-запрос.',
    'В обработчике ошибок выбери код через `switch` по типу исключения, а ответ напиши через `IProblemDetailsService`.',
], {
    'Warehouse.Api/Program.cs': program(*REG7),
    'Warehouse.Api/Errors/ApiExceptions.cs': '''
namespace Warehouse.Api.Errors;

public class NotFoundException(string message) : Exception(message);
public class BadRequestException(string message) : Exception(message);
public class ConflictException(string message) : Exception(message);
''',
    'Warehouse.Api/Errors/ApiExceptionHandler.cs': '''
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;

namespace Warehouse.Api.Errors;

public class ApiExceptionHandler(IProblemDetailsService problems) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext context, Exception e, CancellationToken ct)
    {
        int? status = e switch
        {
            BadRequestException => 400,
            NotFoundException => 404,
            ConflictException => 409,
            _ => null,
        };
        if (status == null) return false;   // чужая ошибка: пусть будет обычный 500

        context.Response.StatusCode = status.Value;
        return await problems.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = context,
            ProblemDetails = new ProblemDetails { Status = status, Detail = e.Message },
        });
    }
}
''',
    'Warehouse.Api/Repositories/CategoryRepository.cs': '''
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public interface ICategoryRepository
{
    Task<List<CategoryDto>> GetAllAsync();
    Task<bool> ExistsAsync(int id);
}

public class CategoryRepository(WarehouseDbContext db) : ICategoryRepository
{
    public Task<List<CategoryDto>> GetAllAsync() =>
        db.Categories.OrderBy(c => c.Id).Select(c => new CategoryDto(c.Id, c.Name, c.ParentId)).ToListAsync();

    public Task<bool> ExistsAsync(int id) => db.Categories.AnyAsync(c => c.Id == id);
}
''',
    'Warehouse.Api/Repositories/IProductRepository.cs': IPRODUCTS_7,
    'Warehouse.Api/Repositories/ProductRepository.cs': PRODUCTS_7,
    'Warehouse.Api/Services/ProductService.cs': '''
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;
using Warehouse.Api.Errors;
using Warehouse.Api.Repositories;

namespace Warehouse.Api.Services;

public class ProductService(IProductRepository products, ICategoryRepository categories)
{
    public Task<PagedResult<ProductDto>> GetPageAsync(string? search, int? categoryId, int page, int pageSize) =>
        products.GetPageAsync(search, categoryId, page, pageSize);

    public async Task<ProductDto> GetAsync(int id) =>
        await products.GetDtoAsync(id) ?? throw new NotFoundException($"Товара {id} нет");

    public async Task<ProductDto> CreateAsync(ProductCreateDto dto)
    {
        await CheckAsync(dto, id: null);
        var product = new Product { IsActive = true, CreatedAt = DateOnly.FromDateTime(DateTime.Today) };
        Fill(product, dto);
        products.Add(product);
        await products.SaveAsync();
        return await GetAsync(product.Id);
    }

    public async Task UpdateAsync(int id, ProductUpdateDto dto)
    {
        var product = await FindAsync(id);
        await CheckAsync(dto, id);
        Fill(product, dto);
        product.IsActive = dto.IsActive;
        await products.SaveAsync();
    }

    public async Task DeleteAsync(int id)
    {
        var product = await FindAsync(id);
        product.IsActive = false;
        await products.SaveAsync();
    }

    async Task<Product> FindAsync(int id) =>
        await products.FindAsync(id) ?? throw new NotFoundException($"Товара {id} нет");

    async Task CheckAsync(ProductCreateDto dto, int? id)
    {
        if (!await categories.ExistsAsync(dto.CategoryId))
            throw new BadRequestException($"Категории {dto.CategoryId} нет");
        if (dto.SupplierId is { } supplierId && !await products.SupplierExistsAsync(supplierId))
            throw new BadRequestException($"Поставщика {supplierId} нет");
        if (await products.SkuExistsAsync(dto.Sku, id))
            throw new ConflictException($"Артикул {dto.Sku} уже занят");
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
}
''',
    'Warehouse.Api/Controllers/CategoriesController.cs': '''
using Microsoft.AspNetCore.Mvc;
using Warehouse.Api.Dtos;
using Warehouse.Api.Repositories;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class CategoriesController(ICategoryRepository categories) : ControllerBase
{
    [HttpGet]
    public Task<List<CategoryDto>> GetAll() => categories.GetAllAsync();
}
''',
    'Warehouse.Api/Controllers/ProductsController.cs': '''
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;
using Warehouse.Api.Dtos;
using Warehouse.Api.Services;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ProductsController(ProductService products) : ControllerBase
{
    [HttpGet]
    public Task<PagedResult<ProductDto>> GetPage(
        string? search,
        int? categoryId,
        [Range(1, 1_000_000)] int page = 1,
        [Range(1, 100)] int pageSize = 20) =>
        products.GetPageAsync(search, categoryId, page, pageSize);

    [HttpGet("{id:int}")]
    public Task<ProductDto> GetById(int id) => products.GetAsync(id);

    [HttpPost]
    public async Task<ActionResult<ProductDto>> Create(ProductCreateDto dto)
    {
        var product = await products.CreateAsync(dto);
        return CreatedAtAction(nameof(GetById), new { id = product.Id }, product);
    }

    [HttpPut("{id:int}")]
    public async Task<IActionResult> Update(int id, ProductUpdateDto dto)
    {
        await products.UpdateAsync(id, dto);
        return NoContent();
    }

    [HttpDelete("{id:int}")]
    public async Task<IActionResult> Delete(int id)
    {
        await products.DeleteAsync(id);
        return NoContent();
    }
}
''',
}, '''
* Категории идут из контроллера сразу в репозиторий: правил там нет, и сервис, который только передает вызов дальше, ничего не дал бы.
* Репозиторий возвращает готовые данные, а не `IQueryable`. Иначе запросы снова расползутся по всему проекту.
* Сущность и DTO живут рядом: `FindAsync` дает сущность, чтобы ее менять, а `GetDtoAsync` готовый ответ, чтобы его отдать.
''', [
    ('Чем отличаются Singleton, Scoped и Transient?', 'Singleton один на все приложение, Scoped один на HTTP-запрос, Transient новый при каждом обращении. Нельзя просить Scoped внутри Singleton: он застрянет там навсегда.'),
    ('Нужен ли Repository, если есть EF Core?', 'Спорный вопрос, и это хороший ответ. `DbContext` сам по себе уже репозиторий и unit of work. Отдельный слой оправдан, когда нужны юнит-тесты сервисов без базы и одно место для запросов. В маленьком проекте он может быть лишним.'),
    ('Исключения или Result для ожидаемых ошибок?', 'Исключения проще: сервис не таскает коды через все слои. Минус в том, что они дороже и не видны в сигнатуре метода. Поэтому в некоторых проектах возвращают объект `Result`.'),
], links=[('Microsoft Learn: обработка ошибок', f'{MSL}/aspnet/core/fundamentals/error-handling'),
          ('Microsoft Learn: сроки жизни служб', f'{MSL}/dotnet/core/extensions/dependency-injection')], after_hints=True)


STOCK_DTO_8 = '''
using System.ComponentModel.DataAnnotations;

namespace Warehouse.Api.Dtos;

public record StockDto(int WarehouseId, int ProductId, string ProductName, int Quantity);

public class ReceiveDto
{
    public int WarehouseId { get; set; }
    public int ProductId { get; set; }

    [Range(1, 1_000_000)]
    public int Quantity { get; set; }
}
'''
ISTOCK_8 = '''
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public interface IStockRepository
{
    Task<List<StockDto>> GetAsync(int? warehouseId, int? productId);
    Task<bool> WarehouseExistsAsync(int id);
    /// <summary>Увеличивает остаток. Если товара на складе еще не было, создает строку.</summary>
    Task AddQuantityAsync(int warehouseId, int productId, int quantity);
    void AddMovement(int warehouseId, int productId, int delta, string reason);
}
'''
STOCK_8 = '''
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public class StockRepository(WarehouseDbContext db) : IStockRepository
{
    public Task<List<StockDto>> GetAsync(int? warehouseId, int? productId)
    {
        var query = db.Stock.AsQueryable();
        if (warehouseId != null) query = query.Where(s => s.WarehouseId == warehouseId);
        if (productId != null) query = query.Where(s => s.ProductId == productId);
        return query
            .OrderBy(s => s.WarehouseId).ThenBy(s => s.ProductId)
            .Select(s => new StockDto(s.WarehouseId, s.ProductId, s.Product.Name, s.Quantity))
            .ToListAsync();
    }

    public Task<bool> WarehouseExistsAsync(int id) => db.Warehouses.AnyAsync(w => w.Id == id);

    public async Task AddQuantityAsync(int warehouseId, int productId, int quantity)
    {
        var updated = await db.Stock
            .Where(s => s.WarehouseId == warehouseId && s.ProductId == productId)
            .ExecuteUpdateAsync(set => set.SetProperty(s => s.Quantity, s => s.Quantity + quantity));
        if (updated == 0)
            db.Stock.Add(new StockItem { WarehouseId = warehouseId, ProductId = productId, Quantity = quantity });
    }

    public void AddMovement(int warehouseId, int productId, int delta, string reason) =>
        db.StockMovements.Add(new StockMovement { WarehouseId = warehouseId, ProductId = productId, Delta = delta, Reason = reason });
}
'''
STOCK_CTRL_8 = '''
using Microsoft.AspNetCore.Mvc;
using Warehouse.Api.Dtos;
using Warehouse.Api.Services;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class StockController(StockService stock) : ControllerBase
{
    [HttpGet]
    public Task<List<StockDto>> Get(int? warehouseId, int? productId) => stock.GetAsync(warehouseId, productId);

    [HttpPost("receive")]
    public Task<StockDto> Receive(ReceiveDto dto) => stock.ReceiveAsync(dto);
}
'''
STOCK_SVC_8 = '''
using Warehouse.Api.Dtos;
using Warehouse.Api.Errors;
using Warehouse.Api.Repositories;

namespace Warehouse.Api.Services;

public class StockService(IStockRepository stock, IProductRepository products, IUnitOfWork unitOfWork)
{
    public Task<List<StockDto>> GetAsync(int? warehouseId, int? productId) => stock.GetAsync(warehouseId, productId);

    public async Task<StockDto> ReceiveAsync(ReceiveDto dto)
    {
        if (!await stock.WarehouseExistsAsync(dto.WarehouseId))
            throw new BadRequestException($"Склада {dto.WarehouseId} нет");
        if (await products.FindAsync(dto.ProductId) == null)
            throw new BadRequestException($"Товара {dto.ProductId} нет");

        await unitOfWork.InTransactionAsync(async () =>
        {
            await stock.AddQuantityAsync(dto.WarehouseId, dto.ProductId, dto.Quantity);
            stock.AddMovement(dto.WarehouseId, dto.ProductId, dto.Quantity, "receive");
            await unitOfWork.SaveAsync();
        });
        return (await stock.GetAsync(dto.WarehouseId, dto.ProductId)).Single();
    }
}
'''

step('Остатки', 'Приемка товара и журнал движений', r'''
Остаток это главное число склада, и просто поменять его мало. Нужно еще записать, **почему** оно изменилось: для этого есть таблица
`StockMovements`. Две записи должны появиться вместе или не появиться вовсе. Вспомни модуль про [транзакции](#/sql-lesson/s08-l1).

## Потерянное обновление

Очевидный код читает остаток, прибавляет и сохраняет:

```csharp
var row = await db.Counters.FindAsync(id);   // прочитали 10
row.Value += 5;                              // а в этот момент другой запрос тоже прочитал 10
await db.SaveChangesAsync();                 // записали 15, чужое изменение пропало
```

Пусть прибавляет сама база: `UPDATE ... SET Value = Value + 5`. В EF Core это `ExecuteUpdateAsync`:

```csharp
var rows = await db.Counters.Where(c => c.Id == id)
    .ExecuteUpdateAsync(set => set.SetProperty(c => c.Value, c => c.Value + 5));   // сколько строк изменилось
```

`ExecuteUpdateAsync` выполняется **сразу**, а `Add` ждет `SaveChangesAsync`. Чтобы они были одним целым, нужна явная транзакция:

```csharp
await using var tx = await db.Database.BeginTransactionAsync();
// ... ExecuteUpdateAsync, Add, SaveChangesAsync
await tx.CommitAsync();     // не дошли сюда из-за исключения: все откатится
```

Сервису транзакция нужна, а `DbContext` он не видит. Спрячь ее за интерфейс `IUnitOfWork`.

## Задание

1. `GET /api/stock?warehouseId=&productId=`: массив, оба параметра необязательны.

```json
[ { "warehouseId": 1, "productId": 5, "productName": "Молоко", "quantity": 40 } ]
```

2. `POST /api/stock/receive` с телом `{ warehouseId, productId, quantity }`: увеличь остаток и добавь движение с `Delta = quantity` и `Reason = "receive"`.
   Ответ 200 и новая строка остатка в том же формате.
3. Если товара на этом складе еще не было, строка в `Stock` должна появиться.
4. `quantity` меньше 1, нет такого склада или товара: 400.
''', [
    'вторая приемка прибавляет к остатку, а не заменяет его',
    'на каждую приемку одна строка в `StockMovements`',
    'изменение остатка и запись движения в одной транзакции',
], [
    '`ExecuteUpdateAsync` возвращает число измененных строк. Ноль значит, что товара на складе еще не было: добавь строку.',
    '`MovedAt` заполнять не нужно: дату ставит база, если в `OnModelCreating` указан `HasDefaultValueSql("SYSDATETIME()")`.',
    'Метод `IUnitOfWork` может принимать действие: `Task InTransactionAsync(Func<Task> action)`. Внутри начни транзакцию, выполни действие и сделай commit.',
], {
    'Warehouse.Api/Program.cs': program(*REG8),
    'Warehouse.Api/Dtos/StockDto.cs': STOCK_DTO_8,
    'Warehouse.Api/Repositories/IStockRepository.cs': ISTOCK_8,
    'Warehouse.Api/Repositories/StockRepository.cs': STOCK_8,
    'Warehouse.Api/Repositories/UnitOfWork.cs': '''
using Warehouse.Api.Data;

namespace Warehouse.Api.Repositories;

public interface IUnitOfWork
{
    Task SaveAsync();
    /// <summary>Выполняет действие в транзакции. Исключение внутри отменяет все изменения.</summary>
    Task InTransactionAsync(Func<Task> action);
}

public class UnitOfWork(WarehouseDbContext db) : IUnitOfWork
{
    public Task SaveAsync() => db.SaveChangesAsync();

    public async Task InTransactionAsync(Func<Task> action)
    {
        await using var transaction = await db.Database.BeginTransactionAsync();
        await action();
        await transaction.CommitAsync();
    }
}
''',
    'Warehouse.Api/Services/StockService.cs': STOCK_SVC_8,
    'Warehouse.Api/Controllers/StockController.cs': STOCK_CTRL_8,
}, '''
* Все репозитории одного запроса получают один и тот же `DbContext` (Scoped), поэтому транзакция из `UnitOfWork` действует на них всех.
* Остаток читается заново после приемки: ответ показывает то, что реально лежит в базе.
* Остался редкий случай: две **первые** приемки одного товара одновременно. Обе увидят ноль строк, вторая упадет на первичном ключе и откатится. Данные верны, клиент получит 500 и повторит запрос. В рабочей системе это ловят и повторяют автоматически.
''', [
    ('Что такое Unit of Work?', 'Группа изменений, которая сохраняется целиком. В EF Core эту роль играет сам `DbContext`: `SaveChanges` записывает все накопленное в одной транзакции.'),
    ('Когда SaveChanges мало и нужна явная транзакция?', 'Когда операций несколько: два `SaveChanges`, `ExecuteUpdate` вместе с `SaveChanges` или чистый SQL. Один `SaveChanges` и так выполняется в транзакции.'),
], links=[('Microsoft Learn: ExecuteUpdate и ExecuteDelete', f'{MSL}/ef/core/saving/execute-insert-update-delete'),
          ('Microsoft Learn: транзакции в EF Core', f'{MSL}/ef/core/saving/transactions')])


TAKE_IFACE = '''    /// <summary>Уменьшает остаток. false, если товара не хватает.</summary>
    Task<bool> TryTakeAsync(int warehouseId, int productId, int quantity);
'''
TAKE_IMPL = '''
    public async Task<bool> TryTakeAsync(int warehouseId, int productId, int quantity)
    {
        // Проверка и списание одной командой: между ними никто не вклинится
        var updated = await db.Stock
            .Where(s => s.WarehouseId == warehouseId && s.ProductId == productId && s.Quantity >= quantity)
            .ExecuteUpdateAsync(set => set.SetProperty(s => s.Quantity, s => s.Quantity - quantity));
        return updated == 1;
    }
'''
ISTOCK_9 = ISTOCK_8.replace('    void AddMovement', TAKE_IFACE + '    void AddMovement')
STOCK_9 = STOCK_8.replace('\n    public void AddMovement', TAKE_IMPL + '\n    public void AddMovement')

IPRODUCTS_9 = IPRODUCTS_7.replace('    Task<bool> SkuExistsAsync', '    Task<Dictionary<int, Product>> GetByIdsAsync(IEnumerable<int> ids);\n    Task<bool> SkuExistsAsync')
PRODUCTS_9 = PRODUCTS_7.replace('    public Task<bool> SkuExistsAsync', '''    public Task<Dictionary<int, Product>> GetByIdsAsync(IEnumerable<int> ids) =>
        db.Products.AsNoTracking().Where(p => ids.Contains(p.Id)).ToDictionaryAsync(p => p.Id);

    public Task<bool> SkuExistsAsync''')

IORDERS_9 = '''
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public interface IOrderRepository
{
    Task<OrderDto?> GetAsync(int id);
    Task<bool> CustomerExistsAsync(int id);
    void Add(Order order);
}
'''
ORDERS_9 = '''
using Microsoft.EntityFrameworkCore;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;

namespace Warehouse.Api.Repositories;

public class OrderRepository(WarehouseDbContext db) : IOrderRepository
{
    public Task<OrderDto?> GetAsync(int id) =>
        db.Orders
            .Where(o => o.Id == id)
            .Select(o => new OrderDto(
                o.Id, o.CustomerId, o.WarehouseId, o.OrderDate, o.Status,
                o.Items
                    .OrderBy(i => i.ProductId)
                    .Select(i => new OrderItemDto(i.ProductId, i.Product.Name, i.Quantity, i.UnitPrice))
                    .ToList(),
                o.Items.Sum(i => i.Quantity * i.UnitPrice)))
            .FirstOrDefaultAsync();

    public Task<bool> CustomerExistsAsync(int id) => db.Customers.AnyAsync(c => c.Id == id);

    public void Add(Order order) => db.Orders.Add(order);
}
'''
ORDER_SVC_9 = '''
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;
using Warehouse.Api.Errors;
using Warehouse.Api.Repositories;

namespace Warehouse.Api.Services;

public class OrderService(
    IOrderRepository orders, IStockRepository stock, IProductRepository products, IUnitOfWork unitOfWork)
{
    public async Task<OrderDto> GetAsync(int id) =>
        await orders.GetAsync(id) ?? throw new NotFoundException($"Заказа {id} нет");

    public async Task<OrderDto> CreateAsync(OrderCreateDto dto)
    {
        var ids = dto.Items.Select(i => i.ProductId).ToList();
        if (ids.Distinct().Count() != ids.Count)
            throw new BadRequestException("Товар повторяется: объедини строки");
        if (!await orders.CustomerExistsAsync(dto.CustomerId))
            throw new BadRequestException($"Клиента {dto.CustomerId} нет");
        if (!await stock.WarehouseExistsAsync(dto.WarehouseId))
            throw new BadRequestException($"Склада {dto.WarehouseId} нет");

        var found = await products.GetByIdsAsync(ids);
        foreach (var id in ids)
        {
            if (!found.TryGetValue(id, out var product)) throw new BadRequestException($"Товара {id} нет");
            if (!product.IsActive) throw new ConflictException($"Товар \\"{product.Name}\\" снят с продажи");
        }

        var order = new Order
        {
            CustomerId = dto.CustomerId,
            WarehouseId = dto.WarehouseId,
            OrderDate = DateOnly.FromDateTime(DateTime.Today),
            Status = "new",
            Items = dto.Items
                .Select(i => new OrderItem { ProductId = i.ProductId, Quantity = i.Quantity, UnitPrice = found[i.ProductId].Price })
                .ToList(),
        };

        await unitOfWork.InTransactionAsync(async () =>
        {
            // Всегда в одном порядке: два заказа с одними товарами не заблокируют друг друга
            foreach (var item in order.Items.OrderBy(i => i.ProductId))
            {
                if (!await stock.TryTakeAsync(order.WarehouseId, item.ProductId, item.Quantity))
                    throw new ConflictException($"Не хватает товара \\"{found[item.ProductId].Name}\\"");
                stock.AddMovement(order.WarehouseId, item.ProductId, -item.Quantity, "order");
            }
            orders.Add(order);
            await unitOfWork.SaveAsync();
        });
        return await GetAsync(order.Id);
    }
}
'''
ORDER_CTRL_9 = '''
using Microsoft.AspNetCore.Mvc;
using Warehouse.Api.Dtos;
using Warehouse.Api.Services;

namespace Warehouse.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class OrdersController(OrderService orders) : ControllerBase
{
    [HttpGet("{id:int}")]
    public Task<OrderDto> GetById(int id) => orders.GetAsync(id);

    [HttpPost]
    public async Task<ActionResult<OrderDto>> Create(OrderCreateDto dto)
    {
        var order = await orders.CreateAsync(dto);
        return CreatedAtAction(nameof(GetById), new { id = order.Id }, order);
    }
}
'''

step('Заказы', 'Списание остатков в транзакции и одновременные запросы', r'''
Самый важный шаг проекта. Заказ меняет четыре таблицы: `Orders`, `OrderItems`, `Stock` и `StockMovements`.
Если второго товара не хватило, первый не должен остаться списанным.

## Проверить и списать одной командой

Два покупателя одновременно берут последний товар. Если сначала прочитать остаток, а потом списать, оба увидят 1 и оба купят.
Поэтому условие ставят **прямо в UPDATE**, а потом смотрят, изменилась ли строка:

```csharp
var rows = await db.Seats
    .Where(s => s.Id == id && s.Free >= count)                              // проверка
    .ExecuteUpdateAsync(set => set.SetProperty(s => s.Free, s => s.Free - count));   // и списание
if (rows == 0) { /* не хватило */ }
```

SQL Server блокирует строку на время изменения, второй запрос подождет и увидит уже новое значение.

## Цена фиксируется

`UnitPrice` в строке заказа это **копия** цены на момент покупки. Завтра товар подорожает, а сумма старого заказа измениться не должна.

## Задание

`POST /api/orders`:

```json
{ "customerId": 1, "warehouseId": 1, "items": [ { "productId": 5, "quantity": 2 } ] }
```

Ответ 201, `Location` и заказ. Такой же объект возвращает `GET /api/orders/{id}`:

```json
{
  "id": 41, "customerId": 1, "warehouseId": 1, "orderDate": "2026-12-23", "status": "new",
  "items": [ { "productId": 5, "productName": "Молоко", "quantity": 2, "unitPrice": 42.50 } ],
  "total": 85.00
}
```

* Остаток списывается сразу, движение с `Delta = -quantity` и `Reason = "order"`.
* 400: пустой `items`, товар повторяется, количество меньше 1, нет такого клиента, склада или товара.
* 409: товара не хватает или он снят с продажи.
* При любой ошибке база остается такой, какой была.
''', [
    'при нехватке одного товара остатки остальных не меняются и заказ не создается',
    'сумма старого заказа не меняется вместе с ценой товара',
    'десять одновременных заказов на пять штук: ровно пять успешных',
], [
    'Пустой список ловит атрибут `[MinLength(1)]` на `Items`, количество `[Range(1, 1_000_000)]` в классе строки.',
    'Проверки, которые не меняют данные, сделай до транзакции. Внутри оставь только списание, движения и сохранение заказа.',
    'Не хватило товара: брось исключение внутри транзакции. До `CommitAsync` дело не дойдет, и все откатится.',
    'Чтобы сохранить заказ вместе со строками, добавь один `Order` с заполненным списком `Items`: EF Core вставит все и проставит `OrderId`.',
], {
    'Warehouse.Api/Program.cs': program(*REG9),
    'Warehouse.Api/Dtos/OrderDto.cs': '''
using System.ComponentModel.DataAnnotations;

namespace Warehouse.Api.Dtos;

public record OrderItemDto(int ProductId, string ProductName, int Quantity, decimal UnitPrice);

public record OrderDto(
    int Id, int CustomerId, int WarehouseId, DateOnly OrderDate, string Status,
    List<OrderItemDto> Items, decimal Total);

public class OrderCreateDto
{
    public int CustomerId { get; set; }
    public int WarehouseId { get; set; }

    [Required, MinLength(1)]
    public List<OrderItemCreateDto> Items { get; set; } = new();
}

public class OrderItemCreateDto
{
    public int ProductId { get; set; }

    [Range(1, 1_000_000)]
    public int Quantity { get; set; }
}
''',
    'Warehouse.Api/Repositories/IProductRepository.cs': IPRODUCTS_9,
    'Warehouse.Api/Repositories/ProductRepository.cs': PRODUCTS_9,
    'Warehouse.Api/Repositories/IStockRepository.cs': ISTOCK_9,
    'Warehouse.Api/Repositories/StockRepository.cs': STOCK_9,
    'Warehouse.Api/Repositories/IOrderRepository.cs': IORDERS_9,
    'Warehouse.Api/Repositories/OrderRepository.cs': ORDERS_9,
    'Warehouse.Api/Services/OrderService.cs': ORDER_SVC_9,
    'Warehouse.Api/Controllers/OrdersController.cs': ORDER_CTRL_9,
}, '''
* Товары читаются одним запросом (`GetByIdsAsync`), а не по одному в цикле: иначе получится N+1.
* Списание идет по возрастанию `ProductId`. Если один заказ берет товары 1 и 2, а другой 2 и 1, они могут заблокировать друг друга (deadlock). Одинаковый порядок это исключает.
* `CHECK (Quantity >= 0)` в таблице остается последней защитой: даже с ошибкой в коде остаток не станет отрицательным.
''', [
    ('Как не продать товар дважды?', 'Условный `UPDATE ... WHERE Quantity >= @n` и проверка числа измененных строк. Другие способы: столбец `rowversion` (оптимистичная блокировка) или `SELECT ... WITH (UPDLOCK)`.'),
    ('Что такое deadlock?', 'Две транзакции держат по строке и ждут строку друг друга. SQL Server отменяет одну из них. Помогают одинаковый порядок доступа, короткие транзакции и повтор отмененной.'),
    ('Почему цена хранится в строке заказа?', 'Это факт на момент покупки, а не текущее свойство товара. Здесь копия данных это не нарушение нормализации, а другое значение.'),
], links=[('Microsoft Learn: конфликты параллелизма в EF Core', f'{MSL}/ef/core/saving/concurrency')])


IORDERS_10 = IORDERS_9.replace('    void Add(Order order);', '''    void Add(Order order);
    /// <summary>Меняет статус, только если текущий входит в from. false, если не подошел.</summary>
    Task<bool> TryChangeStatusAsync(int id, string[] from, string to);''')
ORDERS_10 = ORDERS_9.replace('''    public void Add(Order order) => db.Orders.Add(order);
''', '''    public void Add(Order order) => db.Orders.Add(order);

    public async Task<bool> TryChangeStatusAsync(int id, string[] from, string to) =>
        await db.Orders
            .Where(o => o.Id == id && from.Contains(o.Status))
            .ExecuteUpdateAsync(set => set.SetProperty(o => o.Status, to)) == 1;
''')
ORDER_SVC_10 = ORDER_SVC_9.rstrip()[:-1].rstrip() + '''

    public Task PayAsync(int id) => ChangeStatusAsync(id, ["new"], "paid");

    public Task ShipAsync(int id) => ChangeStatusAsync(id, ["paid"], "shipped");

    public async Task CancelAsync(int id)
    {
        var order = await GetAsync(id);
        await unitOfWork.InTransactionAsync(async () =>
        {
            // Сначала статус: из двух одновременных отмен товар вернет только одна
            await ChangeStatusAsync(id, ["new", "paid"], "cancelled");
            foreach (var item in order.Items)
            {
                await stock.AddQuantityAsync(order.WarehouseId, item.ProductId, item.Quantity);
                stock.AddMovement(order.WarehouseId, item.ProductId, item.Quantity, "cancel");
            }
            await unitOfWork.SaveAsync();
        });
    }

    async Task ChangeStatusAsync(int id, string[] from, string to)
    {
        if (await orders.TryChangeStatusAsync(id, from, to)) return;
        var order = await GetAsync(id);   // заказа нет: будет 404
        throw new ConflictException($"Заказ в статусе {order.Status}, перевести его в {to} нельзя");
    }
}
'''
ORDER_CTRL_10 = ORDER_CTRL_9.rstrip()[:-1].rstrip() + '''

    [HttpPost("{id:int}/pay")]
    public async Task<IActionResult> Pay(int id)
    {
        await orders.PayAsync(id);
        return NoContent();
    }

    [HttpPost("{id:int}/ship")]
    public async Task<IActionResult> Ship(int id)
    {
        await orders.ShipAsync(id);
        return NoContent();
    }

    [HttpPost("{id:int}/cancel")]
    public async Task<IActionResult> Cancel(int id)
    {
        await orders.CancelAsync(id);
        return NoContent();
    }
}
'''

step('Статусы заказа', 'Оплата, отгрузка, отмена с возвратом остатка', r'''
У заказа есть жизнь: его создали, оплатили, отгрузили. Не каждый переход разрешен. Такая схема называется **конечный автомат**:

```text
new ──> paid ──> shipped
 │        │
 └────────┴────> cancelled
```

Отгруженный заказ отменить нельзя: товар уже уехал. Отмененный нельзя оплатить.

## Почему не PUT со статусом

Можно было бы принимать `PUT { "status": "paid" }`. Но оплата и отмена это **действия** с разными последствиями: отмена возвращает товар на склад.
Поэтому у каждого действия свой адрес.

Проверку статуса сделай так же, как списание на прошлом шаге: условием внутри `UPDATE`. Тогда из двух одновременных отмен
сработает только одна, и товар не вернется дважды.

## Задание

| Адрес | Из какого статуса | В какой |
|---|---|---|
| `POST /api/orders/{id}/pay` | `new` | `paid` |
| `POST /api/orders/{id}/ship` | `paid` | `shipped` |
| `POST /api/orders/{id}/cancel` | `new`, `paid` | `cancelled` |

* Успех: 204 (или 200 с заказом).
* Недопустимый переход: 409. Нет заказа: 404.
* Отмена возвращает остаток на склад заказа и пишет движения с `Delta = +quantity` и `Reason = "cancel"`.
''', [
    'повторная оплата и повторная отмена дают 409',
    'отмена возвращает ровно столько, сколько списал заказ',
    'статус и остаток меняются в одной транзакции',
], [
    'Сделай в репозитории один метод на все переходы: `TryChangeStatusAsync(id, from, to)`, где `from` это массив разрешенных статусов.',
    'Метод вернул `false`? Причин две: заказа нет (404) или статус не подходит (409). Прочитай заказ и реши, что ответить.',
    'Для возврата товара подойдет `AddQuantityAsync` из шага 8.',
], {
    'Warehouse.Api/Repositories/IOrderRepository.cs': IORDERS_10,
    'Warehouse.Api/Repositories/OrderRepository.cs': ORDERS_10,
    'Warehouse.Api/Services/OrderService.cs': ORDER_SVC_10,
    'Warehouse.Api/Controllers/OrdersController.cs': ORDER_CTRL_10,
}, '''
* В отмене сначала меняется статус, потом возвращается товар. Второй запрос на отмену дождется первого, увидит `cancelled` и получит 409.
* Статусы это строки, потому что так они хранятся в базе. В своем коде их удобно собрать в константы или `enum` с преобразованием в EF Core (`HasConversion<string>()`).
''', [
    ('Что такое конечный автомат и где он нужен?', 'Набор состояний и разрешенных переходов. Заказы, заявки, документы на согласовании в ERP: везде, где важно, что из чего может получиться.'),
    ('Почему для действия выбран POST?', 'Действие меняет состояние и не идемпотентно: повтор дает другой ответ. GET менять данные не должен никогда: его могут повторить браузер, прокси или поисковик.'),
])


ENTITIES_11 = ENTITIES.replace('    public DateOnly CreatedAt { get; set; }\n}', '    public DateOnly CreatedAt { get; set; }\n    public int MinStock { get; set; }\n}')
ISTOCK_11 = ISTOCK_9.replace('    Task<bool> WarehouseExistsAsync', '    Task<List<LowStockDto>> GetLowAsync(int? warehouseId);\n    Task<bool> WarehouseExistsAsync')
STOCK_11 = STOCK_9.replace('    public Task<bool> WarehouseExistsAsync', '''    public Task<List<LowStockDto>> GetLowAsync(int? warehouseId)
    {
        var query = db.Stock.Where(s => s.Quantity < s.Product.MinStock);
        if (warehouseId != null) query = query.Where(s => s.WarehouseId == warehouseId);
        return query
            .OrderBy(s => s.WarehouseId).ThenBy(s => s.ProductId)
            .Select(s => new LowStockDto(s.WarehouseId, s.ProductId, s.Product.Name, s.Quantity, s.Product.MinStock))
            .ToListAsync();
    }

    public Task<bool> WarehouseExistsAsync''')
STOCK_DTO_11 = STOCK_DTO_8.replace('int Quantity);\n', 'int Quantity);\n\npublic record LowStockDto(int WarehouseId, int ProductId, string ProductName, int Quantity, int MinStock);\n', 1)
STOCK_SVC_11 = STOCK_SVC_8.replace('    public async Task<StockDto> ReceiveAsync', '    public Task<List<LowStockDto>> GetLowAsync(int? warehouseId) => stock.GetLowAsync(warehouseId);\n\n    public async Task<StockDto> ReceiveAsync')
STOCK_CTRL_11 = STOCK_CTRL_8.replace('    [HttpPost("receive")]', '    [HttpGet("low")]\n    public Task<List<LowStockDto>> GetLow(int? warehouseId) => stock.GetLowAsync(warehouseId);\n\n    [HttpPost("receive")]')

step('Миграции', 'Менять схему базы вместе с кодом', r'''
До сих пор таблицы были готовы. Теперь нужен новый столбец. Можно выполнить `ALTER TABLE` руками, но тогда о нем не узнают
коллеги и рабочий сервер. **Миграция** это класс C# с изменением схемы: он лежит в git рядом с кодом, а EF Core помнит,
какие миграции уже применены, в таблице `__EFMigrationsHistory`.

```text
dotnet ef migrations add ИмяМиграции   # сравнить модель с прошлой миграцией и записать разницу
dotnet ef database update              # применить к базе то, что еще не применено
```

## База уже есть, а миграций нет

Обычная ситуация: проект приходит на готовую базу. Первая миграция захочет **создать** все девять таблиц и упадет, потому что они есть.
Решение это **базовая миграция**: она запоминает текущую модель, но ничего не делает.

1. Создай миграцию `Baseline`.
2. Открой файл `Migrations/..._Baseline.cs` и **очисти тела** методов `Up` и `Down`.
3. Примени ее. База не изменится, но в истории появится запись.

После этого следующие миграции содержат только новые изменения.

## Задание

1. Поставь инструмент и пакет:

```powershell
dotnet tool install --global dotnet-ef --version 10.0.*
dotnet add Warehouse.Api package Microsoft.EntityFrameworkCore.Design --version 10.0.*
```

2. Сделай и примени базовую миграцию (останови API перед командами `dotnet ef`, иначе проект не соберется).
3. Добавь в `Product` свойство `int MinStock`: минимальный остаток, ниже которого пора заказывать. Сделай миграцию `AddMinStock`, прочитай, что в ней получилось, и примени.
4. `GET /api/stock/low?warehouseId=`: остатки, которые **меньше** минимума. Параметр необязателен.

```json
[ { "warehouseId": 1, "productId": 5, "productName": "Молоко", "quantity": 3, "minStock": 5 } ]
```

> Если сбросишь базу на странице проекта, пропадут и столбец, и история миграций. Верни их командой `dotnet ef database update`.
''', [
    'в `__EFMigrationsHistory` две записи',
    'в миграции `AddMinStock` только один `AddColumn`',
    'остаток, равный минимуму, в список не попадает',
], [
    'Команды запускай с указанием проекта: `dotnet ef migrations add Baseline --project Warehouse.Api`.',
    'Ошибка `There is already an object named ...` значит, что в `Up` базовой миграции остался код создания таблиц.',
    'Сравнение идет через связь: `s.Quantity < s.Product.MinStock`.',
], {
    'Warehouse.Api/Data/Entities.cs': ENTITIES_11,
    'Warehouse.Api/Dtos/StockDto.cs': STOCK_DTO_11,
    'Warehouse.Api/Repositories/IStockRepository.cs': ISTOCK_11,
    'Warehouse.Api/Repositories/StockRepository.cs': STOCK_11,
    'Warehouse.Api/Services/StockService.cs': STOCK_SVC_11,
    'Warehouse.Api/Controllers/StockController.cs': STOCK_CTRL_11,
}, '''
* Базовую миграцию делай **до** того, как добавишь `MinStock`. Иначе новое свойство попадет в нее, и вторая миграция получится пустой.
* Столбец `NOT NULL` в таблице с данными требует значения по умолчанию. EF Core сам написал `defaultValue: 0`, поэтому старые товары никогда не попадут в список, пока минимум не задан.
* Файлы миграций коммить в git. Примененную миграцию не меняй: сделай новую.
''', [
    ('Как EF Core понимает, что изменилось?', 'Сравнивает модель со снимком `ModelSnapshot`, который лежит рядом с миграциями. В саму базу он при этом не смотрит.'),
    ('Как применяют миграции на рабочем сервере?', 'Обычно через `dotnet ef migrations script --idempotent`: получается SQL-скрипт, который можно прочитать и проверить. Вызов `Migrate()` при старте удобен, но опасен, когда запускается сразу несколько копий сервиса.'),
    ('Как удалить столбец без простоя?', 'В два выпуска: сначала код перестает его использовать, потом отдельная миграция его удаляет.'),
], commands='''dotnet tool install --global dotnet-ef --version 10.0.*
dotnet add Warehouse.Api package Microsoft.EntityFrameworkCore.Design --version 10.0.*
dotnet ef migrations add Baseline --project Warehouse.Api
# очисти Up и Down в файле ..._Baseline.cs
dotnet ef database update --project Warehouse.Api
# теперь добавь MinStock в Product
dotnet ef migrations add AddMinStock --project Warehouse.Api
dotnet ef database update --project Warehouse.Api''',
    links=[('Microsoft Learn: миграции EF Core', f'{MSL}/ef/core/managing-schemas/migrations/')])


step('Тесты и README', 'Юнит-тесты сервисов без базы и описание проекта', r'''
Кнопка "Проверить шаг" это проверка снаружи, через HTTP. Она медленная и требует базу. **Юнит-тест** проверяет правило внутри
сервиса за миллисекунды. Именно ради этого на шаге 7 появились интерфейсы: вместо базы можно подставить **заглушку**.

Библиотека NSubstitute создает заглушку сама, ты только говоришь, что она должна ответить:

```csharp
var cities = Substitute.For<ICityRepository>();
cities.ExistsAsync(5).Returns(true);              // на вопрос про город 5 ответь true

var service = new CityService(cities);
await Assert.ThrowsAsync<NotFoundException>(() => service.RenameAsync(7, "Львов"));   // про 7 не сказали: вернет false

await cities.DidNotReceive().SaveAsync();         // и ничего не сохранили
```

Тест состоит из трех частей: подготовка, действие, проверка (**Arrange, Act, Assert**).

## Задание

1. Создай проект с тестами:

```powershell
dotnet new xunit -n Warehouse.Tests -f net10.0
dotnet sln add Warehouse.Tests
dotnet add Warehouse.Tests reference Warehouse.Api
dotnet add Warehouse.Tests package NSubstitute
```

2. Напиши тесты для `OrderService`, минимум четыре:
   * товара не хватает: `ConflictException`, заказ не добавлен;
   * товар повторяется: `BadRequestException`, до склада дело не дошло;
   * цена в строке заказа взята из товара;
   * отмена возвращает остаток.
3. `dotnet test` проходит.
4. Напиши `README.md`: что это за проект, какие технологии, как запустить, таблица адресов, что интересного внутри (транзакции, одновременные заказы).
   README это первое, что увидит тот, кто откроет твой репозиторий с резюме.

Этот шаг SharpLearn проверить не может: он видит только ответы API, а не твой код. Сверься со списком и отметь шаг сам.
''', [
    'не меньше четырех тестов, `dotnet test` зеленый',
    'тесты проходят при выключенном SQL Server',
    'по README проект может запустить человек, который видит его впервые',
    'в репозитории нет папок `bin` и `obj`',
], [
    'Заглушка `IUnitOfWork` по умолчанию не выполнит действие внутри транзакции. Скажи ей сделать это: `unitOfWork.InTransactionAsync(Arg.Any<Func<Task>>()).Returns(call => call.Arg<Func<Task>>()())`.',
    'Чтобы проверить, с чем вызвали метод: `orders.Received().Add(Arg.Is<Order>(o => o.Items[0].UnitPrice == 25))`.',
    'Подготовка одинаковая? Вынеси ее в конструктор класса с тестами: xUnit создает новый объект для каждого теста.',
], {
    'Warehouse.Tests/OrderServiceTests.cs': '''
using NSubstitute;
using Warehouse.Api.Data;
using Warehouse.Api.Dtos;
using Warehouse.Api.Errors;
using Warehouse.Api.Repositories;
using Warehouse.Api.Services;

namespace Warehouse.Tests;

public class OrderServiceTests
{
    readonly IOrderRepository orders = Substitute.For<IOrderRepository>();
    readonly IStockRepository stock = Substitute.For<IStockRepository>();
    readonly IProductRepository products = Substitute.For<IProductRepository>();
    readonly IUnitOfWork unitOfWork = Substitute.For<IUnitOfWork>();
    readonly OrderService service;

    // xUnit создает новый объект класса для каждого теста, поэтому заглушки всегда свежие
    public OrderServiceTests()
    {
        orders.CustomerExistsAsync(1).Returns(true);
        orders.GetAsync(Arg.Any<int>()).Returns(new OrderDto(
            10, 1, 1, new DateOnly(2026, 12, 23), "new", [new OrderItemDto(5, "Молоко", 2, 25)], 50));
        stock.WarehouseExistsAsync(1).Returns(true);
        stock.TryTakeAsync(1, 5, Arg.Any<int>()).Returns(true);
        products.GetByIdsAsync(Arg.Any<IEnumerable<int>>()).Returns(new Dictionary<int, Product>
        {
            [5] = new() { Id = 5, Name = "Молоко", Price = 25, IsActive = true },
        });
        unitOfWork.InTransactionAsync(Arg.Any<Func<Task>>()).Returns(call => call.Arg<Func<Task>>()());
        service = new OrderService(orders, stock, products, unitOfWork);
    }

    static OrderCreateDto Order(params int[] productIds) => new()
    {
        CustomerId = 1,
        WarehouseId = 1,
        Items = productIds.Select(id => new OrderItemCreateDto { ProductId = id, Quantity = 2 }).ToList(),
    };

    [Fact]
    public async Task Create_takes_price_from_product()
    {
        await service.CreateAsync(Order(5));

        orders.Received(1).Add(Arg.Is<Order>(o => o.Items.Single().UnitPrice == 25 && o.Status == "new"));
        stock.Received(1).AddMovement(1, 5, -2, "order");
    }

    [Fact]
    public async Task Create_fails_when_stock_is_not_enough()
    {
        stock.TryTakeAsync(1, 5, 2).Returns(false);

        await Assert.ThrowsAsync<ConflictException>(() => service.CreateAsync(Order(5)));

        orders.DidNotReceive().Add(Arg.Any<Order>());
    }

    [Fact]
    public async Task Create_rejects_repeated_product()
    {
        await Assert.ThrowsAsync<BadRequestException>(() => service.CreateAsync(Order(5, 5)));

        await stock.DidNotReceive().TryTakeAsync(Arg.Any<int>(), Arg.Any<int>(), Arg.Any<int>());
    }

    [Fact]
    public async Task Cancel_returns_stock()
    {
        orders.TryChangeStatusAsync(10, Arg.Any<string[]>(), "cancelled").Returns(true);

        await service.CancelAsync(10);

        await stock.Received(1).AddQuantityAsync(1, 5, 2);
        stock.Received(1).AddMovement(1, 5, 2, "cancel");
    }

    [Fact]
    public async Task Cancel_of_shipped_order_does_not_touch_stock()
    {
        orders.TryChangeStatusAsync(10, Arg.Any<string[]>(), "cancelled").Returns(false);

        await Assert.ThrowsAsync<ConflictException>(() => service.CancelAsync(10));

        await stock.DidNotReceive().AddQuantityAsync(Arg.Any<int>(), Arg.Any<int>(), Arg.Any<int>());
    }
}
''',
    'README.md': '''
# Warehouse API

Учебный Web API для склада: товары, остатки, заказы.

**Технологии:** .NET 10, ASP.NET Core, EF Core, SQL Server, xUnit, NSubstitute.

## Запуск

1. Нужны .NET 10 SDK и SQL Server LocalDB.
2. База `Warehouse` создается в SharpLearn, затем `dotnet ef database update --project Warehouse.Api`.
3. `dotnet run --project Warehouse.Api`, страница с описанием: http://localhost:5100/swagger

Тесты: `dotnet test`

## Адреса

| Адрес | Что делает |
|---|---|
| `GET /api/products` | список с поиском, фильтром и страницами |
| `POST`, `PUT`, `DELETE /api/products` | создать, изменить, снять с продажи |
| `POST /api/stock/receive` | приемка товара |
| `GET /api/stock/low` | что пора заказать |
| `POST /api/orders` | создать заказ и списать остаток |
| `POST /api/orders/{id}/pay`, `ship`, `cancel` | сменить статус |

## Что внутри интересного

* Заказ, списание и журнал движений сохраняются в одной транзакции.
* Остаток не уходит в минус при одновременных заказах: проверка и списание выполняются одной командой `UPDATE`.
* Слои Controller, Service, Repository; правила покрыты юнит-тестами без базы.
''',
}, '''
* Тесты проверяют правила, а не EF Core. То, что `TryTakeAsync` правильно работает при одновременных запросах, заглушка доказать не может: это проверяла кнопка на шаге 9.
* Имена тестов читаются как предложения: по упавшему тесту сразу понятно, какое правило сломалось.
''', [
    ('Чем юнит-тест отличается от интеграционного?', 'Юнит-тест проверяет один класс с заглушками вместо зависимостей. Интеграционный проверяет части вместе, например API с настоящей базой. Нужны оба: первых много, вторых меньше.'),
    ('Чем mock отличается от stub?', 'Stub просто отдает заготовленные ответы. По mock еще и проверяют, какие вызовы были (`Received`). NSubstitute умеет и то, и другое.'),
], commands='''dotnet new xunit -n Warehouse.Tests -f net10.0
dotnet sln add Warehouse.Tests
dotnet add Warehouse.Tests reference Warehouse.Api
dotnet add Warehouse.Tests package NSubstitute
dotnet test''',
    links=[('Microsoft Learn: рекомендации по юнит-тестам', f'{MSL}/dotnet/core/testing/unit-testing-best-practices'),
           ('NSubstitute: документация', 'https://nsubstitute.github.io/help/getting-started/')],
    manual=True, after_hints=True)
