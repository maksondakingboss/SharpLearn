from framework import *

ML = 'https://learn.microsoft.com/ru-ru/dotnet/csharp'
MP = 'https://metanit.com/sharp/patterns'
RG = 'https://refactoring.guru/ru/design-patterns'

# =====================================================================
m = Module(16, 'patterns', 'Паттерны проектирования', 'Singleton, Factory Method, Builder, Strategy, Observer, Decorator')

m.lesson('l1', 'Порождающие паттерны: Singleton, Factory, Builder', r'''
**Паттерн проектирования** это проверенное решение типовой задачи, у которого есть имя. Как в кулинарии "соус бешамель":
повар не объясняет рецепт каждый раз, он говорит название, и коллеги понимают. На собеседовании и в код-ревью
говорят так же: "тут просится стратегия", "сделай через фабрику".

Паттерны делят на три группы:

| Группа | Про что | В этом модуле |
|---|---|---|
| порождающие | как создавать объекты | Singleton, Factory Method, Builder |
| поведенческие | как объекты взаимодействуют | Strategy, Observer |
| структурные | как собирать объекты в большие структуры | Decorator |

## Singleton (одиночка)

**Задача:** объект должен существовать в одном экземпляре на всю программу, и к нему нужен общий доступ.
Например, настройки приложения.

```csharp
var a = AppSettings.Instance;
var b = AppSettings.Instance;
Console.WriteLine(ReferenceEquals(a, b));   // True

public sealed class AppSettings
{
    private static readonly Lazy<AppSettings> _instance = new(() => new AppSettings());
    public static AppSettings Instance => _instance.Value;

    private AppSettings() { }      // снаружи new AppSettings() не написать

    public string WarehouseName { get; set; } = "Главный склад";
}
```

* конструктор **private**, поэтому другой экземпляр не создать;
* `Lazy<T>` создает объект при первом обращении и делает это потокобезопасно;
* `sealed` запрещает наследника, который мог бы открыть конструктор.

> **Важно для собеседования.** Singleton часто называют **антипаттерном**: это глобальное состояние, которое трудно
> подменить в тестах. В ASP.NET Core вместо него регистрируют сервис в DI-контейнере как `AddSingleton<T>()`:
> экземпляр все равно один, но зависимость передается через конструктор.

## Factory Method (фабричный метод)

**Задача:** базовый класс знает, **когда** создать объект, но не знает, **какой именно**. Решение отдают наследникам.

```csharp
public interface IDocument { string Render(); }

public abstract class DocumentCreator
{
    public abstract IDocument Create(string number);     // фабричный метод

    public string Print(string number) => Create(number).Render();   // общий код работает с любым документом
}

public class InvoiceCreator : DocumentCreator
{
    public override IDocument Create(string number) => new Invoice(number);
}
```

Часто встречается и упрощенный вариант, **простая фабрика**: статический метод выбирает класс по параметру.

```csharp
public static IDelivery Create(string code) => code switch
{
    "courier" => new CourierDelivery(),
    "post" => new PostDelivery(),
    _ => throw new ArgumentException($"Неизвестный способ доставки: {code}")
};
```

Плюс фабрики в том, что код, который **пользуется** доставкой, не знает про конкретные классы, только про `IDelivery`.

## Builder (строитель)

**Задача:** у объекта много параметров, часть необязательна, и его надо собирать по шагам. Конструктор с десятью
параметрами читать невозможно: `new Order("Иван", items, "post", null, null, true, ...)`.

```csharp
var order = new OrderBuilder()
    .ForCustomer("Иван")
    .AddItem("A1", 2, 42.50m)
    .AddItem("B7", 1, 310m)
    .WithDelivery("post")
    .Build();
```

* каждый метод билдера возвращает `this`, поэтому вызовы идут цепочкой (fluent interface);
* `Build()` проверяет, что объект собран правильно, и создает **неизменяемый** результат;
* в .NET так устроены `StringBuilder`, `WebApplication.CreateBuilder()`, `HostBuilder`.

> **Частая ошибка новичка.** Отдавать из `Build()` объект, который хранит ссылку на внутренний список билдера.
> Тогда после `Build()` можно добавить товар в билдер, и он "появится" в уже готовом заказе. Копируй данные.

## Проверь себя

Почему у Singleton конструктор `private`, а не `public`?

<details><summary>Ответ</summary>

Чтобы никто, кроме самого класса, не мог создать второй экземпляр. Единственный путь получить объект это свойство `Instance`.

</details>
''', links=[('Refactoring.Guru: каталог паттернов', f'{RG}/catalog'),
            ('METANIT: паттерны в C#', f'{MP}/'),
            ('Microsoft Learn: Lazy<T>', 'https://learn.microsoft.com/ru-ru/dotnet/framework/performance/lazy-initialization')])

m.lesson('l2', 'Strategy, Observer и Decorator', r'''
## Strategy (стратегия)

**Задача:** есть несколько способов сделать одно и то же (посчитать цену, доставку, сортировку), и способ нужно
выбирать или менять во время работы.

Пример из жизни: навигатор строит маршрут "на машине", "пешком" или "на транспорте". Навигатор один, а алгоритм
маршрута подставляется.

```csharp
var calc = new PriceCalculator(new RegularPricing());
Console.WriteLine(calc.Calculate(items));
calc.SetStrategy(new BlackFridayPricing());   // поменяли поведение, не трогая PriceCalculator
Console.WriteLine(calc.Calculate(items));

public interface IPricingStrategy { decimal Apply(decimal subtotal, int itemCount); }

public class BlackFridayPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => subtotal * 0.7m;
}
```

Strategy это прямое применение принципа Open/Closed из модуля 14: новая скидка это новый класс.
Для совсем простых случаев стратегией может быть и делегат: `Func<decimal, decimal>`.

## Observer (наблюдатель)

**Задача:** когда в одном объекте что-то меняется, нужно оповестить других, причем источник не должен знать,
кто и зачем его слушает.

Ты уже знаешь встроенную в язык версию паттерна: **события** (модуль 15). Классическая реализация через интерфейс
выглядит так:

```csharp
public interface IPriceObserver
{
    void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice);
}

public class PriceTracker
{
    private readonly List<IPriceObserver> _observers = new();

    public IDisposable Subscribe(IPriceObserver o)
    {
        _observers.Add(o);
        return new Unsubscriber(() => _observers.Remove(o));   // отписка через Dispose
    }
    // SetPrice(...) меняет цену и вызывает OnPriceChanged у всех наблюдателей
}
```

Возвращать `IDisposable` из `Subscribe` это стандартный прием .NET (так устроен `IObservable<T>`): отписаться можно
через `using` или вызов `Dispose()`.

## Decorator (декоратор)

**Задача:** добавить объекту поведение (логирование, кэш, проверку прав, упаковку), **не меняя** его класс и не
плодя наследников на каждую комбинацию.

Пример из жизни: посылка. Коробку можно обернуть в подарочную упаковку, сверху застраховать, сверху пометить "хрупкое".
Каждая "обертка" добавляет свое, и их можно комбинировать в любом порядке.

```csharp
IStockService service = new DbStockService();
service = new CachingStockService(service);      // обернули кэшем
service = new LoggingStockService(service, log); // обернули логированием

public class CachingStockService : IStockService
{
    private readonly IStockService _inner;
    private readonly Dictionary<string, int> _cache = new();

    public CachingStockService(IStockService inner) => _inner = inner;

    public int GetQuantity(string sku)
    {
        if (!_cache.TryGetValue(sku, out var q))
            _cache[sku] = q = _inner.GetQuantity(sku);   // в "настоящий" сервис идем только при промахе
        return q;
    }
}
```

Главное в декораторе: он **реализует тот же интерфейс**, что и оборачиваемый объект, и **получает его в конструкторе**.
Поэтому снаружи нельзя отличить обернутый сервис от исходного.

В ASP.NET Core на этой идее построен конвейер middleware: каждый слой оборачивает следующий.

## Как узнать паттерн в коде

| Видишь | Скорее всего |
|---|---|
| приватный конструктор и статическое `Instance` | Singleton |
| метод `Create...`, который возвращает интерфейс | Factory |
| цепочка `.WithX().WithY().Build()` | Builder |
| интерфейс с одним методом "алгоритма" и `SetStrategy` | Strategy |
| `Subscribe` / события / `On...Changed` | Observer |
| класс реализует интерфейс и принимает его же в конструкторе | Decorator |

> **Частая ошибка новичка.** Вставлять паттерны "потому что так умнее". Паттерн нужен, когда есть проблема, которую
> он решает: несколько вариантов поведения, сложное создание, необходимость оповещать. Иначе это лишний код.

## Проверь себя

Чем Decorator отличается от наследования, если оба добавляют поведение?

<details><summary>Ответ</summary>

Наследование фиксирует комбинацию на этапе написания кода: для "кэш + логирование" нужен отдельный класс-наследник.
Декораторы собираются во время работы программы в любом порядке и количестве, а исходный класс не меняется.

</details>
''', links=[('Refactoring.Guru: Стратегия', f'{RG}/strategy'),
            ('Refactoring.Guru: Наблюдатель', f'{RG}/observer'),
            ('Refactoring.Guru: Декоратор', f'{RG}/decorator')])

# ---------------------------------------------------------------- задачи m16

m.xproblem('singleton', 'Singleton: настройки склада', 1,
    'Переделай класс `AppSettings` в одиночку:\n\n'
    '* `public static AppSettings Instance` всегда возвращает один и тот же объект, созданный при первом обращении (используй `Lazy<T>`);\n'
    '* публичных конструкторов нет, класс `sealed`;\n'
    '* свойства `string WarehouseName` (по умолчанию `Главный склад`) и `int LowStockThreshold` (по умолчанию 5) можно менять;\n'
    '* статическое свойство `int CreatedCount` считает, сколько раз вызывался конструктор (должно быть 1).\n\n' + XUNIT_NOTE,
    r'''public class SingletonTests
{
    [Fact]
    public void Один_и_тот_же_объект()
    {
        Assert.Same(AppSettings.Instance, AppSettings.Instance);
    }

    [Fact]
    public void Нет_публичных_конструкторов()
    {
        Assert.Empty(typeof(AppSettings).GetConstructors());
        Assert.True(typeof(AppSettings).IsSealed);
    }

    [Fact]
    public void Создается_один_раз()
    {
        for (int i = 0; i < 10; i++) _ = AppSettings.Instance;
        Assert.Equal(1, AppSettings.CreatedCount);
    }

    [Fact]
    public void Изменения_видны_везде()
    {
        var a = AppSettings.Instance;
        Assert.Equal("Главный склад", a.WarehouseName);
        a.LowStockThreshold = 7;
        Assert.Equal(7, AppSettings.Instance.LowStockThreshold);
        a.LowStockThreshold = 5;
    }

    [Fact]
    public void Ленивое_создание()
    {
        var field = typeof(AppSettings).GetFields(System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)
            .FirstOrDefault(f => f.FieldType == typeof(Lazy<AppSettings>));
        Assert.NotNull(field);
    }
}''',
    r'''public sealed class AppSettings
{
    private static readonly Lazy<AppSettings> _instance = new(() => new AppSettings());

    public static AppSettings Instance => _instance.Value;
    public static int CreatedCount { get; private set; }

    private AppSettings() => CreatedCount++;

    public string WarehouseName { get; set; } = "Главный склад";
    public int LowStockThreshold { get; set; } = 5;
}''',
    r'''// TODO: сделай одиночку: закрытый конструктор, Lazy<T>, свойство Instance
public class AppSettings
{
    public static AppSettings Instance => new AppSettings();
    public static int CreatedCount { get; private set; }

    public AppSettings() => CreatedCount++;

    public string WarehouseName { get; set; } = "Главный склад";
    public int LowStockThreshold { get; set; } = 5;
}''',
    hints=['`private static readonly Lazy<AppSettings> _instance = new(() => new AppSettings());`',
           '`Instance => _instance.Value`: `Value` создаст объект при первом обращении и дальше будет отдавать его же.'])

m.xproblem('factory-method', 'Factory Method: документы склада', 1,
    'Склад печатает разные документы по номеру. Сделай:\n\n'
    '* интерфейс `IDocument` со свойством `string Title` и методом `string Render()`;\n'
    '* `Invoice(string number)`: `Title` = `Счет №<number>`, `Render()` = `СЧЕТ №<number>`;\n'
    '* `Waybill(string number)`: `Title` = `Накладная №<number>`, `Render()` = `НАКЛАДНАЯ №<number>`;\n'
    '* абстрактный `DocumentCreator` с абстрактным фабричным методом `IDocument Create(string number)` и обычным методом '
    '`string Print(string number)`, который создает документ и возвращает `Render()`;\n'
    '* наследники `InvoiceCreator` и `WaybillCreator`.\n\n' + XUNIT_NOTE,
    r'''public class FactoryMethodTests
{
    [Fact]
    public void Создатели_делают_нужный_документ()
    {
        Assert.IsType<Invoice>(new InvoiceCreator().Create("17"));
        Assert.IsType<Waybill>(new WaybillCreator().Create("3"));
    }

    [Fact]
    public void Документы()
    {
        IDocument inv = new Invoice("17");
        Assert.Equal("Счет №17", inv.Title);
        Assert.Equal("СЧЕТ №17", inv.Render());
        IDocument w = new Waybill("A-5");
        Assert.Equal("Накладная №A-5", w.Title);
        Assert.Equal("НАКЛАДНАЯ №A-5", w.Render());
    }

    [Fact]
    public void Общий_Print_работает_с_любым_создателем()
    {
        var creators = new DocumentCreator[] { new InvoiceCreator(), new WaybillCreator() };
        Assert.Equal(new[] { "СЧЕТ №9", "НАКЛАДНАЯ №9" }, creators.Select(c => c.Print("9")).ToArray());
    }

    [Fact]
    public void Фабричный_метод_абстрактный()
    {
        Assert.True(typeof(DocumentCreator).IsAbstract);
        Assert.True(typeof(DocumentCreator).GetMethod("Create")!.IsAbstract);
        Assert.Equal(typeof(IDocument), typeof(DocumentCreator).GetMethod("Create")!.ReturnType);
    }
}''',
    r'''public interface IDocument
{
    string Title { get; }
    string Render();
}

public class Invoice : IDocument
{
    private readonly string _number;
    public Invoice(string number) => _number = number;
    public string Title => $"Счет №{_number}";
    public string Render() => $"СЧЕТ №{_number}";
}

public class Waybill : IDocument
{
    private readonly string _number;
    public Waybill(string number) => _number = number;
    public string Title => $"Накладная №{_number}";
    public string Render() => $"НАКЛАДНАЯ №{_number}";
}

public abstract class DocumentCreator
{
    public abstract IDocument Create(string number);
    public string Print(string number) => Create(number).Render();
}

public class InvoiceCreator : DocumentCreator
{
    public override IDocument Create(string number) => new Invoice(number);
}

public class WaybillCreator : DocumentCreator
{
    public override IDocument Create(string number) => new Waybill(number);
}''',
    r'''public interface IDocument
{
    string Title { get; }
    string Render();
}

public class Invoice : IDocument
{
    public Invoice(string number) { }
    public string Title => throw new NotImplementedException();
    public string Render() => throw new NotImplementedException();
}

public class Waybill : IDocument
{
    public Waybill(string number) { }
    public string Title => throw new NotImplementedException();
    public string Render() => throw new NotImplementedException();
}

public abstract class DocumentCreator
{
    // TODO: абстрактный фабричный метод Create и общий Print
    public IDocument Create(string number) => throw new NotImplementedException();
    public string Print(string number) => throw new NotImplementedException();
}

public class InvoiceCreator : DocumentCreator { }
public class WaybillCreator : DocumentCreator { }''',
    hints=['`Print` вызывает `Create`, не зная, какой будет документ: это решает наследник.',
           'Тип результата `Create` это интерфейс `IDocument`, а не конкретный класс.'])

m.xproblem('delivery-factory', 'Фабрика способов доставки', 2,
    'Сделай интерфейс `IDelivery` (свойство `string Name`, метод `decimal Cost(double weightKg)`) и три реализации:\n\n'
    '| Код | Name | Cost |\n|---|---|---|\n'
    '| `courier` | `Курьер` | 80 + 10 за кг |\n| `post` | `Почта` | 30 + 5 за кг, но не меньше 50 |\n| `pickup` | `Самовывоз` | 0 |\n\n'
    'Статический класс `DeliveryFactory`:\n\n'
    '* `IDelivery Create(string code)` создает **новый** объект по коду (без учета регистра), для неизвестного кода бросает '
    '`ArgumentException`, в сообщении которого есть этот код;\n'
    '* `void Register(string code, Func<IDelivery> creator)` добавляет новый способ доставки без изменения фабрики;\n'
    '* `bool IsKnown(string code)`.\n\n'
    'Классы реализаций назови как хочешь: тесты работают только через `IDelivery`.\n\n' + XUNIT_NOTE,
    r'''public class DeliveryFactoryTests
{
    class Drone : IDelivery
    {
        public string Name => "Дрон";
        public decimal Cost(double weightKg) => 500m;
    }

    [Fact]
    public void Стандартные_способы()
    {
        var c = DeliveryFactory.Create("courier");
        Assert.Equal("Курьер", c.Name);
        Assert.Equal(100m, c.Cost(2));
        Assert.Equal("Почта", DeliveryFactory.Create("post").Name);
        Assert.Equal(50m, DeliveryFactory.Create("post").Cost(1));
        Assert.Equal(80m, DeliveryFactory.Create("post").Cost(10));
        Assert.Equal(0m, DeliveryFactory.Create("pickup").Cost(100));
    }

    [Fact]
    public void Регистр_не_важен()
    {
        Assert.Equal("Курьер", DeliveryFactory.Create("CoUrIeR").Name);
        Assert.True(DeliveryFactory.IsKnown("POST"));
    }

    [Fact]
    public void Каждый_раз_новый_объект()
    {
        Assert.NotSame(DeliveryFactory.Create("courier"), DeliveryFactory.Create("courier"));
    }

    [Fact]
    public void Неизвестный_код()
    {
        var ex = Assert.Throws<ArgumentException>(() => DeliveryFactory.Create("teleport"));
        Assert.Contains("teleport", ex.Message);
        Assert.False(DeliveryFactory.IsKnown("teleport"));
    }

    [Fact]
    public void Новый_способ_без_изменения_фабрики()
    {
        Assert.False(DeliveryFactory.IsKnown("drone"));
        DeliveryFactory.Register("drone", () => new Drone());
        Assert.True(DeliveryFactory.IsKnown("drone"));
        Assert.Equal("Дрон", DeliveryFactory.Create("Drone").Name);
    }
}''',
    r'''public interface IDelivery
{
    string Name { get; }
    decimal Cost(double weightKg);
}

public class CourierDelivery : IDelivery
{
    public string Name => "Курьер";
    public decimal Cost(double weightKg) => 80m + 10m * (decimal)weightKg;
}

public class PostDelivery : IDelivery
{
    public string Name => "Почта";
    public decimal Cost(double weightKg) => Math.Max(50m, 30m + 5m * (decimal)weightKg);
}

public class PickupDelivery : IDelivery
{
    public string Name => "Самовывоз";
    public decimal Cost(double weightKg) => 0m;
}

public static class DeliveryFactory
{
    private static readonly Dictionary<string, Func<IDelivery>> _creators = new(StringComparer.OrdinalIgnoreCase)
    {
        ["courier"] = () => new CourierDelivery(),
        ["post"] = () => new PostDelivery(),
        ["pickup"] = () => new PickupDelivery()
    };

    public static IDelivery Create(string code) =>
        _creators.TryGetValue(code, out var create) ? create() : throw new ArgumentException($"Неизвестный способ доставки: {code}", nameof(code));

    public static void Register(string code, Func<IDelivery> creator) => _creators[code] = creator;

    public static bool IsKnown(string code) => _creators.ContainsKey(code);
}''',
    r'''public interface IDelivery
{
    string Name { get; }
    decimal Cost(double weightKg);
}

public static class DeliveryFactory
{
    public static IDelivery Create(string code) => throw new NotImplementedException();
    public static void Register(string code, Func<IDelivery> creator) => throw new NotImplementedException();
    public static bool IsKnown(string code) => throw new NotImplementedException();
}''',
    hints=['Вместо `switch` удобно хранить словарь `код -> функция создания` (`Func<IDelivery>`). Тогда `Register` просто добавляет запись.',
           'Словарь без учета регистра: `new Dictionary<string, Func<IDelivery>>(StringComparer.OrdinalIgnoreCase)`.',
           'Хранить надо именно функции, а не готовые объекты: каждый `Create` должен возвращать новый экземпляр.'])

m.xproblem('builder', 'Builder: сборка заказа', 2,
    'Сделай неизменяемый заказ и билдер для него.\n\n'
    '`Order`: свойства `Customer`, `Items` (`IReadOnlyList<OrderItem>`), `Delivery` (по умолчанию `pickup`), `Comment` (может быть `null`) '
    'и `decimal Total` (сумма цена × количество). У `Order` нет публичных конструкторов и публичных сеттеров. '
    '`OrderItem` это `record OrderItem(string Sku, int Qty, decimal Price)`.\n\n'
    '`OrderBuilder` с методами, которые возвращают сам билдер:\n\n'
    '* `ForCustomer(string name)`, `WithDelivery(string code)`, `WithComment(string text)`;\n'
    '* `AddItem(string sku, int qty, decimal price)`: если `qty <= 0`, сразу бросает `ArgumentOutOfRangeException`. '
    'Повторный артикул увеличивает количество существующей строки (цена остается первой);\n'
    '* `Order Build()`: без клиента или без товаров бросает `InvalidOperationException`. '
    'Изменения билдера после `Build()` не должны менять уже собранный заказ.\n\n' + XUNIT_NOTE,
    r'''public class BuilderTests
{
    [Fact]
    public void Сборка_цепочкой()
    {
        var order = new OrderBuilder()
            .ForCustomer("Иван")
            .AddItem("A1", 2, 42.50m)
            .AddItem("B7", 1, 310m)
            .WithDelivery("post")
            .WithComment("позвонить заранее")
            .Build();
        Assert.Equal("Иван", order.Customer);
        Assert.Equal(2, order.Items.Count);
        Assert.Equal("post", order.Delivery);
        Assert.Equal("позвонить заранее", order.Comment);
        Assert.Equal(395m, order.Total);
    }

    [Fact]
    public void Значения_по_умолчанию()
    {
        var order = new OrderBuilder().ForCustomer("Оля").AddItem("X", 1, 10m).Build();
        Assert.Equal("pickup", order.Delivery);
        Assert.Null(order.Comment);
    }

    [Fact]
    public void Повторный_артикул()
    {
        var order = new OrderBuilder().ForCustomer("Оля").AddItem("A1", 2, 40m).AddItem("A1", 3, 99m).Build();
        var item = Assert.Single(order.Items);
        Assert.Equal(new OrderItem("A1", 5, 40m), item);
    }

    [Fact]
    public void Проверки()
    {
        Assert.Throws<InvalidOperationException>(() => new OrderBuilder().AddItem("A1", 1, 1m).Build());
        Assert.Throws<InvalidOperationException>(() => new OrderBuilder().ForCustomer("Иван").Build());
        Assert.Throws<ArgumentOutOfRangeException>(() => new OrderBuilder().AddItem("A1", 0, 1m));
    }

    [Fact]
    public void Заказ_не_меняется_после_Build()
    {
        var b = new OrderBuilder().ForCustomer("Иван").AddItem("A1", 1, 10m);
        var first = b.Build();
        b.AddItem("B2", 1, 5m).AddItem("A1", 4, 10m);
        Assert.Single(first.Items);
        Assert.Equal(1, first.Items[0].Qty);
        Assert.Equal(10m, first.Total);
        Assert.Equal(55m, b.Build().Total);
    }

    [Fact]
    public void Order_неизменяемый()
    {
        Assert.Empty(typeof(Order).GetConstructors());
        Assert.All(typeof(Order).GetProperties(), p => Assert.False(p.SetMethod?.IsPublic ?? false));
    }

    [Fact]
    public void Методы_возвращают_билдер()
    {
        var b = new OrderBuilder();
        Assert.Same(b, b.ForCustomer("Иван"));
        Assert.Same(b, b.WithDelivery("courier"));
        Assert.Same(b, b.AddItem("A", 1, 1m));
    }
}''',
    r'''public record OrderItem(string Sku, int Qty, decimal Price);

public class Order
{
    internal Order(string customer, IReadOnlyList<OrderItem> items, string delivery, string? comment)
    {
        Customer = customer;
        Items = items;
        Delivery = delivery;
        Comment = comment;
    }

    public string Customer { get; }
    public IReadOnlyList<OrderItem> Items { get; }
    public string Delivery { get; }
    public string? Comment { get; }
    public decimal Total => Items.Sum(i => i.Price * i.Qty);
}

public class OrderBuilder
{
    private string? _customer;
    private string _delivery = "pickup";
    private string? _comment;
    private readonly List<OrderItem> _items = new();

    public OrderBuilder ForCustomer(string name) { _customer = name; return this; }
    public OrderBuilder WithDelivery(string code) { _delivery = code; return this; }
    public OrderBuilder WithComment(string text) { _comment = text; return this; }

    public OrderBuilder AddItem(string sku, int qty, decimal price)
    {
        if (qty <= 0) throw new ArgumentOutOfRangeException(nameof(qty));
        int i = _items.FindIndex(x => x.Sku == sku);
        if (i >= 0) _items[i] = _items[i] with { Qty = _items[i].Qty + qty };
        else _items.Add(new OrderItem(sku, qty, price));
        return this;
    }

    public Order Build()
    {
        if (string.IsNullOrWhiteSpace(_customer)) throw new InvalidOperationException("Не указан клиент");
        if (_items.Count == 0) throw new InvalidOperationException("В заказе нет товаров");
        return new Order(_customer, _items.ToList(), _delivery, _comment);   // копия списка
    }
}''',
    r'''public record OrderItem(string Sku, int Qty, decimal Price);

// TODO: сделай заказ неизменяемым, а создание перенеси в OrderBuilder
public class Order
{
    public string Customer { get; set; } = "";
    public List<OrderItem> Items { get; set; } = new();
    public string Delivery { get; set; } = "pickup";
    public string? Comment { get; set; }
    public decimal Total => Items.Sum(i => i.Price * i.Qty);
}

public class OrderBuilder
{
    public OrderBuilder ForCustomer(string name) => throw new NotImplementedException();
    public OrderBuilder WithDelivery(string code) => throw new NotImplementedException();
    public OrderBuilder WithComment(string text) => throw new NotImplementedException();
    public OrderBuilder AddItem(string sku, int qty, decimal price) => throw new NotImplementedException();
    public Order Build() => throw new NotImplementedException();
}''',
    hints=['Конструктор `Order` сделай `internal`: билдер в том же проекте его видит, а "публичным" он не считается.',
           'Чтобы готовый заказ не менялся вместе с билдером, передавай в него копию: `_items.ToList()`.',
           'Каждый метод билдера заканчивается `return this;`.'])

m.xproblem('strategy', 'Strategy: способы расчета цены', 1,
    'Сделай интерфейс стратегии `IPricingStrategy` с методом `decimal Apply(decimal subtotal, int itemCount)` и три реализации:\n\n'
    '* `RegularPricing`: цена без изменений;\n'
    '* `WholesalePricing`: от 10 штук в заказе скидка 10%;\n'
    '* `BlackFridayPricing`: скидка 30%.\n\n'
    '`PriceCalculator(IPricingStrategy strategy)` с методами `void SetStrategy(IPricingStrategy strategy)` и '
    '`decimal Calculate(IEnumerable<(decimal Price, int Qty)> items)`: считает подытог и количество штук, применяет текущую '
    'стратегию и округляет до копеек.\n\n' + XUNIT_NOTE,
    r'''public class StrategyTests
{
    static readonly (decimal Price, int Qty)[] Small = { (100m, 2), (50.5m, 1) };            // 250.50, 3 шт.
    static readonly (decimal Price, int Qty)[] Big = { (10m, 8), (33.33m, 3) };             // 179.99, 11 шт.

    class MinusFifty : IPricingStrategy
    {
        public decimal Apply(decimal subtotal, int itemCount) => subtotal - 50m;
    }

    [Fact]
    public void Обычная()
    {
        Assert.Equal(250.50m, new PriceCalculator(new RegularPricing()).Calculate(Small));
    }

    [Fact]
    public void Опт_только_от_10_штук()
    {
        var calc = new PriceCalculator(new WholesalePricing());
        Assert.Equal(250.50m, calc.Calculate(Small));
        Assert.Equal(161.99m, calc.Calculate(Big));
    }

    [Fact]
    public void Черная_пятница()
    {
        Assert.Equal(175.35m, new PriceCalculator(new BlackFridayPricing()).Calculate(Small));
    }

    [Fact]
    public void Смена_стратегии_на_лету()
    {
        var calc = new PriceCalculator(new RegularPricing());
        Assert.Equal(179.99m, calc.Calculate(Big));
        calc.SetStrategy(new BlackFridayPricing());
        Assert.Equal(125.99m, calc.Calculate(Big));
    }

    [Fact]
    public void Любая_новая_стратегия()
    {
        Assert.Equal(200.50m, new PriceCalculator(new MinusFifty()).Calculate(Small));
    }

    [Fact]
    public void Стратегии_это_один_интерфейс()
    {
        Assert.True(typeof(IPricingStrategy).IsInterface);
        foreach (var t in new[] { typeof(RegularPricing), typeof(WholesalePricing), typeof(BlackFridayPricing) })
            Assert.True(typeof(IPricingStrategy).IsAssignableFrom(t));
    }
}''',
    r'''public interface IPricingStrategy
{
    decimal Apply(decimal subtotal, int itemCount);
}

public class RegularPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => subtotal;
}

public class WholesalePricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => itemCount >= 10 ? subtotal * 0.9m : subtotal;
}

public class BlackFridayPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => subtotal * 0.7m;
}

public class PriceCalculator
{
    private IPricingStrategy _strategy;

    public PriceCalculator(IPricingStrategy strategy) => _strategy = strategy;

    public void SetStrategy(IPricingStrategy strategy) => _strategy = strategy;

    public decimal Calculate(IEnumerable<(decimal Price, int Qty)> items)
    {
        var list = items.ToList();
        decimal subtotal = list.Sum(i => i.Price * i.Qty);
        int count = list.Sum(i => i.Qty);
        return Math.Round(_strategy.Apply(subtotal, count), 2);
    }
}''',
    r'''public interface IPricingStrategy
{
    decimal Apply(decimal subtotal, int itemCount);
}

// БЫЛО: режим выбирается строкой, и для новой акции нужно править метод
public class PriceCalculator
{
    private string _mode = "regular";

    public PriceCalculator(IPricingStrategy strategy) { }

    public void SetStrategy(IPricingStrategy strategy) => throw new NotImplementedException();

    public decimal Calculate(IEnumerable<(decimal Price, int Qty)> items)
    {
        decimal subtotal = items.Sum(i => i.Price * i.Qty);
        return _mode switch
        {
            "blackfriday" => Math.Round(subtotal * 0.7m, 2),
            _ => subtotal
        };
    }
}

public class RegularPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => throw new NotImplementedException();
}

public class WholesalePricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => throw new NotImplementedException();
}

public class BlackFridayPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal, int itemCount) => throw new NotImplementedException();
}''',
    hints=['`PriceCalculator` хранит стратегию в поле и вызывает `_strategy.Apply(...)`, ничего не зная о конкретной скидке.',
           '`items` может быть ленивой последовательностью: если считаешь две суммы, сначала сделай `ToList()`.'])

m.xproblem('observer', 'Observer: слежение за ценами', 2,
    'Сделай классический наблюдатель:\n\n'
    '* `IPriceObserver` с методом `void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice)`;\n'
    '* `PriceTracker`: `IDisposable Subscribe(IPriceObserver observer)` и `void SetPrice(string sku, decimal price)`. '
    'Наблюдатели оповещаются в порядке подписки, только если у товара **уже была** цена и она **изменилась**. '
    'Повторная подписка того же наблюдателя ничего не меняет. `Dispose()` у результата `Subscribe` отписывает (повторный вызов безопасен);\n'
    '* `PriceDropAlert(decimal percent) : IPriceObserver` со свойством `List<string> Messages`: при снижении цены не меньше чем на '
    '`percent` процентов добавляет `<sku> подешевел на <p>%: <old> -> <new>` (`p` целое после округления, цены с двумя знаками).\n\n' + XUNIT_NOTE,
    r'''public class ObserverTests
{
    class Recorder : IPriceObserver
    {
        public List<string> Log { get; } = new();
        public string Name { get; }
        public Recorder(string name = "r") => Name = name;
        public void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice) => Log.Add($"{Name}:{sku}:{oldPrice}->{newPrice}");
    }

    [Fact]
    public void Первая_цена_и_без_изменений_не_оповещают()
    {
        var t = new PriceTracker();
        var r = new Recorder();
        t.Subscribe(r);
        t.SetPrice("A1", 100m);
        t.SetPrice("A1", 100m);
        Assert.Empty(r.Log);
        t.SetPrice("A1", 90m);
        Assert.Equal(new[] { "r:A1:100->90" }, r.Log);
    }

    [Fact]
    public void Порядок_подписки()
    {
        var t = new PriceTracker();
        var shared = new List<string>();
        var a = new Recorder("a");
        var b = new Recorder("b");
        t.Subscribe(a);
        t.Subscribe(b);
        t.Subscribe(a);
        t.SetPrice("X", 1m);
        t.SetPrice("X", 2m);
        Assert.Single(a.Log);
        Assert.Single(b.Log);
    }

    [Fact]
    public void Отписка_через_Dispose()
    {
        var t = new PriceTracker();
        var r = new Recorder();
        var sub = t.Subscribe(r);
        t.SetPrice("A1", 10m);
        t.SetPrice("A1", 20m);
        sub.Dispose();
        sub.Dispose();
        t.SetPrice("A1", 30m);
        Assert.Single(r.Log);
    }

    [Fact]
    public void Отписка_одного_не_трогает_других()
    {
        var t = new PriceTracker();
        var a = new Recorder("a");
        var b = new Recorder("b");
        var sa = t.Subscribe(a);
        t.Subscribe(b);
        t.SetPrice("Z", 1m);
        sa.Dispose();
        t.SetPrice("Z", 3m);
        Assert.Empty(a.Log);
        Assert.Single(b.Log);
    }

    [Fact]
    public void Оповещение_о_скидке()
    {
        var t = new PriceTracker();
        var alert = new PriceDropAlert(20m);
        t.Subscribe(alert);
        t.SetPrice("A1", 100m);
        t.SetPrice("A1", 85m);      // -15%: мало
        t.SetPrice("A1", 60m);      // -29.4%
        t.SetPrice("A1", 70m);      // подорожал
        t.SetPrice("B2", 50m);
        t.SetPrice("B2", 40m);      // ровно -20%
        Assert.Equal(new[] { "A1 подешевел на 29%: 85.00 -> 60.00", "B2 подешевел на 20%: 50.00 -> 40.00" }, alert.Messages);
    }
}''',
    r'''public interface IPriceObserver
{
    void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice);
}

public class PriceTracker
{
    private readonly List<IPriceObserver> _observers = new();
    private readonly Dictionary<string, decimal> _prices = new();

    public IDisposable Subscribe(IPriceObserver observer)
    {
        if (!_observers.Contains(observer)) _observers.Add(observer);
        return new Unsubscriber(() => _observers.Remove(observer));
    }

    public void SetPrice(string sku, decimal price)
    {
        bool had = _prices.TryGetValue(sku, out var old);
        _prices[sku] = price;
        if (!had || old == price) return;
        foreach (var o in _observers.ToList()) o.OnPriceChanged(sku, old, price);
    }

    private sealed class Unsubscriber : IDisposable
    {
        private Action? _unsubscribe;
        public Unsubscriber(Action unsubscribe) => _unsubscribe = unsubscribe;
        public void Dispose()
        {
            _unsubscribe?.Invoke();
            _unsubscribe = null;
        }
    }
}

public class PriceDropAlert : IPriceObserver
{
    private readonly decimal _percent;
    public PriceDropAlert(decimal percent) => _percent = percent;
    public List<string> Messages { get; } = new();

    public void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice)
    {
        if (newPrice >= oldPrice) return;
        decimal drop = (oldPrice - newPrice) / oldPrice * 100m;
        if (drop >= _percent) Messages.Add($"{sku} подешевел на {Math.Round(drop):0}%: {oldPrice:F2} -> {newPrice:F2}");
    }
}''',
    r'''public interface IPriceObserver
{
    void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice);
}

public class PriceTracker
{
    public IDisposable Subscribe(IPriceObserver observer) => throw new NotImplementedException();
    public void SetPrice(string sku, decimal price) => throw new NotImplementedException();
}

public class PriceDropAlert : IPriceObserver
{
    public PriceDropAlert(decimal percent) { }
    public List<string> Messages { get; } = new();
    public void OnPriceChanged(string sku, decimal oldPrice, decimal newPrice) => throw new NotImplementedException();
}''',
    hints=['`Subscribe` возвращает маленький объект-"отписчик": он помнит, кого и откуда удалить, и делает это в `Dispose`.',
           'Чтобы повторный `Dispose` был безопасным, после первого вызова обнули сохраненное действие.',
           'Перебирай копию списка (`_observers.ToList()`): так наблюдатель сможет отписаться прямо внутри оповещения.'])

m.xproblem('caching-decorator', 'Decorator: кэш и логирование', 2,
    'Есть интерфейс `IStockService { int GetQuantity(string sku); }`. Запрос в настоящий сервис медленный, поэтому сделай два '
    'декоратора, которые можно надевать друг на друга:\n\n'
    '* `CachingStockService(IStockService inner)`: запоминает ответ для каждого артикула и ходит в `inner` только при промахе; '
    'метод `void Invalidate(string sku)` сбрасывает кэш артикула;\n'
    '* `LoggingStockService(IStockService inner, List<string> log)`: перед запросом пишет в `log` `запрос <sku>`, после ответа '
    '`ответ <sku>: <q>`.\n\n'
    'Оба реализуют `IStockService` и получают оборачиваемый сервис в конструкторе.\n\n' + XUNIT_NOTE,
    r'''public class DecoratorTests
{
    class SlowService : IStockService
    {
        public int Calls;
        public Dictionary<string, int> Data { get; } = new() { ["A1"] = 10, ["B2"] = 0 };
        public int GetQuantity(string sku) { Calls++; return Data.GetValueOrDefault(sku); }
    }

    [Fact]
    public void Кэш_ходит_в_сервис_один_раз()
    {
        var slow = new SlowService();
        IStockService s = new CachingStockService(slow);
        Assert.Equal(10, s.GetQuantity("A1"));
        Assert.Equal(10, s.GetQuantity("A1"));
        Assert.Equal(0, s.GetQuantity("B2"));
        Assert.Equal(0, s.GetQuantity("B2"));
        Assert.Equal(2, slow.Calls);
    }

    [Fact]
    public void Сброс_кэша()
    {
        var slow = new SlowService();
        var s = new CachingStockService(slow);
        s.GetQuantity("A1");
        slow.Data["A1"] = 3;
        Assert.Equal(10, s.GetQuantity("A1"));
        s.Invalidate("A1");
        Assert.Equal(3, s.GetQuantity("A1"));
    }

    [Fact]
    public void Логирование()
    {
        var log = new List<string>();
        IStockService s = new LoggingStockService(new SlowService(), log);
        s.GetQuantity("A1");
        Assert.Equal(new[] { "запрос A1", "ответ A1: 10" }, log);
    }

    [Fact]
    public void Декораторы_складываются()
    {
        var slow = new SlowService();
        var log = new List<string>();
        IStockService s = new LoggingStockService(new CachingStockService(slow), log);
        s.GetQuantity("A1");
        s.GetQuantity("A1");
        Assert.Equal(4, log.Count);
        Assert.Equal(1, slow.Calls);
    }

    [Fact]
    public void Это_декораторы()
    {
        foreach (var t in new[] { typeof(CachingStockService), typeof(LoggingStockService) })
        {
            Assert.True(typeof(IStockService).IsAssignableFrom(t));
            var ctor = Assert.Single(t.GetConstructors());
            Assert.Equal(typeof(IStockService), ctor.GetParameters()[0].ParameterType);
        }
    }
}''',
    r'''public interface IStockService
{
    int GetQuantity(string sku);
}

public class CachingStockService : IStockService
{
    private readonly IStockService _inner;
    private readonly Dictionary<string, int> _cache = new();

    public CachingStockService(IStockService inner) => _inner = inner;

    public int GetQuantity(string sku)
    {
        if (!_cache.TryGetValue(sku, out var q))
        {
            q = _inner.GetQuantity(sku);
            _cache[sku] = q;
        }
        return q;
    }

    public void Invalidate(string sku) => _cache.Remove(sku);
}

public class LoggingStockService : IStockService
{
    private readonly IStockService _inner;
    private readonly List<string> _log;

    public LoggingStockService(IStockService inner, List<string> log)
    {
        _inner = inner;
        _log = log;
    }

    public int GetQuantity(string sku)
    {
        _log.Add($"запрос {sku}");
        int q = _inner.GetQuantity(sku);
        _log.Add($"ответ {sku}: {q}");
        return q;
    }
}''',
    r'''public interface IStockService
{
    int GetQuantity(string sku);
}

public class CachingStockService : IStockService
{
    public CachingStockService(IStockService inner) { }
    public int GetQuantity(string sku) => throw new NotImplementedException();
    public void Invalidate(string sku) => throw new NotImplementedException();
}

public class LoggingStockService : IStockService
{
    public LoggingStockService(IStockService inner, List<string> log) { }
    public int GetQuantity(string sku) => throw new NotImplementedException();
}''',
    hints=['Декоратор хранит `inner` в поле и в своем методе в какой-то момент вызывает `_inner.GetQuantity(sku)`.',
           'Для кэша подойдет `Dictionary<string, int>`. Обрати внимание: 0 тоже нормальный ответ, его тоже надо кэшировать.'])

m.xproblem('packaging', 'Decorator: упаковка посылки', 1,
    'Посылку можно упаковывать слоями в любом порядке. Интерфейс `IPackage` со свойствами `decimal Cost` и `string Description`:\n\n'
    '* `BasicBox(decimal cost)`: описание `Коробка`;\n'
    '* `GiftWrap(IPackage inner)`: +50, к описанию добавляется `, подарочная упаковка`;\n'
    '* `Fragile(IPackage inner)`: +30, `, хрупкое`;\n'
    '* `Insurance(IPackage inner, decimal declaredValue)`: + 2% от объявленной стоимости, `, страховка <value>` (value с двумя знаками).\n\n'
    'Декораторы можно надевать несколько раз и в любом порядке.\n\n' + XUNIT_NOTE,
    r'''public class PackagingTests
{
    [Fact]
    public void Просто_коробка()
    {
        IPackage p = new BasicBox(20m);
        Assert.Equal(20m, p.Cost);
        Assert.Equal("Коробка", p.Description);
    }

    [Fact]
    public void Слои()
    {
        IPackage p = new Insurance(new Fragile(new GiftWrap(new BasicBox(20m))), 1500m);
        Assert.Equal(130m, p.Cost);
        Assert.Equal("Коробка, подарочная упаковка, хрупкое, страховка 1500.00", p.Description);
    }

    [Fact]
    public void Другой_порядок_и_повтор()
    {
        IPackage p = new GiftWrap(new GiftWrap(new Fragile(new BasicBox(10m))));
        Assert.Equal(140m, p.Cost);
        Assert.Equal("Коробка, хрупкое, подарочная упаковка, подарочная упаковка", p.Description);
    }

    [Fact]
    public void Все_это_IPackage()
    {
        foreach (var t in new[] { typeof(BasicBox), typeof(GiftWrap), typeof(Fragile), typeof(Insurance) })
            Assert.True(typeof(IPackage).IsAssignableFrom(t));
        Assert.Equal(typeof(IPackage), typeof(GiftWrap).GetConstructors()[0].GetParameters()[0].ParameterType);
    }
}''',
    r'''public interface IPackage
{
    decimal Cost { get; }
    string Description { get; }
}

public class BasicBox : IPackage
{
    public BasicBox(decimal cost) => Cost = cost;
    public decimal Cost { get; }
    public string Description => "Коробка";
}

public abstract class PackageDecorator : IPackage
{
    protected readonly IPackage Inner;
    protected PackageDecorator(IPackage inner) => Inner = inner;
    public abstract decimal Cost { get; }
    public abstract string Description { get; }
}

public class GiftWrap : PackageDecorator
{
    public GiftWrap(IPackage inner) : base(inner) { }
    public override decimal Cost => Inner.Cost + 50m;
    public override string Description => Inner.Description + ", подарочная упаковка";
}

public class Fragile : PackageDecorator
{
    public Fragile(IPackage inner) : base(inner) { }
    public override decimal Cost => Inner.Cost + 30m;
    public override string Description => Inner.Description + ", хрупкое";
}

public class Insurance : PackageDecorator
{
    private readonly decimal _value;
    public Insurance(IPackage inner, decimal declaredValue) : base(inner) => _value = declaredValue;
    public override decimal Cost => Inner.Cost + _value * 0.02m;
    public override string Description => Inner.Description + $", страховка {_value:F2}";
}''',
    r'''public interface IPackage
{
    decimal Cost { get; }
    string Description { get; }
}

public class BasicBox : IPackage
{
    public BasicBox(decimal cost) { }
    public decimal Cost => throw new NotImplementedException();
    public string Description => throw new NotImplementedException();
}

// TODO: GiftWrap, Fragile, Insurance
public class GiftWrap : IPackage
{
    public GiftWrap(IPackage inner) { }
    public decimal Cost => throw new NotImplementedException();
    public string Description => throw new NotImplementedException();
}

public class Fragile : IPackage
{
    public Fragile(IPackage inner) { }
    public decimal Cost => throw new NotImplementedException();
    public string Description => throw new NotImplementedException();
}

public class Insurance : IPackage
{
    public Insurance(IPackage inner, decimal declaredValue) { }
    public decimal Cost => throw new NotImplementedException();
    public string Description => throw new NotImplementedException();
}''',
    hints=['Каждый слой берет стоимость и описание у `inner` и добавляет свое.',
           'Общий код слоев (поле `inner` и конструктор) удобно вынести в абстрактный базовый `PackageDecorator`.'])

m.xproblem('order-service', 'Все вместе: фабрика, стратегия и наблюдатель', 3,
    'Собери сервис заказов из трех паттернов.\n\n'
    '* `record Item(string Sku, decimal Price, int Qty)` и `record Receipt(int Number, decimal Subtotal, decimal Total, string Strategy)`;\n'
    '* стратегия `IPricingStrategy` со свойством `string Name` и методом `decimal Apply(decimal subtotal)`;\n'
    '* фабрика `StrategyFactory.Create(string code)`: `regular` (Name `regular`, без скидки), `vip` (Name `vip`, -15%), '
    '`sale` (Name `sale`, -25%, но итог не меньше 100, если подытог был не меньше 100). Неизвестный код дает `ArgumentException`;\n'
    '* наблюдатель `IOrderObserver { void OnOrderPlaced(Receipt receipt); }`;\n'
    '* `OrderService(IPricingStrategy strategy)` с методами `void Subscribe(IOrderObserver o)`, `void UseStrategy(IPricingStrategy s)` и '
    '`Receipt Place(IEnumerable<Item> items)`.\n\n'
    '`Place`: пустой заказ дает `ArgumentException`. Номера чеков 1, 2, 3... для каждого сервиса свои. `Total` это результат стратегии, '
    'округленный до копеек, `Strategy` это ее `Name`. После создания чека оповестить всех наблюдателей.\n\n' + XUNIT_NOTE,
    r'''public class OrderServiceTests
{
    class Journal : IOrderObserver
    {
        public List<Receipt> Receipts { get; } = new();
        public void OnOrderPlaced(Receipt receipt) => Receipts.Add(receipt);
    }

    static readonly Item[] Cart = { new("A1", 40m, 3), new("B2", 15.5m, 2) };   // 151

    [Fact]
    public void Фабрика_стратегий()
    {
        Assert.Equal("regular", StrategyFactory.Create("regular").Name);
        Assert.Equal(128.35m, StrategyFactory.Create("vip").Apply(151m));
        Assert.Equal(113.25m, StrategyFactory.Create("sale").Apply(151m));
        Assert.Equal(100m, StrategyFactory.Create("sale").Apply(120m));
        Assert.Equal(60m, StrategyFactory.Create("sale").Apply(80m));
        Assert.Throws<ArgumentException>(() => StrategyFactory.Create("free"));
    }

    [Fact]
    public void Чек_и_номера()
    {
        var service = new OrderService(StrategyFactory.Create("regular"));
        Assert.Equal(new Receipt(1, 151m, 151m, "regular"), service.Place(Cart));
        Assert.Equal(2, service.Place(Cart).Number);
        Assert.Equal(1, new OrderService(StrategyFactory.Create("vip")).Place(Cart).Number);
    }

    [Fact]
    public void Смена_стратегии()
    {
        var service = new OrderService(StrategyFactory.Create("regular"));
        service.UseStrategy(StrategyFactory.Create("vip"));
        var r = service.Place(Cart);
        Assert.Equal(128.35m, r.Total);
        Assert.Equal("vip", r.Strategy);
    }

    [Fact]
    public void Наблюдатели_получают_чек()
    {
        var service = new OrderService(StrategyFactory.Create("sale"));
        var a = new Journal();
        var b = new Journal();
        service.Subscribe(a);
        service.Subscribe(b);
        var r = service.Place(Cart);
        Assert.Same(r, Assert.Single(a.Receipts));
        Assert.Single(b.Receipts);
    }

    [Fact]
    public void Пустой_заказ()
    {
        var service = new OrderService(StrategyFactory.Create("regular"));
        var j = new Journal();
        service.Subscribe(j);
        Assert.Throws<ArgumentException>(() => service.Place(Array.Empty<Item>()));
        Assert.Empty(j.Receipts);
        Assert.Equal(1, service.Place(Cart).Number);
    }
}''',
    r'''public record Item(string Sku, decimal Price, int Qty);
public record Receipt(int Number, decimal Subtotal, decimal Total, string Strategy);

public interface IPricingStrategy
{
    string Name { get; }
    decimal Apply(decimal subtotal);
}

public class RegularPricing : IPricingStrategy
{
    public string Name => "regular";
    public decimal Apply(decimal subtotal) => subtotal;
}

public class VipPricing : IPricingStrategy
{
    public string Name => "vip";
    public decimal Apply(decimal subtotal) => subtotal * 0.85m;
}

public class SalePricing : IPricingStrategy
{
    public string Name => "sale";
    public decimal Apply(decimal subtotal) => subtotal >= 100m ? Math.Max(100m, subtotal * 0.75m) : subtotal * 0.75m;
}

public static class StrategyFactory
{
    public static IPricingStrategy Create(string code) => code switch
    {
        "regular" => new RegularPricing(),
        "vip" => new VipPricing(),
        "sale" => new SalePricing(),
        _ => throw new ArgumentException($"Неизвестная стратегия: {code}", nameof(code))
    };
}

public interface IOrderObserver
{
    void OnOrderPlaced(Receipt receipt);
}

public class OrderService
{
    private IPricingStrategy _strategy;
    private readonly List<IOrderObserver> _observers = new();
    private int _number;

    public OrderService(IPricingStrategy strategy) => _strategy = strategy;

    public void Subscribe(IOrderObserver o) => _observers.Add(o);
    public void UseStrategy(IPricingStrategy s) => _strategy = s;

    public Receipt Place(IEnumerable<Item> items)
    {
        var list = items.ToList();
        if (list.Count == 0) throw new ArgumentException("Пустой заказ", nameof(items));
        decimal subtotal = list.Sum(i => i.Price * i.Qty);
        var receipt = new Receipt(++_number, subtotal, Math.Round(_strategy.Apply(subtotal), 2), _strategy.Name);
        foreach (var o in _observers) o.OnOrderPlaced(receipt);
        return receipt;
    }
}''',
    r'''public record Item(string Sku, decimal Price, int Qty);
public record Receipt(int Number, decimal Subtotal, decimal Total, string Strategy);

public interface IPricingStrategy
{
    string Name { get; }
    decimal Apply(decimal subtotal);
}

public interface IOrderObserver
{
    void OnOrderPlaced(Receipt receipt);
}

public static class StrategyFactory
{
    public static IPricingStrategy Create(string code) => throw new NotImplementedException();
}

public class OrderService
{
    public OrderService(IPricingStrategy strategy) { }
    public void Subscribe(IOrderObserver o) => throw new NotImplementedException();
    public void UseStrategy(IPricingStrategy s) => throw new NotImplementedException();
    public Receipt Place(IEnumerable<Item> items) => throw new NotImplementedException();
}''',
    hints=['Начни со стратегий и фабрики, у них отдельные тесты.',
           'Номер чека это поле сервиса, которое увеличивается перед созданием чека: `++_number`.',
           'Проверку на пустой заказ делай до увеличения номера и до оповещения.'])

# =====================================================================
m = Module(17, 'async', 'async/await и Task', 'Асинхронные методы, WhenAll и WhenAny, отмена, обработка ошибок')

m.lesson('l1', 'Зачем async: Task и await', r'''
Представь официанта в кафе. Синхронный официант принимает заказ, идет на кухню и **стоит там**, пока повар не
приготовит блюдо. Остальные гости ждут. Асинхронный официант отдает заказ на кухню и идет к следующему столику,
а когда блюдо готово, возвращается за ним. Официант один, а обслуживает многих.

В программах "кухня" это **ожидание ввода-вывода**: запрос к базе данных, HTTP-запрос к другому сервису, чтение файла.
Пока ждем ответа, поток ничего не делает. `async`/`await` позволяет не держать поток занятым в это время.
Это особенно важно в веб-сервере: один сервер на ASP.NET Core обслуживает тысячи запросов.

> async/await это **не многопоточность**. Асинхронный код может работать и в одном потоке. Он про то, чтобы
> **не ждать впустую**, а не про то, чтобы считать на нескольких ядрах одновременно.

## Task и Task&lt;T&gt;

`Task` это "обещание, что работа когда-нибудь закончится", а `Task<T>` "обещание результата типа `T`":

```csharp
Task<int> task = api.GetStockAsync("A1");   // запрос ушел, результат еще не готов
int qty = await task;                        // подождать результат, не блокируя поток
```

## async и await

```csharp
public async Task<string> DescribeAsync(string sku)
{
    int qty = await _api.GetStockAsync(sku);     // метод "приостанавливается" здесь
    return qty > 0 ? $"{sku}: {qty} шт." : $"{sku}: нет в наличии";
}
```

* `async` разрешает использовать `await` внутри метода;
* `await` ждет задачу и достает из нее результат (или исключение);
* метод возвращает `Task<T>`, хотя `return` пишет просто `T`: компилятор сам упакует результат в задачу;
* асинхронные методы по соглашению называют с суффиксом `Async`.

| Метод возвращает | Внутри пишем |
|---|---|
| `Task` | ничего или `return;` |
| `Task<T>` | `return значениеТипаT;` |
| `void` | только для обработчиков событий, см. урок 3 |

## Ожидание без потока

Для имитации долгой операции используют `Task.Delay`, а не `Thread.Sleep`:

```csharp
await Task.Delay(500);     // поток свободен эти полсекунды
Thread.Sleep(500);         // поток заблокирован и ничего не делает
```

## async "до самого верха"

Если метод вызывает асинхронный метод, он обычно и сам становится асинхронным: `async` "поднимается" по цепочке
вызовов до точки входа. В программе с инструкциями верхнего уровня `await` можно писать прямо в коде:

```csharp
var checker = new StockChecker(new FakeApi());
Console.WriteLine(await checker.DescribeAsync("A1"));
```

> **Частая ошибка новичка.** Забыть `await`: `var qty = api.GetStockAsync("A1");`. В `qty` окажется `Task<int>`, а не число,
> и компилятор подскажет только если ты попробуешь использовать его как число. А вызов `DoWorkAsync();` без `await`
> вообще запустит работу "в фоне", и ее ошибки потеряются.

## Проверь себя

Какой тип у выражения `api.GetStockAsync("A1")` и какой у `await api.GetStockAsync("A1")`, если метод объявлен
как `Task<int> GetStockAsync(string sku)`?

<details><summary>Ответ</summary>

Первое это `Task<int>` (задача), второе это `int` (результат задачи).

</details>
''', links=[('Microsoft Learn: асинхронное программирование', f'{ML}/asynchronous-programming/'),
            ('Microsoft Learn: модель TAP', f'{ML}/asynchronous-programming/task-asynchronous-programming-model'),
            ('METANIT: async и await', 'https://metanit.com/sharp/tutorial/13.3.php')])

m.lesson('l2', 'Несколько задач, ошибки и отмена', r'''
## По очереди или одновременно

Если запросы не зависят друг от друга, их не нужно ждать по одному. Сначала **запусти** все, потом **жди**:

```csharp
// по очереди: 5 запросов по 200 мс = 1 секунда
foreach (var sku in skus) total += await api.GetStockAsync(sku);

// одновременно: около 200 мс
Task<int>[] tasks = skus.Select(sku => api.GetStockAsync(sku)).ToArray();   // все запросы уже ушли
int[] results = await Task.WhenAll(tasks);                                    // ждем все сразу
int total2 = results.Sum();
```

`Task.WhenAll` возвращает результаты **в том же порядке**, в каком были задачи, независимо от того, какая закончилась первой.

## Кто первый: WhenAny

`Task.WhenAny` завершается, когда закончилась **любая** задача, и возвращает ее саму:

```csharp
var quotes = suppliers.Select(s => s.QuoteAsync("A1")).ToList();
Task<decimal> first = await Task.WhenAny(quotes);
decimal price = await first;    // достать результат (или исключение) первой задачи
```

Классическое применение это таймаут: гонка между работой и `Task.Delay(timeout)`.
В новых версиях .NET для этого есть готовый метод `task.WaitAsync(TimeSpan)`.

## Исключения

Исключение внутри асинхронного метода "сохраняется" в задаче и выбрасывается в том месте, где ее ждут через `await`.
Поэтому обычный `try/catch` вокруг `await` работает:

```csharp
try
{
    int qty = await api.GetStockAsync(sku);
}
catch (HttpRequestException ex)
{
    Console.WriteLine($"Не удалось получить {sku}: {ex.Message}");
}
```

Если в `Task.WhenAll` упало несколько задач, `await` выбросит **первое** исключение, а все остальные лежат в
`task.Exception.InnerExceptions`. Если нужно знать результат каждой задачи отдельно, оборачивай `try/catch` каждую.

## Отмена: CancellationToken

Долгую операцию должно быть можно отменить: пользователь закрыл страницу, сервер останавливается.
В .NET для этого есть пара `CancellationTokenSource` (кто отменяет) и `CancellationToken` (кого отменяют):

```csharp
using var cts = new CancellationTokenSource();
cts.CancelAfter(TimeSpan.FromSeconds(5));             // отменить через 5 секунд

await ProcessAllAsync(skus, cts.Token);

async Task ProcessAllAsync(IEnumerable<string> skus, CancellationToken ct)
{
    foreach (var sku in skus)
    {
        ct.ThrowIfCancellationRequested();            // если отменили, бросить OperationCanceledException
        await api.UpdateAsync(sku, ct);               // токен передается дальше по цепочке
    }
}
```

* токен принимают последним параметром `CancellationToken ct = default`;
* методы .NET (`Task.Delay`, HTTP, EF Core) сами умеют его слушать;
* отмена это **просьба**: код должен проверять токен сам.

> **Частая ошибка новичка.** Ловить `catch (Exception)` и "проглатывать" отмену. `OperationCanceledException` лучше
> пропускать наверх: это не ошибка, а штатное завершение.

## Проверь себя

Что быстрее при пяти независимых запросах по 200 мс, и почему?

```csharp
var a = await api.GetAsync(1); var b = await api.GetAsync(2); // ...
// или
var all = await Task.WhenAll(api.GetAsync(1), api.GetAsync(2) /* ... */);
```

<details><summary>Ответ</summary>

Второй вариант, около 200 мс против 1 секунды: все запросы запускаются сразу и ждут ответа одновременно.

</details>
''', links=[('Microsoft Learn: Task.WhenAll', 'https://learn.microsoft.com/ru-ru/dotnet/api/system.threading.tasks.task.whenall'),
            ('Microsoft Learn: отмена задач', 'https://learn.microsoft.com/ru-ru/dotnet/standard/threading/cancellation-in-managed-threads')])

m.lesson('l3', 'Ловушки async: async void, .Result, забытый await', r'''
Эти вопросы очень любят на собеседованиях, потому что ошибки в них дают редкие и неприятные баги.

## async void

```csharp
public async void SaveAsync() { await db.SaveAsync(); throw new Exception("упс"); }
```

* вызывающий **не может дождаться** окончания: возвращать нечего;
* исключение **нельзя поймать** снаружи через `try/catch`, оно может уронить приложение;
* в тестах такой метод "заканчивается" раньше, чем реально сделал работу.

Правило: **всегда `async Task`**. `async void` допустим только в обработчиках событий UI (`button.Click += async (s, e) => ...`),
потому что там сигнатура задана событием.

## .Result и .Wait()

```csharp
int qty = api.GetStockAsync("A1").Result;   // блокирует поток до результата
```

Это превращает асинхронный код обратно в синхронный, только хуже: поток заблокирован, а в некоторых средах
(старый ASP.NET, WinForms, WPF) это приводит к **взаимной блокировке (deadlock)**: поток ждет задачу, а задача ждет
освобождения этого потока. Еще `.Result` заворачивает исключение в `AggregateException`.

Правило: внутри асинхронного кода **только `await`**.

## Забытый await

```csharp
public async Task ShipAsync(string sku)
{
    _repo.SaveAsync(sku);          // без await: работа ушла "в фон"
    _log.Add("отгружено");          // а это выполнится раньше сохранения
}
```

Компилятор предупредит (CS4014), но предупреждения легко пропустить. Последствия: ошибки сохранения теряются,
порядок действий непредсказуем.

## Асинхронность без async

Если метод только возвращает чужую задачу или готовое значение, `async` не обязателен:

```csharp
public Task<int> GetAsync(string sku) => _api.GetStockAsync(sku);     // просто вернуть задачу
public Task<int> ZeroAsync() => Task.FromResult(0);                    // готовый результат
```

## Шпаргалка

| Плохо | Хорошо |
|---|---|
| `async void DoAsync()` | `async Task DoAsync()` |
| `task.Result`, `task.Wait()` | `await task` |
| `Thread.Sleep(1000)` | `await Task.Delay(1000)` |
| вызов `DoAsync();` без `await` | `await DoAsync();` |
| `foreach` с `await` для независимых запросов | `Task.WhenAll` |

## Проверь себя

Почему исключение из `async void` метода нельзя поймать в вызывающем коде?

<details><summary>Ответ</summary>

У `async void` нет задачи, в которую можно было бы сохранить исключение, и вызывающему нечего ждать через `await`.
Исключение выбрасывается "в никуда" (в контекст синхронизации) уже после того, как вызывающий код пошел дальше.

</details>
''', links=[('Microsoft Learn: рекомендации по async', 'https://learn.microsoft.com/ru-ru/archive/msdn-magazine/2013/march/async-await-best-practices-in-asynchronous-programming')])

# ---------------------------------------------------------------- задачи m17

STOCK_API = r'''public interface IStockApi
{
    Task<int> GetStockAsync(string sku);
}'''

FAKE_API = r'''    class FakeApi : IStockApi
    {
        public Dictionary<string, int> Data { get; } = new() { ["A1"] = 5, ["B2"] = 0, ["C3"] = 12, ["D4"] = 7, ["E5"] = 1 };
        public int Calls, InFlight, MaxInFlight;
        public int DelayMs = 20;
        public async Task<int> GetStockAsync(string sku)
        {
            Calls++;
            InFlight++;
            MaxInFlight = Math.Max(MaxInFlight, InFlight);
            await Task.Delay(DelayMs);
            InFlight--;
            if (!Data.TryGetValue(sku, out var q)) throw new KeyNotFoundException($"нет товара {sku}");
            return q;
        }
    }'''

m.xproblem('first-async', 'Первые асинхронные методы', 1,
    'Остатки товаров приходят из внешнего сервиса с интерфейсом\n\n```csharp\n' + STOCK_API + '\n```\n\n'
    'Сделай `StockChecker(IStockApi api)` с асинхронными методами:\n\n'
    '* `Task<int> GetAsync(string sku)` возвращает остаток;\n'
    '* `Task<bool> IsAvailableAsync(string sku, int qty)`: хватает ли товара на `qty` штук;\n'
    '* `Task<string> DescribeAsync(string sku)`: `<sku>: <q> шт.` или `<sku>: нет в наличии`.\n\n'
    'Тесты тоже асинхронные: они подставляют фальшивый сервис с задержкой.\n\n' + XUNIT_NOTE,
    r'''public class FirstAsyncTests
{
''' + FAKE_API + r'''

    [Fact]
    public async Task Остаток()
    {
        var c = new StockChecker(new FakeApi());
        Assert.Equal(5, await c.GetAsync("A1"));
    }

    [Fact]
    public async Task Хватает_ли()
    {
        var c = new StockChecker(new FakeApi());
        Assert.True(await c.IsAvailableAsync("A1", 5));
        Assert.False(await c.IsAvailableAsync("A1", 6));
        Assert.False(await c.IsAvailableAsync("B2", 1));
    }

    [Fact]
    public async Task Описание()
    {
        var c = new StockChecker(new FakeApi());
        Assert.Equal("C3: 12 шт.", await c.DescribeAsync("C3"));
        Assert.Equal("B2: нет в наличии", await c.DescribeAsync("B2"));
    }

    [Fact]
    public void Методы_возвращают_Task()
    {
        Assert.Equal(typeof(Task<int>), typeof(StockChecker).GetMethod("GetAsync")!.ReturnType);
        Assert.Equal(typeof(Task<bool>), typeof(StockChecker).GetMethod("IsAvailableAsync")!.ReturnType);
        Assert.Equal(typeof(Task<string>), typeof(StockChecker).GetMethod("DescribeAsync")!.ReturnType);
    }

    [Fact]
    public async Task Ошибка_сервиса_доходит_до_вызывающего()
    {
        var c = new StockChecker(new FakeApi());
        await Assert.ThrowsAsync<KeyNotFoundException>(() => c.DescribeAsync("ZZZ"));
    }
}''',
    STOCK_API + r'''

public class StockChecker
{
    private readonly IStockApi _api;

    public StockChecker(IStockApi api) => _api = api;

    public Task<int> GetAsync(string sku) => _api.GetStockAsync(sku);

    public async Task<bool> IsAvailableAsync(string sku, int qty) => await _api.GetStockAsync(sku) >= qty;

    public async Task<string> DescribeAsync(string sku)
    {
        int q = await _api.GetStockAsync(sku);
        return q > 0 ? $"{sku}: {q} шт." : $"{sku}: нет в наличии";
    }
}''',
    STOCK_API + r'''

public class StockChecker
{
    public StockChecker(IStockApi api) { }

    public Task<int> GetAsync(string sku) => throw new NotImplementedException();
    public Task<bool> IsAvailableAsync(string sku, int qty) => throw new NotImplementedException();
    public Task<string> DescribeAsync(string sku) => throw new NotImplementedException();
}''',
    hints=['Метод с `await` внутри помечается `async`: `public async Task<bool> IsAvailableAsync(...)`.',
           '`return` внутри `async Task<string>` возвращает просто `string`.',
           '`GetAsync` может просто вернуть задачу сервиса без `async`/`await`.'])

m.xproblem('when-all', 'По очереди и одновременно', 2,
    'Сервис остатков тот же:\n\n```csharp\n' + STOCK_API + '\n```\n\n'
    'Сделай статический класс `StockReport` с методами:\n\n'
    '* `Task<int> TotalSequentialAsync(IStockApi api, IEnumerable<string> skus)`: запросы **строго по очереди**, сумма остатков;\n'
    '* `Task<int> TotalParallelAsync(IStockApi api, IEnumerable<string> skus)`: все запросы **одновременно** через `Task.WhenAll`;\n'
    '* `Task<int[]> GetAllAsync(IStockApi api, IReadOnlyList<string> skus)`: остатки в том же порядке, что артикулы, тоже одновременно.\n\n'
    'Тестовый сервис считает, сколько запросов было "в полете" одновременно.\n\n' + XUNIT_NOTE,
    r'''public class WhenAllTests
{
''' + FAKE_API + r'''

    static readonly string[] Skus = { "A1", "B2", "C3", "D4", "E5" };

    [Fact]
    public async Task По_очереди()
    {
        var api = new FakeApi();
        Assert.Equal(25, await StockReport.TotalSequentialAsync(api, Skus));
        Assert.Equal(5, api.Calls);
        Assert.Equal(1, api.MaxInFlight);
    }

    [Fact]
    public async Task Одновременно()
    {
        var api = new FakeApi();
        Assert.Equal(25, await StockReport.TotalParallelAsync(api, Skus));
        Assert.Equal(5, api.Calls);
        Assert.Equal(5, api.MaxInFlight);
    }

    [Fact]
    public async Task Порядок_результатов()
    {
        var api = new FakeApi();
        Assert.Equal(new[] { 12, 5, 0 }, await StockReport.GetAllAsync(api, new[] { "C3", "A1", "B2" }));
        Assert.Equal(3, api.MaxInFlight);
    }

    [Fact]
    public async Task Пустой_список()
    {
        Assert.Equal(0, await StockReport.TotalParallelAsync(new FakeApi(), Array.Empty<string>()));
        Assert.Empty(await StockReport.GetAllAsync(new FakeApi(), Array.Empty<string>()));
    }

    [Fact]
    public async Task Одновременно_быстрее()
    {
        var api = new FakeApi { DelayMs = 150 };
        var sw = System.Diagnostics.Stopwatch.StartNew();
        await StockReport.TotalParallelAsync(api, Skus);
        Assert.True(sw.ElapsedMilliseconds < 600, $"заняло {sw.ElapsedMilliseconds} мс, а по очереди было бы 750");
    }
}''',
    STOCK_API + r'''

public static class StockReport
{
    public static async Task<int> TotalSequentialAsync(IStockApi api, IEnumerable<string> skus)
    {
        int total = 0;
        foreach (var sku in skus) total += await api.GetStockAsync(sku);
        return total;
    }

    public static async Task<int> TotalParallelAsync(IStockApi api, IEnumerable<string> skus)
    {
        int[] results = await Task.WhenAll(skus.Select(api.GetStockAsync));
        return results.Sum();
    }

    public static Task<int[]> GetAllAsync(IStockApi api, IReadOnlyList<string> skus) =>
        Task.WhenAll(skus.Select(sku => api.GetStockAsync(sku)));
}''',
    STOCK_API + r'''

public static class StockReport
{
    public static Task<int> TotalSequentialAsync(IStockApi api, IEnumerable<string> skus) => throw new NotImplementedException();
    public static Task<int> TotalParallelAsync(IStockApi api, IEnumerable<string> skus) => throw new NotImplementedException();
    public static Task<int[]> GetAllAsync(IStockApi api, IReadOnlyList<string> skus) => throw new NotImplementedException();
}''',
    hints=['По очереди: `foreach` и `await` внутри цикла.',
           'Одновременно: сначала создай все задачи (`skus.Select(sku => api.GetStockAsync(sku))`), потом `await Task.WhenAll(...)`.',
           '`Task.WhenAll` для `Task<int>` возвращает `int[]` в порядке задач.'])

SUPPLIER = r'''public interface ISupplier
{
    string Name { get; }
    Task<decimal> QuoteAsync(string sku);
}'''

m.xproblem('when-any', 'Самый быстрый и самый дешевый поставщик', 2,
    'Поставщики отвечают на запрос цены с разной скоростью:\n\n```csharp\n' + SUPPLIER + '\n```\n\n'
    'Сделай статический класс `Quotes`:\n\n'
    '* `Task<string> FastestAsync(IReadOnlyList<ISupplier> suppliers, string sku)`: спрашивает всех одновременно и возвращает '
    '`<Name>: <цена F2>` того, кто ответил **первым** (используй `Task.WhenAny`);\n'
    '* `Task<string> CheapestAsync(IReadOnlyList<ISupplier> suppliers, string sku)`: ждет всех и возвращает в том же формате самого дешевого '
    '(при равной цене первого по списку).\n\n' + XUNIT_NOTE,
    r'''public class WhenAnyTests
{
    class Supplier : ISupplier
    {
        private readonly int _delay;
        private readonly decimal _price;
        public string Name { get; }
        public bool Asked;
        public Supplier(string name, int delayMs, decimal price) { Name = name; _delay = delayMs; _price = price; }
        public async Task<decimal> QuoteAsync(string sku) { Asked = true; await Task.Delay(_delay); return _price; }
    }

    [Fact]
    public async Task Самый_быстрый()
    {
        var list = new[] { new Supplier("Альфа", 400, 100m), new Supplier("Бета", 30, 120.5m), new Supplier("Гамма", 200, 90m) };
        Assert.Equal("Бета: 120.50", await Quotes.FastestAsync(list, "A1"));
        Assert.All(list, s => Assert.True(s.Asked));
    }

    [Fact]
    public async Task Быстрый_не_ждет_медленных()
    {
        var list = new[] { new Supplier("Медленный", 1500, 1m), new Supplier("Быстрый", 20, 2m) };
        var sw = System.Diagnostics.Stopwatch.StartNew();
        await Quotes.FastestAsync(list, "A1");
        Assert.True(sw.ElapsedMilliseconds < 1000, $"заняло {sw.ElapsedMilliseconds} мс");
    }

    [Fact]
    public async Task Самый_дешевый()
    {
        var list = new[] { new Supplier("Альфа", 100, 100m), new Supplier("Бета", 10, 120m), new Supplier("Гамма", 50, 90m) };
        Assert.Equal("Гамма: 90.00", await Quotes.CheapestAsync(list, "A1"));
    }

    [Fact]
    public async Task Равная_цена()
    {
        var list = new[] { new Supplier("Первый", 80, 50m), new Supplier("Второй", 10, 50m) };
        Assert.Equal("Первый: 50.00", await Quotes.CheapestAsync(list, "A1"));
    }
}''',
    SUPPLIER + r'''

public static class Quotes
{
    public static async Task<string> FastestAsync(IReadOnlyList<ISupplier> suppliers, string sku)
    {
        var tasks = suppliers.Select(s => s.QuoteAsync(sku)).ToList();
        var first = await Task.WhenAny(tasks);
        int i = tasks.IndexOf(first);
        return $"{suppliers[i].Name}: {await first:F2}";
    }

    public static async Task<string> CheapestAsync(IReadOnlyList<ISupplier> suppliers, string sku)
    {
        decimal[] prices = await Task.WhenAll(suppliers.Select(s => s.QuoteAsync(sku)));
        int best = 0;
        for (int i = 1; i < prices.Length; i++)
            if (prices[i] < prices[best]) best = i;
        return $"{suppliers[best].Name}: {prices[best]:F2}";
    }
}''',
    SUPPLIER + r'''

public static class Quotes
{
    public static Task<string> FastestAsync(IReadOnlyList<ISupplier> suppliers, string sku) => throw new NotImplementedException();
    public static Task<string> CheapestAsync(IReadOnlyList<ISupplier> suppliers, string sku) => throw new NotImplementedException();
}''',
    hints=['`Task.WhenAny(tasks)` возвращает саму задачу-победителя. Ее индекс в списке подскажет, какой это поставщик.',
           'Результат победителя достается через `await first`.',
           'Для самого дешевого все равно запускай запросы одновременно, а потом выбирай минимум по `int[]`/`decimal[]` из `WhenAll`.'])

m.xproblem('timeout', 'Таймаут для задачи', 2,
    'Напиши статический метод\n\n'
    '```csharp\npublic static async Task<T> TimeoutHelper.WithTimeout<T>(Task<T> task, TimeSpan timeout)\n```\n\n'
    'Если задача успела завершиться за `timeout`, вернуть ее результат (а если она упала, пробросить ее исключение). '
    'Иначе бросить `TimeoutException`. Сделай это через `Task.WhenAny` и `Task.Delay`, готовым `WaitAsync` не пользуйся.\n\n' + XUNIT_NOTE,
    r'''public class TimeoutTests
{
    static async Task<int> Slow(int ms, int value) { await Task.Delay(ms); return value; }
    static async Task<int> Broken() { await Task.Delay(10); throw new InvalidOperationException("сломалось"); }

    [Fact]
    public async Task Успела()
    {
        Assert.Equal(42, await TimeoutHelper.WithTimeout(Slow(20, 42), TimeSpan.FromMilliseconds(500)));
    }

    [Fact]
    public async Task Не_успела()
    {
        var sw = System.Diagnostics.Stopwatch.StartNew();
        await Assert.ThrowsAsync<TimeoutException>(() => TimeoutHelper.WithTimeout(Slow(2000, 1), TimeSpan.FromMilliseconds(50)));
        Assert.True(sw.ElapsedMilliseconds < 1500, "таймаут должен сработать, не дожидаясь задачи");
    }

    [Fact]
    public async Task Ошибка_задачи_пробрасывается()
    {
        var ex = await Assert.ThrowsAsync<InvalidOperationException>(() => TimeoutHelper.WithTimeout(Broken(), TimeSpan.FromSeconds(1)));
        Assert.Equal("сломалось", ex.Message);
    }

    [Fact]
    public async Task Уже_готовая_задача()
    {
        Assert.Equal("ok", await TimeoutHelper.WithTimeout(Task.FromResult("ok"), TimeSpan.Zero));
    }
}''',
    r'''public static class TimeoutHelper
{
    public static async Task<T> WithTimeout<T>(Task<T> task, TimeSpan timeout)
    {
        if (task.IsCompleted) return await task;
        var winner = await Task.WhenAny(task, Task.Delay(timeout));
        if (winner != task) throw new TimeoutException($"Операция не завершилась за {timeout.TotalMilliseconds} мс");
        return await task;
    }
}''',
    r'''public static class TimeoutHelper
{
    public static Task<T> WithTimeout<T>(Task<T> task, TimeSpan timeout) => throw new NotImplementedException();
}''',
    hints=['Гонка: `await Task.WhenAny(task, Task.Delay(timeout))`. Если победил не `task`, время вышло.',
           'Результат или исключение исходной задачи достается через `await task`.',
           'Уже завершенную задачу стоит вернуть сразу, даже если таймаут нулевой.'])

m.xproblem('cancellation', 'Отмена долгой обработки', 2,
    'Напиши статический метод\n\n'
    '```csharp\npublic static async Task<int> Processor.ProcessAllAsync(IReadOnlyList<string> skus,\n'
    '    Func<string, CancellationToken, Task> handle, CancellationToken ct)\n```\n\n'
    'Он обрабатывает артикулы **по очереди**: перед каждым проверяет токен (при отмене бросает `OperationCanceledException`), '
    'вызывает `handle(sku, ct)` и ждет. Возвращает количество обработанных артикулов.\n\n' + XUNIT_NOTE,
    r'''public class CancellationTests
{
    [Fact]
    public async Task Без_отмены()
    {
        var done = new List<string>();
        int n = await Processor.ProcessAllAsync(new[] { "A", "B", "C" },
            async (sku, ct) => { await Task.Delay(5, ct); done.Add(sku); }, CancellationToken.None);
        Assert.Equal(3, n);
        Assert.Equal(new[] { "A", "B", "C" }, done);
    }

    [Fact]
    public async Task Отмена_посередине()
    {
        var cts = new CancellationTokenSource();
        var done = new List<string>();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => Processor.ProcessAllAsync(new[] { "A", "B", "C", "D" },
            async (sku, ct) =>
            {
                await Task.Delay(1);
                done.Add(sku);
                if (done.Count == 2) cts.Cancel();
            }, cts.Token));
        Assert.Equal(new[] { "A", "B" }, done);
    }

    [Fact]
    public async Task Уже_отменен()
    {
        var cts = new CancellationTokenSource();
        cts.Cancel();
        int calls = 0;
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() =>
            Processor.ProcessAllAsync(new[] { "A" }, (sku, ct) => { calls++; return Task.CompletedTask; }, cts.Token));
        Assert.Equal(0, calls);
    }

    [Fact]
    public async Task Токен_передается_в_обработчик()
    {
        var cts = new CancellationTokenSource();
        CancellationToken seen = default;
        await Processor.ProcessAllAsync(new[] { "A" }, (sku, ct) => { seen = ct; return Task.CompletedTask; }, cts.Token);
        Assert.Equal(cts.Token, seen);
    }

    [Fact]
    public async Task Отмена_прерывает_ожидание()
    {
        var cts = new CancellationTokenSource(TimeSpan.FromMilliseconds(50));
        var sw = System.Diagnostics.Stopwatch.StartNew();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() =>
            Processor.ProcessAllAsync(new[] { "A", "B" }, (sku, ct) => Task.Delay(3000, ct), cts.Token));
        Assert.True(sw.ElapsedMilliseconds < 2000);
    }
}''',
    r'''public static class Processor
{
    public static async Task<int> ProcessAllAsync(IReadOnlyList<string> skus,
        Func<string, CancellationToken, Task> handle, CancellationToken ct)
    {
        int count = 0;
        foreach (var sku in skus)
        {
            ct.ThrowIfCancellationRequested();
            await handle(sku, ct);
            count++;
        }
        return count;
    }
}''',
    r'''public static class Processor
{
    public static Task<int> ProcessAllAsync(IReadOnlyList<string> skus,
        Func<string, CancellationToken, Task> handle, CancellationToken ct) => throw new NotImplementedException();
}''',
    hints=['`ct.ThrowIfCancellationRequested();` в начале каждой итерации.',
           'Обработчик это `Func<..., Task>`: вызов дает задачу, которую надо дождаться через `await`.',
           'Токен обязательно передай в `handle`: так обработчик сможет прервать собственное ожидание.'])

m.xproblem('partial-failures', 'Ошибки отдельных запросов', 2,
    'Нужно загрузить остатки для списка артикулов, но некоторые запросы падают. Один упавший запрос не должен ронять весь отчет.\n\n'
    '```csharp\n' + STOCK_API + '\npublic record LoadResult(IReadOnlyDictionary<string, int> Loaded, IReadOnlyList<string> Failed);\n```\n\n'
    'Напиши `Task<LoadResult> Loader.LoadAllAsync(IStockApi api, IReadOnlyList<string> skus)`: запросы идут **одновременно**, '
    'удачные попадают в `Loaded`, артикулы упавших в `Failed` в исходном порядке. Ошибка может случиться как внутри асинхронной '
    'части запроса, так и сразу при вызове `GetStockAsync`.\n\n' + XUNIT_NOTE,
    r'''public class PartialTests
{
    class FlakyApi : IStockApi
    {
        public int InFlight, MaxInFlight;
        public Task<int> GetStockAsync(string sku)
        {
            if (sku.StartsWith("!")) throw new ArgumentException("неверный артикул");   // ошибка сразу при вызове
            return Work(sku);
        }
        async Task<int> Work(string sku)
        {
            InFlight++;
            MaxInFlight = Math.Max(MaxInFlight, InFlight);
            await Task.Delay(20);
            InFlight--;
            if (sku.StartsWith("x")) throw new InvalidOperationException("сервис недоступен");
            return sku.Length;
        }
    }

    [Fact]
    public async Task Все_удачные()
    {
        var r = await Loader.LoadAllAsync(new FlakyApi(), new[] { "A1", "BBB" });
        Assert.Equal(2, r.Loaded["A1"]);
        Assert.Equal(3, r.Loaded["BBB"]);
        Assert.Empty(r.Failed);
    }

    [Fact]
    public async Task Ошибки_не_роняют_отчет()
    {
        var r = await Loader.LoadAllAsync(new FlakyApi(), new[] { "x1", "A1", "!bad", "CC", "x22" });
        Assert.Equal(new[] { "x1", "!bad", "x22" }, r.Failed);
        Assert.Equal(2, r.Loaded.Count);
        Assert.Equal(2, r.Loaded["CC"]);
    }

    [Fact]
    public async Task Запросы_одновременно()
    {
        var api = new FlakyApi();
        await Loader.LoadAllAsync(api, new[] { "A", "B", "C", "x" });
        Assert.Equal(4, api.MaxInFlight);
    }
}''',
    STOCK_API + r'''

public record LoadResult(IReadOnlyDictionary<string, int> Loaded, IReadOnlyList<string> Failed);

public static class Loader
{
    public static async Task<LoadResult> LoadAllAsync(IStockApi api, IReadOnlyList<string> skus)
    {
        var tasks = skus.Select(sku => TryLoad(api, sku)).ToList();
        var results = await Task.WhenAll(tasks);
        var loaded = new Dictionary<string, int>();
        var failed = new List<string>();
        foreach (var (sku, qty) in results)
        {
            if (qty is int q) loaded[sku] = q;
            else failed.Add(sku);
        }
        return new LoadResult(loaded, failed);
    }

    private static async Task<(string Sku, int? Qty)> TryLoad(IStockApi api, string sku)
    {
        try
        {
            return (sku, await api.GetStockAsync(sku));
        }
        catch (Exception)
        {
            return (sku, null);
        }
    }
}''',
    STOCK_API + r'''

public record LoadResult(IReadOnlyDictionary<string, int> Loaded, IReadOnlyList<string> Failed);

public static class Loader
{
    public static Task<LoadResult> LoadAllAsync(IStockApi api, IReadOnlyList<string> skus) => throw new NotImplementedException();
}''',
    hints=['Оберни каждый запрос в маленький `async` метод с `try/catch`, который возвращает `(sku, int?)`: `null` значит ошибка.',
           'Вызов `api.GetStockAsync(sku)` тоже должен быть внутри `try`: тогда поймается и ошибка, брошенная сразу при вызове.',
           'Запусти все такие обертки и дождись через `Task.WhenAll`: обертки не падают, поэтому `WhenAll` вернет все результаты.'])

m.xproblem('retry', 'Повтор при ошибке', 2,
    'Внешний сервис иногда отвечает ошибкой, и запрос стоит повторить. Напиши\n\n'
    '```csharp\npublic static async Task<T> Retry.RunAsync<T>(Func<Task<T>> action, int attempts, TimeSpan delay)\n```\n\n'
    '* вызывает `action` до `attempts` раз, между неудачными попытками ждет `delay`;\n'
    '* если попытка удалась, сразу возвращает результат;\n'
    '* если все попытки упали, пробрасывает **последнее** исключение (тот же тип и сообщение);\n'
    '* `attempts < 1` дает `ArgumentOutOfRangeException` (в том числе через `await`).\n\n' + XUNIT_NOTE,
    r'''public class RetryTests
{
    class Flaky
    {
        private readonly int _failures;
        public int Calls;
        public Flaky(int failures) => _failures = failures;
        public async Task<string> CallAsync()
        {
            Calls++;
            await Task.Delay(1);
            if (Calls <= _failures) throw new TimeoutException($"попытка {Calls}");
            return "ok";
        }
    }

    [Fact]
    public async Task Сразу_удачно()
    {
        var f = new Flaky(0);
        Assert.Equal("ok", await Retry.RunAsync(f.CallAsync, 3, TimeSpan.FromMilliseconds(1)));
        Assert.Equal(1, f.Calls);
    }

    [Fact]
    public async Task С_третьей_попытки()
    {
        var f = new Flaky(2);
        Assert.Equal("ok", await Retry.RunAsync(f.CallAsync, 3, TimeSpan.FromMilliseconds(1)));
        Assert.Equal(3, f.Calls);
    }

    [Fact]
    public async Task Попытки_кончились()
    {
        var f = new Flaky(10);
        var ex = await Assert.ThrowsAsync<TimeoutException>(() => Retry.RunAsync(f.CallAsync, 4, TimeSpan.FromMilliseconds(1)));
        Assert.Equal("попытка 4", ex.Message);
        Assert.Equal(4, f.Calls);
    }

    [Fact]
    public async Task Пауза_между_попытками()
    {
        var f = new Flaky(2);
        var sw = System.Diagnostics.Stopwatch.StartNew();
        await Retry.RunAsync(f.CallAsync, 3, TimeSpan.FromMilliseconds(100));
        Assert.True(sw.ElapsedMilliseconds >= 180, $"прошло {sw.ElapsedMilliseconds} мс, а пауз было две по 100");
    }

    [Fact]
    public async Task Неверное_число_попыток()
    {
        await Assert.ThrowsAsync<ArgumentOutOfRangeException>(() => Retry.RunAsync(() => Task.FromResult(1), 0, TimeSpan.Zero));
    }
}''',
    r'''public static class Retry
{
    public static async Task<T> RunAsync<T>(Func<Task<T>> action, int attempts, TimeSpan delay)
    {
        if (attempts < 1) throw new ArgumentOutOfRangeException(nameof(attempts));
        for (int i = 1; ; i++)
        {
            try
            {
                return await action();
            }
            catch (Exception) when (i < attempts)
            {
                await Task.Delay(delay);
            }
        }
    }
}''',
    r'''public static class Retry
{
    public static Task<T> RunAsync<T>(Func<Task<T>> action, int attempts, TimeSpan delay) => throw new NotImplementedException();
}''',
    hints=['Цикл по попыткам, внутри `try { return await action(); } catch { ... }`.',
           'Фильтр исключений `catch (Exception) when (i < attempts)` ловит только не последние попытки, а последнюю ошибку пропускает наверх как есть.',
           'Пауза между попытками: `await Task.Delay(delay);` в блоке `catch`.'])

m.xproblem('async-void', 'Почини async void', 1,
    'Класс в заготовке рассылает уведомления, но метод объявлен как `async void`: его нельзя дождаться, а ошибки отправки '
    'теряются. Исправь `NotificationService`:\n\n'
    '* `Task SendAllAsync(IEnumerable<string> recipients, Func<string, Task> send)` отправляет всем **по очереди** и возвращает `Task`;\n'
    '* свойство `int SentCount` считает успешные отправки;\n'
    '* если отправка упала, исключение должно дойти до вызывающего через `await` (остальным уже не отправляем).\n\n' + XUNIT_NOTE,
    r'''public class AsyncVoidTests
{
    [Fact]
    public void Возвращает_Task()
    {
        Assert.Equal(typeof(Task), typeof(NotificationService).GetMethod("SendAllAsync")!.ReturnType);
    }

    [Fact]
    public async Task Можно_дождаться()
    {
        var s = new NotificationService();
        var sent = new List<string>();
        await s.SendAllAsync(new[] { "a@x", "b@x", "c@x" }, async to => { await Task.Delay(20); sent.Add(to); });
        Assert.Equal(new[] { "a@x", "b@x", "c@x" }, sent);
        Assert.Equal(3, s.SentCount);
    }

    [Fact]
    public async Task Ошибка_доходит_до_вызывающего()
    {
        var s = new NotificationService();
        await Assert.ThrowsAsync<InvalidOperationException>(() => s.SendAllAsync(new[] { "a@x", "bad", "c@x" }, async to =>
        {
            await Task.Delay(5);
            if (to == "bad") throw new InvalidOperationException("почта не принимает");
        }));
        Assert.Equal(1, s.SentCount);
    }
}''',
    r'''public class NotificationService
{
    public int SentCount { get; private set; }

    public async Task SendAllAsync(IEnumerable<string> recipients, Func<string, Task> send)
    {
        foreach (var to in recipients)
        {
            await send(to);
            SentCount++;
        }
    }
}''',
    r'''public class NotificationService
{
    public int SentCount { get; private set; }

    public async void SendAllAsync(IEnumerable<string> recipients, Func<string, Task> send)
    {
        foreach (var to in recipients)
        {
            send(to);
            SentCount++;
        }
    }
}''',
    hints=['Замени `async void` на `async Task`.',
           'В заготовке есть вторая ошибка: вызов `send(to)` без `await`.'])
