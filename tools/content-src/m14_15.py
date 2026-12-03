from framework import *

ML = 'https://learn.microsoft.com/ru-ru/dotnet/csharp'
MT = 'https://metanit.com/sharp/tutorial'

XUNIT_NOTE = ('Эта задача проверяется **юнит-тестами**: читать ввод и печатать ничего не нужно, нужно написать классы. '
              'Код тестов открыт под условием, по нему видно, как будут вызываться твои методы.')

# =====================================================================
m = Module(14, 'oop-deep', 'ООП глубже и SOLID', 'Абстрактный класс или интерфейс, принципы SOLID, зависимости через конструктор')

m.lesson('l1', 'Абстрактный класс или интерфейс', r'''
В модуле 9 ты уже видел наследование, абстрактные классы и интерфейсы. Теперь главный вопрос, который любят на
собеседованиях: **когда что выбирать**.

Пример из жизни. **Интерфейс** это должностная инструкция: "кладовщик умеет принять товар и выдать товар". Кто ее
выполняет и как, не важно, а один человек может совмещать несколько должностей. **Абстрактный класс** это
недостроенный дом от застройщика: стены и коммуникации уже есть (общий код), а планировку квартиры доделывает
каждый жилец сам (абстрактные методы).

## Абстрактный класс

```csharp
public abstract class Delivery
{
    public decimal Cost(double weightKg)                 // общий код для всех наследников
    {
        if (weightKg <= 0) throw new ArgumentOutOfRangeException(nameof(weightKg));
        return Math.Max(MinCost, BaseCost(weightKg));
    }

    protected abstract decimal BaseCost(double weightKg);   // каждый наследник считает по-своему
    protected virtual decimal MinCost => 0m;                // можно переопределить, а можно оставить
}

public class Courier : Delivery
{
    protected override decimal BaseCost(double kg) => 80m + 10m * (decimal)kg;
}
```

* создать объект `new Delivery()` нельзя, только наследника;
* может хранить **поля и состояние**, иметь конструкторы и готовые методы;
* класс наследуется **только от одного** базового класса.

Прием выше называется **шаблонный метод (Template Method)**: общий алгоритм `Cost` записан один раз, а изменяемый
шаг `BaseCost` отдан наследникам.

## Интерфейс

```csharp
public interface IPriced { decimal Price { get; } }
public interface IWeighted { double WeightKg { get; } }

public class Milk : IPriced, IWeighted            // сколько угодно интерфейсов
{
    public decimal Price { get; }
    public double WeightKg { get; }
    public Milk(decimal price, double weightKg) { Price = price; WeightKg = weightKg; }
}
```

* это **контракт**: набор методов и свойств без состояния;
* класс (и даже `struct`) может реализовать **много** интерфейсов;
* с C# 8 в интерфейсе можно написать метод с реализацией по умолчанию, но полей в нем по-прежнему нет.

## Как выбирать

| Вопрос | Интерфейс | Абстрактный класс |
|---|---|---|
| Нужен общий код или поля? | нет | да |
| Типы родственные ("является")? | не обязательно | да, общий предок |
| Нужно несколько "ролей" у одного класса? | да | нет, базовый класс один |
| Будут подменять в тестах? | очень удобно | можно, но сложнее |

Практическое правило: **начинай с интерфейса**. Абстрактный класс добавляй, когда у реализаций появляется
повторяющийся код. Часто используют оба: интерфейс как контракт и абстрактный класс как "заготовку" для реализаций.

## Проверка роли через is

Когда объекты лежат в общей коллекции, проверить, умеет ли объект что-то, можно через `is`:

```csharp
double weight = 0;
foreach (object item in items)
    if (item is IWeighted w) weight += w.WeightKg;   // берем только то, что можно взвесить
```

## Явная реализация интерфейса

Если два интерфейса требуют метод с одинаковым именем, а смысл разный, используют **явную реализацию**:
метод доступен только через ссылку на интерфейс.

```csharp
var t = new Thermometer(20);
Console.WriteLine(((ICelsius)t).Read());      // 20
Console.WriteLine(((IFahrenheit)t).Read());   // 68
// t.Read();   // не скомпилируется: у самого класса публичного Read нет

public interface ICelsius { double Read(); }
public interface IFahrenheit { double Read(); }

public class Thermometer : ICelsius, IFahrenheit
{
    private readonly double _c;
    public Thermometer(double c) => _c = c;
    double ICelsius.Read() => _c;
    double IFahrenheit.Read() => _c * 9 / 5 + 32;
}
```

## Композиция вместо наследования

Наследование это самая сильная связь между классами: наследник зависит от всех деталей родителя. Часто лучше
**включить** объект внутрь (композиция, "имеет" вместо "является"):

```csharp
// Плохо: Warehouse "является" списком товаров, и снаружи можно вызвать любой метод List, например Clear()
public class Warehouse : List<Product> { }

// Хорошо: Warehouse "имеет" список и сам решает, что разрешить
public class Warehouse
{
    private readonly List<Product> _products = new();
    public void Receive(Product p) => _products.Add(p);
    public int Count => _products.Count;
}
```

> **Частая ошибка новичка.** Строить длинные цепочки наследования ради повторного использования кода
> (`Product -> FoodProduct -> DairyProduct -> Milk`). Через полгода любое изменение базового класса ломает всех.
> Наследуй, только если наследник **действительно является** родителем и может его заменить.

## Проверь себя

Почему в C# класс может реализовать несколько интерфейсов, но наследоваться только от одного класса?

<details><summary>Ответ</summary>

Интерфейс не содержит состояния (полей), поэтому нет конфликта, чьи данные и чью реализацию брать. При множественном
наследовании классов возникает "проблема ромба": два родителя с одинаковым методом или полем, и непонятно, какое
использовать. C# ее избегает.

</details>
''', links=[('Microsoft Learn: интерфейсы', f'{ML}/fundamentals/types/interfaces'),
            ('Microsoft Learn: абстрактные классы', f'{ML}/language-reference/keywords/abstract'),
            ('METANIT: абстрактные классы', f'{MT}/3.6.php'),
            ('METANIT: явная реализация интерфейсов', f'{MT}/3.47.php')])

m.lesson('l2', 'Принципы SOLID', r'''
SOLID это пять правил, которые помогают писать код, который легко менять. На собеседовании на стажировку почти
всегда просят их назвать и привести пример. Разберем каждый на примере склада: сначала как плохо, потом как лучше.

## S: Single Responsibility (единственная ответственность)

**У класса должна быть одна причина для изменения.**

Плохо: класс и проверяет заказ, и считает сумму, и формирует текст отчета. Поменялся формат отчета, и ты
лезешь в класс, где лежит расчет денег.

```csharp
public class OrderReport
{
    public string Build(List<OrderLine> lines)
    {
        // 20 строк проверок, 10 строк расчета, 15 строк форматирования...
    }
}
```

Лучше: три класса, каждый про одно. `OrderReport` только собирает их вместе.

```csharp
public class OrderValidator { public IReadOnlyList<string> Validate(IReadOnlyList<OrderLine> lines) { ... } }
public class PriceCalculator { public decimal Total(IReadOnlyList<OrderLine> lines) { ... } }
public class ReportFormatter { public string Format(IReadOnlyList<OrderLine> lines, decimal total) { ... } }
```

## O: Open/Closed (открыт для расширения, закрыт для изменения)

**Новое поведение добавляется новым кодом, а не правкой старого.**

Плохо: каждая новая скидка это новая ветка `switch` в методе `Checkout`. Его приходится менять и заново проверять.

Лучше: скидка это интерфейс, `Checkout` работает с любым набором правил:

```csharp
public interface IDiscountRule { decimal GetDiscount(Cart cart); }

public class Checkout
{
    private readonly IReadOnlyList<IDiscountRule> _rules;
    public Checkout(IEnumerable<IDiscountRule> rules) => _rules = rules.ToList();
    public decimal Total(Cart cart) => Math.Max(0, cart.Subtotal - _rules.Sum(r => r.GetDiscount(cart)));
}
```

Новая акция это новый класс, `Checkout` не меняется.

## L: Liskov Substitution (подстановка Лисков)

**Наследника можно подставить везде, где ожидается родитель, и ничего не сломается.**

Классический пример нарушения: `Square : Rectangle`. Квадрат вроде бы прямоугольник, но если у прямоугольника
можно отдельно поменять ширину, квадрат обязан менять и высоту. Код, который рассчитывал "увеличу ширину вдвое,
площадь вырастет вдвое", на квадрате выдаст в четыре раза больше.

```csharp
void Stretch(Rectangle r) { r.Width *= 2; }   // для Square сломает ожидания
```

Решение: не наследовать `Square` от `Rectangle`, а сделать общий интерфейс `IShape` и неизменяемые фигуры.
Признак нарушения LSP: наследник бросает `NotSupportedException` или "молча" меняет смысл метода родителя.

## I: Interface Segregation (разделение интерфейсов)

**Лучше несколько маленьких интерфейсов, чем один толстый.**

Плохо: `IMachine { Print(); Scan(); Fax(); }`, и простой принтер вынужден реализовать `Scan` через
`throw new NotSupportedException()` (это заодно и нарушение LSP).

Лучше: `IPrinter`, `IScanner`, `IFax`. Простой принтер реализует только `IPrinter`, МФУ все три.

## D: Dependency Inversion (инверсия зависимостей)

**Классы зависят от абстракций (интерфейсов), а не от конкретных реализаций.**

Плохо: `StockService` внутри себя делает `new SmtpEmailSender()`. Его нельзя проверить без настоящей почты и нельзя
заменить почту на Telegram.

Лучше: сервис получает интерфейс снаружи, через конструктор:

```csharp
public class StockService
{
    private readonly IStockRepository _repo;
    private readonly INotifier _notifier;

    public StockService(IStockRepository repo, INotifier notifier)
    {
        _repo = repo;
        _notifier = notifier;
    }
}
```

Это и есть основа **внедрения зависимостей (DI)**, на которой построен ASP.NET Core. В следующем уроке разберем,
как это помогает тестам.

## Шпаргалка

| Буква | Принцип | Одной фразой |
|---|---|---|
| S | Single Responsibility | одна причина для изменения |
| O | Open/Closed | расширяй новым классом, а не правкой |
| L | Liskov Substitution | наследник честно заменяет родителя |
| I | Interface Segregation | маленькие интерфейсы под конкретные роли |
| D | Dependency Inversion | зависимость от интерфейсов, передача через конструктор |

> **Частая ошибка новичка.** Применять SOLID "до упора": интерфейс на каждый класс, по классу на каждую строку.
> Принципы нужны, чтобы код было **легче менять**. Если стало сложнее, ты перестарался.

## Проверь себя

Метод `Pay(string method)` содержит `switch (method) { case "card": ... case "cash": ... }`, и в него постоянно
добавляют новые способы оплаты. Какой принцип нарушен и как исправить?

<details><summary>Ответ</summary>

Open/Closed. Сделать интерфейс `IPaymentMethod` с методом `Pay`, по классу на способ оплаты, и передавать нужный
объект. Новый способ оплаты это новый класс, а старый код не меняется. Заодно это паттерн Strategy из модуля 16.

</details>
''', links=[('Microsoft Learn: принципы архитектуры', 'https://learn.microsoft.com/ru-ru/dotnet/architecture/modern-web-apps-azure/architectural-principles'),
            ('METANIT: принципы SOLID', 'https://metanit.com/sharp/patterns/5.1.php')])

m.lesson('l3', 'Зависимости через конструктор и тесты', r'''
Представь, что ты проверяешь сигнализацию на складе. Ждать настоящего вора долго и опасно, поэтому проверяют
**имитацией**: нажимают тестовую кнопку и смотрят, пришло ли сообщение. В программировании так же: чтобы проверить
`StockService`, не нужна настоящая база данных и настоящая почта, достаточно **подставных объектов (fakes)**.

Это работает, только если сервис зависит от интерфейсов (принцип D из SOLID).

## Подставные реализации

```csharp
// Реальная программа
var service = new StockService(new SqlStockRepository(...), new EmailNotifier(...), lowStockThreshold: 5);

// Тест
var repo = new InMemoryStockRepository();
repo.SetQuantity("A1", 10);
var notifier = new FakeNotifier();
var service = new StockService(repo, notifier, lowStockThreshold: 5);

service.Ship("A1", 7);

Assert.Equal(3, repo.GetQuantity("A1"));
Assert.Single(notifier.Messages);   // проверили, что уведомление ушло

public class FakeNotifier : INotifier
{
    public List<string> Messages { get; } = new();
    public void Send(string to, string message) => Messages.Add(message);
}
```

## Как читать юнит-тест

Почти каждый тест состоит из трех частей, их называют **Arrange, Act, Assert** (подготовка, действие, проверка):

```csharp
[Fact]
public void Отгрузка_уменьшает_остаток()
{
    // Arrange
    var repo = new InMemoryStockRepository();
    repo.SetQuantity("A1", 10);
    var service = new StockService(repo, new FakeNotifier(), 5);

    // Act
    bool ok = service.Ship("A1", 4);

    // Assert
    Assert.True(ok);
    Assert.Equal(6, repo.GetQuantity("A1"));
}
```

`[Fact]` помечает метод-тест, а `Assert.Equal(ожидание, факт)` падает с понятным сообщением, если значения не совпали.
Так устроены задачи с юнит-тестами в этом и следующих модулях: тесты уже написаны, а классы пишешь ты.
Перед решением полезно прочитать тесты: в них точно видно, как будут вызываться твои методы.

## Почему именно конструктор

Зависимость можно получить тремя способами: создать внутри (`new`), взять из статического поля или получить снаружи.
Передача через конструктор лучше всего:

* по конструктору сразу видно, что классу нужно для работы;
* объект нельзя создать "наполовину", без нужных зависимостей;
* в тестах легко подставить fake.

В ASP.NET Core объекты с зависимостями создает **DI-контейнер**: ты один раз говоришь "для `INotifier` используй
`EmailNotifier`", а дальше он сам передает нужные объекты в конструкторы. Это будет в проекте склада.

> **Частая ошибка новичка.** Сделать зависимость `static` (например, `static Database Db`) "для удобства".
> Такой код невозможно протестировать по отдельности, и все классы оказываются незаметно связаны друг с другом.

## Проверь себя

Что в тесте означают Arrange, Act и Assert?

<details><summary>Ответ</summary>

Arrange: подготовка объектов и данных. Act: одно действие, которое проверяем. Assert: проверка результата.

</details>
''', links=[('Microsoft Learn: модульное тестирование в .NET', 'https://learn.microsoft.com/ru-ru/dotnet/core/testing/unit-testing-best-practices'),
            ('Microsoft Learn: внедрение зависимостей', 'https://learn.microsoft.com/ru-ru/dotnet/core/extensions/dependency-injection')])

# ---------------------------------------------------------------- задачи m14

m.xproblem('shapes', 'Фигуры на абстрактном классе', 1,
    'Сделай абстрактный класс `Shape` с абстрактными методами `double Area()` и `double Perimeter()`, абстрактным свойством '
    '`string Name` и **обычным** методом `string Describe()`, который возвращает `"<Name>: площадь <S>"` (площадь с двумя знаками '
    'после точки). Наследники:\n\n'
    '* `Circle(double radius)` с названием `Круг`;\n'
    '* `Rectangle(double width, double height)` с названием `Прямоугольник`;\n'
    '* `Square(double side)` с названием `Квадрат` (наследуется от `Rectangle`: фигуры неизменяемые, поэтому здесь это честно).\n\n'
    'Еще нужен статический метод `ShapeTools.TotalArea(IEnumerable<Shape> shapes)`.\n\n' + XUNIT_NOTE,
    r'''public class ShapesTests
{
    [Fact]
    public void Shape_абстрактный()
    {
        Assert.True(typeof(Shape).IsAbstract);
        Assert.True(typeof(Shape).GetMethod("Area")!.IsAbstract);
        Assert.False(typeof(Shape).GetMethod("Describe")!.IsAbstract);
    }

    [Fact]
    public void Круг()
    {
        var c = new Circle(2);
        Assert.Equal(Math.PI * 4, c.Area(), 6);
        Assert.Equal(Math.PI * 4, c.Perimeter(), 6);
        Assert.Equal("Круг", c.Name);
    }

    [Fact]
    public void Прямоугольник()
    {
        var r = new Rectangle(3, 4.5);
        Assert.Equal(13.5, r.Area(), 6);
        Assert.Equal(15, r.Perimeter(), 6);
        Assert.Equal("Прямоугольник", r.Name);
    }

    [Fact]
    public void Квадрат_это_прямоугольник()
    {
        var s = new Square(5);
        Assert.Equal(25, s.Area(), 6);
        Assert.Equal(20, s.Perimeter(), 6);
        Assert.Equal("Квадрат", s.Name);
        Assert.IsAssignableFrom<Rectangle>(s);
    }

    [Fact]
    public void Describe_общий_для_всех()
    {
        Assert.Equal("Круг: площадь 3.14", new Circle(1).Describe());
        Assert.Equal("Квадрат: площадь 2.25", new Square(1.5).Describe());
    }

    [Fact]
    public void Суммарная_площадь()
    {
        var shapes = new List<Shape> { new Circle(1), new Rectangle(2, 3), new Square(2) };
        Assert.Equal(Math.PI + 6 + 4, ShapeTools.TotalArea(shapes), 6);
        Assert.Equal(0, ShapeTools.TotalArea(new List<Shape>()), 6);
    }
}''',
    r'''public abstract class Shape
{
    public abstract string Name { get; }
    public abstract double Area();
    public abstract double Perimeter();
    public string Describe() => $"{Name}: площадь {Area():F2}";
}

public class Circle : Shape
{
    private readonly double _r;
    public Circle(double radius) => _r = radius;
    public override string Name => "Круг";
    public override double Area() => Math.PI * _r * _r;
    public override double Perimeter() => 2 * Math.PI * _r;
}

public class Rectangle : Shape
{
    protected readonly double W, H;
    public Rectangle(double width, double height) { W = width; H = height; }
    public override string Name => "Прямоугольник";
    public override double Area() => W * H;
    public override double Perimeter() => 2 * (W + H);
}

public class Square : Rectangle
{
    public Square(double side) : base(side, side) { }
    public override string Name => "Квадрат";
}

public static class ShapeTools
{
    public static double TotalArea(IEnumerable<Shape> shapes) => shapes.Sum(s => s.Area());
}''',
    r'''public class Shape
{
    // TODO: сделай класс абстрактным, добавь Name, Area(), Perimeter() и Describe()
    public virtual string Name => throw new NotImplementedException();
    public virtual double Area() => throw new NotImplementedException();
    public virtual double Perimeter() => throw new NotImplementedException();
    public string Describe() => throw new NotImplementedException();
}

public class Circle : Shape
{
    public Circle(double radius) { }
}

public class Rectangle : Shape
{
    public Rectangle(double width, double height) { }
}

public class Square : Rectangle
{
    public Square(double side) : base(side, side) { }
}

public static class ShapeTools
{
    public static double TotalArea(IEnumerable<Shape> shapes) => throw new NotImplementedException();
}''',
    hints=['`public abstract double Area();` объявляет метод без тела, наследник обязан написать `public override double Area()`.',
           'В `Describe` можно вызывать абстрактные `Name` и `Area()`: в момент вызова это будут методы конкретного наследника.',
           'Конструктор `Square` просто передает сторону дважды: `public Square(double side) : base(side, side) { }`.'])

m.xproblem('roles', 'Роли товаров через интерфейсы', 1,
    'На складе лежат разные вещи. У всех есть цена, но не все можно взвесить, и не у всех есть срок годности. '
    'Опиши три интерфейса и три класса:\n\n'
    '* `IPriced { decimal Price { get; } }`, `IWeighted { double WeightKg { get; } }`, `IPerishable { DateOnly ExpiresOn { get; } }`;\n'
    '* `Milk(decimal price, double weightKg, DateOnly expiresOn)` реализует все три;\n'
    '* `Hammer(decimal price, double weightKg)` реализует `IPriced` и `IWeighted`;\n'
    '* `GiftCard(decimal price)` реализует только `IPriced`.\n\n'
    'И статический класс `Warehouse`:\n\n'
    '* `decimal TotalPrice(IEnumerable<IPriced> items)`;\n'
    '* `double TotalWeight(IEnumerable<object> items)` суммирует вес только тех объектов, которые можно взвесить;\n'
    '* `List<IPerishable> Expired(IEnumerable<object> items, DateOnly today)` возвращает просроченные (срок строго раньше `today`) в исходном порядке.\n\n' + XUNIT_NOTE,
    r'''public class RolesTests
{
    static readonly DateOnly Today = new(2026, 12, 3);

    [Fact]
    public void Классы_реализуют_нужные_интерфейсы()
    {
        var milk = new Milk(42m, 1.0, Today);
        Assert.IsAssignableFrom<IPriced>(milk);
        Assert.IsAssignableFrom<IWeighted>(milk);
        Assert.IsAssignableFrom<IPerishable>(milk);
        object hammer = new Hammer(300m, 0.8);
        Assert.True(hammer is IWeighted);
        Assert.False(hammer is IPerishable);
        object card = new GiftCard(500m);
        Assert.True(card is IPriced);
        Assert.False(card is IWeighted);
    }

    [Fact]
    public void Интерфейсы_это_интерфейсы()
    {
        Assert.True(typeof(IPriced).IsInterface);
        Assert.True(typeof(IWeighted).IsInterface);
        Assert.True(typeof(IPerishable).IsInterface);
    }

    [Fact]
    public void Общая_цена()
    {
        var items = new IPriced[] { new Milk(42.5m, 1, Today), new Hammer(300m, 0.8), new GiftCard(500m) };
        Assert.Equal(842.5m, Warehouse.TotalPrice(items));
    }

    [Fact]
    public void Вес_только_у_того_что_взвешивается()
    {
        var items = new object[] { new Milk(42m, 1.0, Today), new GiftCard(500m), new Hammer(300m, 0.75), "просто строка" };
        Assert.Equal(1.75, Warehouse.TotalWeight(items), 9);
        Assert.Equal(0, Warehouse.TotalWeight(new object[] { new GiftCard(1m) }), 9);
    }

    [Fact]
    public void Просрочка()
    {
        var old1 = new Milk(40m, 1, Today.AddDays(-2));
        var fresh = new Milk(40m, 1, Today);
        var old2 = new Milk(41m, 1, Today.AddDays(-1));
        var items = new object[] { old1, new Hammer(1m, 1), fresh, old2 };
        var expired = Warehouse.Expired(items, Today);
        Assert.Equal(2, expired.Count);
        Assert.Same(old1, expired[0]);
        Assert.Same(old2, expired[1]);
    }
}''',
    r'''public interface IPriced { decimal Price { get; } }
public interface IWeighted { double WeightKg { get; } }
public interface IPerishable { DateOnly ExpiresOn { get; } }

public class Milk : IPriced, IWeighted, IPerishable
{
    public decimal Price { get; }
    public double WeightKg { get; }
    public DateOnly ExpiresOn { get; }
    public Milk(decimal price, double weightKg, DateOnly expiresOn) { Price = price; WeightKg = weightKg; ExpiresOn = expiresOn; }
}

public class Hammer : IPriced, IWeighted
{
    public decimal Price { get; }
    public double WeightKg { get; }
    public Hammer(decimal price, double weightKg) { Price = price; WeightKg = weightKg; }
}

public class GiftCard : IPriced
{
    public decimal Price { get; }
    public GiftCard(decimal price) => Price = price;
}

public static class Warehouse
{
    public static decimal TotalPrice(IEnumerable<IPriced> items) => items.Sum(x => x.Price);

    public static double TotalWeight(IEnumerable<object> items)
    {
        double sum = 0;
        foreach (var item in items)
            if (item is IWeighted w) sum += w.WeightKg;
        return sum;
    }

    public static List<IPerishable> Expired(IEnumerable<object> items, DateOnly today) =>
        items.OfType<IPerishable>().Where(p => p.ExpiresOn < today).ToList();
}''',
    r'''public interface IPriced { decimal Price { get; } }
public interface IWeighted { double WeightKg { get; } }
public interface IPerishable { DateOnly ExpiresOn { get; } }

// TODO: классы должны реализовать нужные интерфейсы

public class Milk
{
    public Milk(decimal price, double weightKg, DateOnly expiresOn) { }
}

public class Hammer
{
    public Hammer(decimal price, double weightKg) { }
}

public class GiftCard
{
    public GiftCard(decimal price) { }
}

public static class Warehouse
{
    // TODO: TotalPrice, TotalWeight, Expired
}''',
    hints=['Класс перечисляет интерфейсы через запятую: `public class Milk : IPriced, IWeighted, IPerishable`.',
           '`if (item is IWeighted w)` одновременно проверяет и приводит тип.',
           '`items.OfType<IPerishable>()` оставляет только объекты нужного типа.'])

m.xproblem('explicit', 'Явная реализация интерфейса', 2,
    'Термометр на складе должен работать и с европейской системой (`ICelsius`), и с американской (`IFahrenheit`). '
    'Оба интерфейса требуют метод `double Read()`, но возвращать он должен разное.\n\n'
    'Напиши `Thermometer(double celsius)`, который реализует оба интерфейса **явно**: у самого класса не должно быть '
    'публичного метода `Read`. Градусы Фаренгейта: `C * 9 / 5 + 32`. Еще нужен публичный метод `string Display()`, '
    'который возвращает, например, `21.5 °C / 70.7 °F` (по одному знаку после точки).\n\n' + XUNIT_NOTE,
    r'''public class ExplicitTests
{
    [Fact]
    public void Цельсий()
    {
        ICelsius t = new Thermometer(21.5);
        Assert.Equal(21.5, t.Read(), 9);
    }

    [Fact]
    public void Фаренгейт()
    {
        IFahrenheit t = new Thermometer(100);
        Assert.Equal(212, t.Read(), 9);
        Assert.Equal(-40, ((IFahrenheit)new Thermometer(-40)).Read(), 9);
    }

    [Fact]
    public void Нет_публичного_Read()
    {
        Assert.Null(typeof(Thermometer).GetMethod("Read"));
    }

    [Fact]
    public void Оба_интерфейса()
    {
        object t = new Thermometer(0);
        Assert.True(t is ICelsius);
        Assert.True(t is IFahrenheit);
    }

    [Fact]
    public void Display()
    {
        Assert.Equal("21.5 °C / 70.7 °F", new Thermometer(21.5).Display());
        Assert.Equal("-10.0 °C / 14.0 °F", new Thermometer(-10).Display());
    }
}''',
    r'''public interface ICelsius { double Read(); }
public interface IFahrenheit { double Read(); }

public class Thermometer : ICelsius, IFahrenheit
{
    private readonly double _celsius;
    public Thermometer(double celsius) => _celsius = celsius;

    double ICelsius.Read() => _celsius;
    double IFahrenheit.Read() => _celsius * 9 / 5 + 32;

    public string Display() => $"{_celsius:F1} °C / {((IFahrenheit)this).Read():F1} °F";
}''',
    r'''public interface ICelsius { double Read(); }
public interface IFahrenheit { double Read(); }

public class Thermometer : ICelsius, IFahrenheit
{
    public Thermometer(double celsius) { }

    // TODO: так у класса появился публичный Read, а нужно две явные реализации
    public double Read() => throw new NotImplementedException();

    public string Display() => throw new NotImplementedException();
}''',
    hints=['Явная реализация пишется без `public` и с именем интерфейса: `double ICelsius.Read() => ...`.',
           'Внутри класса вызвать явную реализацию можно через приведение: `((IFahrenheit)this).Read()`.'])

m.xproblem('template-method', 'Доставка: общий код в абстрактном классе', 2,
    'Есть три способа доставки, и у всех одинаковые правила: вес должен быть больше нуля, стоимость не меньше минимальной, '
    'результат округляется до копеек. Различается только базовая формула. Сделай абстрактный класс `Delivery`:\n\n'
    '* `public decimal Cost(double weightKg)`: **не виртуальный**, общий для всех. Если вес ≤ 0, бросает '
    '`ArgumentOutOfRangeException`. Иначе возвращает `Math.Round(Math.Max(MinCost, BaseCost(weightKg)), 2)`;\n'
    '* `protected abstract decimal BaseCost(double weightKg)`;\n'
    '* `protected virtual decimal MinCost => 0m;`.\n\n'
    'Наследники:\n\n'
    '| Класс | BaseCost | MinCost |\n|---|---|---|\n'
    '| `Courier` | 80 + 10 за кг | 0 |\n| `Post` | 30 + 5 за кг | 50 |\n| `Pickup` | 0 | 0 |\n\n' + XUNIT_NOTE,
    r'''public class DeliveryTests
{
    [Fact]
    public void Delivery_абстрактный_и_Cost_не_виртуальный()
    {
        Assert.True(typeof(Delivery).IsAbstract);
        var cost = typeof(Delivery).GetMethod("Cost")!;
        Assert.False(cost.IsVirtual);
        Assert.True(typeof(Courier).IsSubclassOf(typeof(Delivery)));
        Assert.True(typeof(Post).IsSubclassOf(typeof(Delivery)));
        Assert.True(typeof(Pickup).IsSubclassOf(typeof(Delivery)));
    }

    [Fact]
    public void Курьер()
    {
        Assert.Equal(100m, new Courier().Cost(2));
        Assert.Equal(82.35m, new Courier().Cost(0.235));
    }

    [Fact]
    public void Почта_с_минимальной_стоимостью()
    {
        Assert.Equal(50m, new Post().Cost(1));
        Assert.Equal(80m, new Post().Cost(10));
    }

    [Fact]
    public void Самовывоз_бесплатно()
    {
        Assert.Equal(0m, new Pickup().Cost(25));
    }

    [Fact]
    public void Неверный_вес()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => new Courier().Cost(0));
        Assert.Throws<ArgumentOutOfRangeException>(() => new Post().Cost(-1));
    }

    [Fact]
    public void Работает_через_базовый_тип()
    {
        var all = new List<Delivery> { new Courier(), new Post(), new Pickup() };
        Assert.Equal(new[] { 130m, 55m, 0m }, all.Select(d => d.Cost(5)).ToArray());
    }
}''',
    r'''public abstract class Delivery
{
    public decimal Cost(double weightKg)
    {
        if (weightKg <= 0) throw new ArgumentOutOfRangeException(nameof(weightKg), "Вес должен быть больше нуля");
        return Math.Round(Math.Max(MinCost, BaseCost(weightKg)), 2);
    }

    protected abstract decimal BaseCost(double weightKg);
    protected virtual decimal MinCost => 0m;
}

public class Courier : Delivery
{
    protected override decimal BaseCost(double weightKg) => 80m + 10m * (decimal)weightKg;
}

public class Post : Delivery
{
    protected override decimal BaseCost(double weightKg) => 30m + 5m * (decimal)weightKg;
    protected override decimal MinCost => 50m;
}

public class Pickup : Delivery
{
    protected override decimal BaseCost(double weightKg) => 0m;
}''',
    r'''public abstract class Delivery
{
    // TODO: общий метод Cost, абстрактный BaseCost, виртуальное MinCost
    public decimal Cost(double weightKg) => throw new NotImplementedException();
}

public class Courier : Delivery { }
public class Post : Delivery { }
public class Pickup : Delivery { }''',
    hints=['`protected` значит "видно только этому классу и наследникам": снаружи `BaseCost` вызвать нельзя, только через `Cost`.',
           'Вес приходит как `double`, а считать надо в `decimal`: `(decimal)weightKg`.',
           'Переопределить свойство можно так же, как метод: `protected override decimal MinCost => 50m;`.'])

SRP_TESTS = r'''public class SrpTests
{
    static List<OrderLine> Lines() => new()
    {
        new OrderLine("Молоко", 42.50m, 2),
        new OrderLine("Сыр", 310m, 3)
    };

    [Fact]
    public void Валидатор_пустой_заказ()
    {
        Assert.Equal(new[] { "заказ пустой" }, new OrderValidator().Validate(new List<OrderLine>()));
    }

    [Fact]
    public void Валидатор_ошибки_по_строкам()
    {
        var lines = new List<OrderLine>
        {
            new OrderLine("Хлеб", 20m, 1),
            new OrderLine(" ", 0m, 1),
            new OrderLine("Чай", 50m, -2)
        };
        Assert.Equal(new[]
        {
            "строка 2: нет названия",
            "строка 2: цена должна быть больше 0",
            "строка 3: количество должно быть больше 0"
        }, new OrderValidator().Validate(lines));
        Assert.Empty(new OrderValidator().Validate(Lines()));
    }

    [Fact]
    public void Калькулятор_без_скидки()
    {
        Assert.Equal(999.99m, new PriceCalculator().Total(new List<OrderLine> { new OrderLine("A", 333.33m, 3) }));
    }

    [Fact]
    public void Калькулятор_скидка_от_1000()
    {
        Assert.Equal(964.25m, new PriceCalculator().Total(Lines()));   // (85 + 930) * 0.95
        Assert.Equal(950m, new PriceCalculator().Total(new List<OrderLine> { new OrderLine("A", 1000m, 1) }));
    }

    [Fact]
    public void Форматирование()
    {
        Assert.Equal("Молоко x2 = 85.00\nСыр x3 = 930.00\nИтого: 964.25", new ReportFormatter().Format(Lines(), 964.25m));
    }

    [Fact]
    public void Отчет_собирает_части()
    {
        var report = new OrderReport(new OrderValidator(), new PriceCalculator(), new ReportFormatter());
        Assert.Equal("Молоко x2 = 85.00\nСыр x3 = 930.00\nИтого: 964.25", report.Build(Lines()));
        Assert.Equal("Ошибки:\nзаказ пустой", report.Build(new List<OrderLine>()));
    }

    [Fact]
    public void Зависимости_через_конструктор()
    {
        var ctors = typeof(OrderReport).GetConstructors();
        Assert.Single(ctors);
        Assert.Equal(3, ctors[0].GetParameters().Length);
    }
}'''

m.xproblem('srp-report', 'SRP: разделить отчет по заказу', 2,
    'В заготовке класс `OrderReport` делает все сразу: проверяет строки заказа, считает сумму и форматирует текст. '
    'Он работает, но любая правка формата задевает расчет денег. Разнеси обязанности по трем классам, '
    'а `OrderReport` пусть только собирает их вместе (получает через конструктор):\n\n'
    '* `OrderValidator.Validate(IReadOnlyList<OrderLine> lines)` возвращает список ошибок `IReadOnlyList<string>`. '
    'Пустой заказ дает одну ошибку `заказ пустой`. Для каждой строки по порядку (номер с 1) проверяются: пустое название '
    '(`строка N: нет названия`), цена ≤ 0 (`строка N: цена должна быть больше 0`), количество ≤ 0 '
    '(`строка N: количество должно быть больше 0`);\n'
    '* `PriceCalculator.Total(lines)`: сумма цена × количество, при сумме от 1000 скидка 5%, результат округлен до копеек;\n'
    '* `ReportFormatter.Format(lines, total)`: строки `<название> x<кол-во> = <сумма F2>` и последняя `Итого: <total F2>`, через `\\n`;\n'
    '* `OrderReport.Build(lines)`: если есть ошибки, `Ошибки:` и ошибки с новой строки, иначе отчет.\n\n'
    'Логика в заготовке уже правильная, ее надо **перенести**, а не придумать заново.\n\n' + XUNIT_NOTE,
    SRP_TESTS,
    r'''public record OrderLine(string Name, decimal Price, int Qty);

public class OrderValidator
{
    public IReadOnlyList<string> Validate(IReadOnlyList<OrderLine> lines)
    {
        var errors = new List<string>();
        if (lines.Count == 0) errors.Add("заказ пустой");
        for (int i = 0; i < lines.Count; i++)
        {
            var l = lines[i];
            if (string.IsNullOrWhiteSpace(l.Name)) errors.Add($"строка {i + 1}: нет названия");
            if (l.Price <= 0) errors.Add($"строка {i + 1}: цена должна быть больше 0");
            if (l.Qty <= 0) errors.Add($"строка {i + 1}: количество должно быть больше 0");
        }
        return errors;
    }
}

public class PriceCalculator
{
    public decimal Total(IReadOnlyList<OrderLine> lines)
    {
        decimal sum = lines.Sum(l => l.Price * l.Qty);
        if (sum >= 1000m) sum *= 0.95m;
        return Math.Round(sum, 2);
    }
}

public class ReportFormatter
{
    public string Format(IReadOnlyList<OrderLine> lines, decimal total) =>
        string.Join("\n", lines.Select(l => $"{l.Name} x{l.Qty} = {l.Price * l.Qty:F2}")) + $"\nИтого: {total:F2}";
}

public class OrderReport
{
    private readonly OrderValidator _validator;
    private readonly PriceCalculator _calculator;
    private readonly ReportFormatter _formatter;

    public OrderReport(OrderValidator validator, PriceCalculator calculator, ReportFormatter formatter)
    {
        _validator = validator;
        _calculator = calculator;
        _formatter = formatter;
    }

    public string Build(IReadOnlyList<OrderLine> lines)
    {
        var errors = _validator.Validate(lines);
        if (errors.Count > 0) return "Ошибки:\n" + string.Join("\n", errors);
        return _formatter.Format(lines, _calculator.Total(lines));
    }
}''',
    r'''public record OrderLine(string Name, decimal Price, int Qty);

// БЫЛО: один класс делает все. Перенеси куски в OrderValidator, PriceCalculator и ReportFormatter.
public class OrderReport
{
    public OrderReport(OrderValidator validator, PriceCalculator calculator, ReportFormatter formatter)
    {
        // TODO: сохрани зависимости в поля
    }

    public string Build(IReadOnlyList<OrderLine> lines)
    {
        var errors = new List<string>();
        if (lines.Count == 0) errors.Add("заказ пустой");
        for (int i = 0; i < lines.Count; i++)
        {
            var l = lines[i];
            if (string.IsNullOrWhiteSpace(l.Name)) errors.Add($"строка {i + 1}: нет названия");
            if (l.Price <= 0) errors.Add($"строка {i + 1}: цена должна быть больше 0");
            if (l.Qty <= 0) errors.Add($"строка {i + 1}: количество должно быть больше 0");
        }
        if (errors.Count > 0) return "Ошибки:\n" + string.Join("\n", errors);

        decimal sum = lines.Sum(l => l.Price * l.Qty);
        if (sum >= 1000m) sum *= 0.95m;
        decimal total = Math.Round(sum, 2);

        return string.Join("\n", lines.Select(l => $"{l.Name} x{l.Qty} = {l.Price * l.Qty:F2}")) + $"\nИтого: {total:F2}";
    }
}

public class OrderValidator
{
    public IReadOnlyList<string> Validate(IReadOnlyList<OrderLine> lines) => throw new NotImplementedException();
}

public class PriceCalculator
{
    public decimal Total(IReadOnlyList<OrderLine> lines) => throw new NotImplementedException();
}

public class ReportFormatter
{
    public string Format(IReadOnlyList<OrderLine> lines, decimal total) => throw new NotImplementedException();
}''',
    hints=['Начни с переноса: каждый из трех кусков `Build` целиком уходит в свой класс.',
           'Поля для зависимостей принято делать `private readonly`: их задают один раз в конструкторе.',
           'После переноса `Build` должен стать коротким: проверить, посчитать, отформатировать.'])

m.xproblem('ocp-discounts', 'OCP: скидки без switch', 2,
    'Сейчас скидки считаются через `switch` по названию акции, и каждая новая акция это правка `Checkout`. '
    'Переделай по принципу открытости/закрытости:\n\n'
    '* `public interface IDiscountRule { decimal GetDiscount(Cart cart); }`;\n'
    '* `Checkout(IEnumerable<IDiscountRule> rules)` и метод `decimal Total(Cart cart)`: подытог минус сумма всех скидок, '
    'но не меньше 0;\n'
    '* правило `PercentOverThreshold(decimal threshold, decimal percent)`: если подытог ≥ `threshold`, скидка `percent` процентов от подытога;\n'
    '* правило `BuyNGetOneFree(string sku, int n)`: на каждые `n + 1` штук товара `sku` одна бесплатно.\n\n'
    '`Cart` уже есть в заготовке. Тесты проверят и то, что `Checkout` работает с правилом, **которого ты не писал** '
    '(оно объявлено прямо в тестах).\n\n' + XUNIT_NOTE,
    r'''public class OcpTests
{
    static Cart MakeCart()
    {
        var c = new Cart();
        c.Add("milk", 40m, 5);
        c.Add("bread", 20m, 2);
        return c;
    }

    // Правило, которого нет в решении: OCP означает, что Checkout его примет без изменений
    class FixedCoupon : IDiscountRule
    {
        private readonly decimal _amount;
        public FixedCoupon(decimal amount) => _amount = amount;
        public decimal GetDiscount(Cart cart) => _amount;
    }

    [Fact]
    public void Без_правил()
    {
        Assert.Equal(240m, new Checkout(new List<IDiscountRule>()).Total(MakeCart()));
    }

    [Fact]
    public void Процент_от_порога()
    {
        Assert.Equal(216m, new Checkout(new IDiscountRule[] { new PercentOverThreshold(200m, 10m) }).Total(MakeCart()));
        Assert.Equal(240m, new Checkout(new IDiscountRule[] { new PercentOverThreshold(241m, 10m) }).Total(MakeCart()));
    }

    [Fact]
    public void Каждая_n_плюс_1_бесплатно()
    {
        Assert.Equal(200m, new Checkout(new IDiscountRule[] { new BuyNGetOneFree("milk", 2) }).Total(MakeCart()));   // 5 шт: 1 бесплатно
        Assert.Equal(160m, new Checkout(new IDiscountRule[] { new BuyNGetOneFree("milk", 1) }).Total(MakeCart()));   // 2 бесплатно
        Assert.Equal(240m, new Checkout(new IDiscountRule[] { new BuyNGetOneFree("tea", 1) }).Total(MakeCart()));
    }

    [Fact]
    public void Правила_складываются()
    {
        var rules = new IDiscountRule[] { new BuyNGetOneFree("milk", 2), new PercentOverThreshold(200m, 10m) };
        Assert.Equal(176m, new Checkout(rules).Total(MakeCart()));   // 40 + 24
    }

    [Fact]
    public void Новое_правило_без_изменения_Checkout()
    {
        Assert.Equal(190m, new Checkout(new IDiscountRule[] { new FixedCoupon(50m) }).Total(MakeCart()));
    }

    [Fact]
    public void Не_меньше_нуля()
    {
        Assert.Equal(0m, new Checkout(new IDiscountRule[] { new FixedCoupon(1000m) }).Total(MakeCart()));
    }

    [Fact]
    public void IDiscountRule_это_интерфейс()
    {
        Assert.True(typeof(IDiscountRule).IsInterface);
        Assert.True(typeof(IDiscountRule).IsAssignableFrom(typeof(PercentOverThreshold)));
        Assert.True(typeof(IDiscountRule).IsAssignableFrom(typeof(BuyNGetOneFree)));
    }
}''',
    r'''public class Cart
{
    private readonly List<(string Sku, decimal Price, int Qty)> _lines = new();
    public IReadOnlyList<(string Sku, decimal Price, int Qty)> Lines => _lines;
    public void Add(string sku, decimal price, int qty) => _lines.Add((sku, price, qty));
    public decimal Subtotal => _lines.Sum(l => l.Price * l.Qty);
}

public interface IDiscountRule
{
    decimal GetDiscount(Cart cart);
}

public class PercentOverThreshold : IDiscountRule
{
    private readonly decimal _threshold, _percent;
    public PercentOverThreshold(decimal threshold, decimal percent) { _threshold = threshold; _percent = percent; }
    public decimal GetDiscount(Cart cart) => cart.Subtotal >= _threshold ? cart.Subtotal * _percent / 100m : 0m;
}

public class BuyNGetOneFree : IDiscountRule
{
    private readonly string _sku;
    private readonly int _n;
    public BuyNGetOneFree(string sku, int n) { _sku = sku; _n = n; }
    public decimal GetDiscount(Cart cart) =>
        cart.Lines.Where(l => l.Sku == _sku).Sum(l => l.Qty / (_n + 1) * l.Price);
}

public class Checkout
{
    private readonly List<IDiscountRule> _rules;
    public Checkout(IEnumerable<IDiscountRule> rules) => _rules = rules.ToList();
    public decimal Total(Cart cart) => Math.Max(0m, cart.Subtotal - _rules.Sum(r => r.GetDiscount(cart)));
}''',
    r'''public class Cart
{
    private readonly List<(string Sku, decimal Price, int Qty)> _lines = new();
    public IReadOnlyList<(string Sku, decimal Price, int Qty)> Lines => _lines;
    public void Add(string sku, decimal price, int qty) => _lines.Add((sku, price, qty));
    public decimal Subtotal => _lines.Sum(l => l.Price * l.Qty);
}

public interface IDiscountRule
{
    decimal GetDiscount(Cart cart);
}

// БЫЛО: каждая акция это новая ветка switch
public class Checkout
{
    public Checkout(IEnumerable<IDiscountRule> rules) { }

    public decimal Total(Cart cart) => throw new NotImplementedException();

    public decimal TotalOld(Cart cart, string promo)
    {
        switch (promo)
        {
            case "10% от 200": return cart.Subtotal >= 200 ? cart.Subtotal * 0.9m : cart.Subtotal;
            case "молоко 2+1": /* ... */ return cart.Subtotal;
            default: return cart.Subtotal;
        }
    }
}

public class PercentOverThreshold : IDiscountRule
{
    public PercentOverThreshold(decimal threshold, decimal percent) { }
    public decimal GetDiscount(Cart cart) => throw new NotImplementedException();
}

public class BuyNGetOneFree : IDiscountRule
{
    public BuyNGetOneFree(string sku, int n) { }
    public decimal GetDiscount(Cart cart) => throw new NotImplementedException();
}''',
    hints=['Каждое правило считает только **размер своей скидки**. Складывать скидки и вычитать из подытога это работа `Checkout`.',
           'Число бесплатных штук: `qty / (n + 1)` (целочисленное деление).',
           'Старый `TotalOld` после переделки можно удалить.'])

m.xproblem('lsp-shapes', 'LSP: квадрат не прямоугольник', 2,
    'В заготовке `Square` наследуется от изменяемого `Rectangle` и переопределяет сеттеры так, чтобы стороны оставались '
    'равными. Из-за этого код, работающий с `Rectangle`, ломается на квадрате (это нарушение принципа подстановки Лисков).\n\n'
    'Переделай так:\n\n'
    '* `public interface IShape { double Area { get; } }`;\n'
    '* `Rectangle(double width, double height)` **неизменяемый**: свойства `Width` и `Height` только для чтения, '
    'метод `Rectangle WithWidth(double width)` возвращает новый прямоугольник;\n'
    '* `Square(double side)` **не наследуется** от `Rectangle`, реализует `IShape`, свойство `Side` и метод `Square WithSide(double side)`;\n'
    '* `static double Geometry.TotalArea(IEnumerable<IShape> shapes)`.\n\n' + XUNIT_NOTE,
    r'''public class LspTests
{
    [Fact]
    public void Квадрат_не_наследник_прямоугольника()
    {
        Assert.False(typeof(Square).IsSubclassOf(typeof(Rectangle)));
        Assert.True(typeof(IShape).IsAssignableFrom(typeof(Square)));
        Assert.True(typeof(IShape).IsAssignableFrom(typeof(Rectangle)));
    }

    [Fact]
    public void Прямоугольник_неизменяемый()
    {
        Assert.False(typeof(Rectangle).GetProperty("Width")!.SetMethod?.IsPublic ?? false);
        Assert.False(typeof(Rectangle).GetProperty("Height")!.SetMethod?.IsPublic ?? false);
    }

    [Fact]
    public void Растянуть_вдвое_значит_площадь_вдвое()
    {
        var r = new Rectangle(3, 4);
        var wide = r.WithWidth(r.Width * 2);
        Assert.Equal(24, wide.Area, 9);
        Assert.Equal(12, r.Area, 9);
        Assert.Equal(4, wide.Height, 9);
    }

    [Fact]
    public void Квадрат()
    {
        var s = new Square(3);
        Assert.Equal(9, s.Area, 9);
        var big = s.WithSide(5);
        Assert.Equal(25, big.Area, 9);
        Assert.Equal(3, s.Side, 9);
    }

    [Fact]
    public void Общая_площадь()
    {
        var shapes = new IShape[] { new Rectangle(2, 5), new Square(3) };
        Assert.Equal(19, Geometry.TotalArea(shapes), 9);
    }
}''',
    r'''public interface IShape
{
    double Area { get; }
}

public class Rectangle : IShape
{
    public double Width { get; }
    public double Height { get; }
    public Rectangle(double width, double height) { Width = width; Height = height; }
    public double Area => Width * Height;
    public Rectangle WithWidth(double width) => new(width, Height);
}

public class Square : IShape
{
    public double Side { get; }
    public Square(double side) => Side = side;
    public double Area => Side * Side;
    public Square WithSide(double side) => new(side);
}

public static class Geometry
{
    public static double TotalArea(IEnumerable<IShape> shapes) => shapes.Sum(s => s.Area);
}''',
    r'''// БЫЛО: квадрат "является" изменяемым прямоугольником, и это ломает код, который растягивает прямоугольники
public interface IShape
{
    double Area { get; }
}

public class Rectangle : IShape
{
    public Rectangle(double width, double height) { Width = width; Height = height; }
    public virtual double Width { get; set; }
    public virtual double Height { get; set; }
    public double Area => Width * Height;
    public Rectangle WithWidth(double width) => throw new NotImplementedException();
}

public class Square : Rectangle
{
    public Square(double side) : base(side, side) { }
    public override double Width { set { base.Width = value; base.Height = value; } }
    public override double Height { set { base.Width = value; base.Height = value; } }
    public double Side => Width;
    public Square WithSide(double side) => throw new NotImplementedException();
}

public static class Geometry
{
    public static double TotalArea(IEnumerable<IShape> shapes) => throw new NotImplementedException();
}''',
    hints=['Свойство только для чтения: `public double Width { get; }`. Задать его можно только в конструкторе.',
           '"Изменение" неизменяемого объекта это создание нового: `public Rectangle WithWidth(double width) => new(width, Height);`.',
           'Убери у `Square` наследование и `override`, оставь `: IShape`.'])

m.xproblem('isp-devices', 'ISP: разделить толстый интерфейс', 1,
    'Интерфейс `IMachine` требует от каждого устройства уметь печатать, сканировать и отправлять факс. Простой принтер '
    'вынужден бросать `NotSupportedException` в двух методах из трех. Раздели интерфейс:\n\n'
    '* `IPrinter { string Print(string document); }` возвращает `Печать: <document>`;\n'
    '* `IScanner { string Scan(); }` возвращает `Скан: страница N`, где N это номер сканирования этим устройством, с 1;\n'
    '* `IFax { string Fax(string document, string number); }` возвращает `Факс на <number>: <document>`.\n\n'
    '`SimplePrinter` реализует только `IPrinter`, `OfficeCombo` все три. Интерфейс `IMachine` удали. '
    'Еще нужен `static List<string> Office.PrintAll(IEnumerable<IPrinter> printers, string document)`.\n\n' + XUNIT_NOTE,
    r'''public class IspTests
{
    [Fact]
    public void Простой_принтер_только_печатает()
    {
        object p = new SimplePrinter();
        Assert.True(p is IPrinter);
        Assert.False(p is IScanner);
        Assert.False(p is IFax);
        Assert.Equal("Печать: накладная", ((IPrinter)p).Print("накладная"));
    }

    [Fact]
    public void МФУ_умеет_все()
    {
        var c = new OfficeCombo();
        Assert.Equal("Печать: счет", c.Print("счет"));
        Assert.Equal("Факс на 0441234567: акт", c.Fax("акт", "0441234567"));
        Assert.Equal("Скан: страница 1", c.Scan());
        Assert.Equal("Скан: страница 2", c.Scan());
        Assert.Equal("Скан: страница 1", new OfficeCombo().Scan());
    }

    [Fact]
    public void Нет_толстого_интерфейса()
    {
        Assert.Empty(typeof(SimplePrinter).GetInterfaces().Where(i => i.GetMethods().Length > 1));
        Assert.Equal(1, typeof(IPrinter).GetMethods().Length);
        Assert.Equal(1, typeof(IScanner).GetMethods().Length);
        Assert.Equal(1, typeof(IFax).GetMethods().Length);
    }

    [Fact]
    public void Печать_на_всех()
    {
        var all = new IPrinter[] { new SimplePrinter(), new OfficeCombo() };
        Assert.Equal(new[] { "Печать: план", "Печать: план" }, Office.PrintAll(all, "план"));
    }
}''',
    r'''public interface IPrinter { string Print(string document); }
public interface IScanner { string Scan(); }
public interface IFax { string Fax(string document, string number); }

public class SimplePrinter : IPrinter
{
    public string Print(string document) => $"Печать: {document}";
}

public class OfficeCombo : IPrinter, IScanner, IFax
{
    private int _scans;
    public string Print(string document) => $"Печать: {document}";
    public string Scan() => $"Скан: страница {++_scans}";
    public string Fax(string document, string number) => $"Факс на {number}: {document}";
}

public static class Office
{
    public static List<string> PrintAll(IEnumerable<IPrinter> printers, string document) =>
        printers.Select(p => p.Print(document)).ToList();
}''',
    r'''// БЫЛО: один толстый интерфейс на все устройства
public interface IMachine
{
    string Print(string document);
    string Scan();
    string Fax(string document, string number);
}

// TODO: эти интерфейсы должны заменить IMachine
public interface IPrinter { string Print(string document); }
public interface IScanner { string Scan(); }
public interface IFax { string Fax(string document, string number); }

public class SimplePrinter : IMachine
{
    public string Print(string document) => $"Печать: {document}";
    public string Scan() => throw new NotSupportedException();
    public string Fax(string document, string number) => throw new NotSupportedException();
}

public class OfficeCombo : IMachine
{
    public string Print(string document) => throw new NotImplementedException();
    public string Scan() => throw new NotImplementedException();
    public string Fax(string document, string number) => throw new NotImplementedException();
}

public static class Office
{
    public static List<string> PrintAll(IEnumerable<IPrinter> printers, string document) => throw new NotImplementedException();
}''',
    hints=['Метод `Print` из `IMachine` целиком переезжает в `IPrinter`, остальные в свои интерфейсы.',
           'Счетчик сканирований это обычное поле объекта: у каждого `OfficeCombo` свое.'])

DIP_TESTS = r'''public class DipTests
{
    class FakeNotifier : INotifier
    {
        public List<(string To, string Message)> Sent { get; } = new();
        public void Send(string to, string message) => Sent.Add((to, message));
    }

    static (StockService Service, InMemoryStockRepository Repo, FakeNotifier Notifier) Make(int qty, int threshold = 5)
    {
        var repo = new InMemoryStockRepository();
        repo.SetQuantity("A1", qty);
        var notifier = new FakeNotifier();
        return (new StockService(repo, notifier, threshold), repo, notifier);
    }

    [Fact]
    public void Репозиторий_в_памяти()
    {
        var repo = new InMemoryStockRepository();
        Assert.Equal(0, repo.GetQuantity("нет такого"));
        repo.SetQuantity("B2", 7);
        Assert.Equal(7, repo.GetQuantity("B2"));
        Assert.True(repo is IStockRepository);
    }

    [Fact]
    public void Отгрузка_уменьшает_остаток()
    {
        var (service, repo, notifier) = Make(10);
        Assert.True(service.Ship("A1", 4));
        Assert.Equal(6, repo.GetQuantity("A1"));
        Assert.Empty(notifier.Sent);
    }

    [Fact]
    public void Не_хватает_товара()
    {
        var (service, repo, notifier) = Make(3);
        Assert.False(service.Ship("A1", 4));
        Assert.Equal(3, repo.GetQuantity("A1"));
        Assert.Empty(notifier.Sent);
    }

    [Fact]
    public void Уведомление_при_малом_остатке()
    {
        var (service, _, notifier) = Make(10);
        service.Ship("A1", 6);
        var msg = Assert.Single(notifier.Sent);
        Assert.Equal("manager@sklad", msg.To);
        Assert.Equal("Мало товара A1: осталось 4", msg.Message);
    }

    [Fact]
    public void Ровно_порог_не_мало()
    {
        var (service, _, notifier) = Make(10);
        service.Ship("A1", 5);
        Assert.Empty(notifier.Sent);
    }

    [Fact]
    public void Неверное_количество()
    {
        var (service, _, _) = Make(10);
        Assert.Throws<ArgumentOutOfRangeException>(() => service.Ship("A1", 0));
    }

    [Fact]
    public void Зависит_от_интерфейсов()
    {
        var ctor = Assert.Single(typeof(StockService).GetConstructors());
        var types = ctor.GetParameters().Select(p => p.ParameterType).ToList();
        Assert.Contains(typeof(IStockRepository), types);
        Assert.Contains(typeof(INotifier), types);
        Assert.True(typeof(INotifier).IsInterface);
        Assert.True(typeof(IStockRepository).IsInterface);
    }
}'''

m.xproblem('dip-stock', 'DIP: сервис склада с подменяемыми зависимостями', 2,
    'Сервис отгрузки в заготовке сам создает себе хранилище и почту, поэтому его невозможно проверить без настоящих базы '
    'и почты. Переделай по принципу инверсии зависимостей:\n\n'
    '* `IStockRepository` с методами `int GetQuantity(string sku)` и `void SetQuantity(string sku, int qty)`;\n'
    '* `InMemoryStockRepository : IStockRepository` на словаре (неизвестный артикул дает 0);\n'
    '* `INotifier { void Send(string to, string message); }`;\n'
    '* `StockService(IStockRepository repo, INotifier notifier, int lowStockThreshold)` с методом `bool Ship(string sku, int qty)`.\n\n'
    '`Ship`: если `qty <= 0`, бросает `ArgumentOutOfRangeException`. Если товара не хватает, возвращает `false` и ничего не меняет. '
    'Иначе уменьшает остаток, и если остаток стал **меньше** порога, отправляет на `manager@sklad` сообщение '
    '`Мало товара <sku>: осталось <n>`.\n\n' + XUNIT_NOTE,
    DIP_TESTS,
    r'''public interface IStockRepository
{
    int GetQuantity(string sku);
    void SetQuantity(string sku, int qty);
}

public class InMemoryStockRepository : IStockRepository
{
    private readonly Dictionary<string, int> _stock = new();
    public int GetQuantity(string sku) => _stock.GetValueOrDefault(sku);
    public void SetQuantity(string sku, int qty) => _stock[sku] = qty;
}

public interface INotifier
{
    void Send(string to, string message);
}

public class StockService
{
    private readonly IStockRepository _repo;
    private readonly INotifier _notifier;
    private readonly int _threshold;

    public StockService(IStockRepository repo, INotifier notifier, int lowStockThreshold)
    {
        _repo = repo;
        _notifier = notifier;
        _threshold = lowStockThreshold;
    }

    public bool Ship(string sku, int qty)
    {
        if (qty <= 0) throw new ArgumentOutOfRangeException(nameof(qty));
        int have = _repo.GetQuantity(sku);
        if (have < qty) return false;
        int left = have - qty;
        _repo.SetQuantity(sku, left);
        if (left < _threshold) _notifier.Send("manager@sklad", $"Мало товара {sku}: осталось {left}");
        return true;
    }
}''',
    r'''// БЫЛО: сервис сам создает зависимости, подменить их нельзя
public class StockService
{
    private readonly Dictionary<string, int> _stock = new();   // "база данных"
    private readonly SmtpMail _mail = new SmtpMail();          // "настоящая почта"

    public StockService(IStockRepository repo, INotifier notifier, int lowStockThreshold) { }

    public bool Ship(string sku, int qty) => throw new NotImplementedException();
}

public class SmtpMail
{
    public void Send(string to, string message) => throw new Exception("Нет доступа к почтовому серверу");
}

public interface IStockRepository { }
public interface INotifier { }

public class InMemoryStockRepository : IStockRepository
{
    public int GetQuantity(string sku) => throw new NotImplementedException();
    public void SetQuantity(string sku, int qty) => throw new NotImplementedException();
}''',
    hints=['Посмотри в тесты: там `FakeNotifier`, который просто складывает сообщения в список. Именно это и дает DIP.',
           '`Dictionary.GetValueOrDefault(sku)` вернет 0 для неизвестного артикула.',
           'Класс `SmtpMail` после переделки не нужен.'])

# =====================================================================
m = Module(15, 'delegates', 'Делегаты, события, IEnumerable, IDisposable', 'Func и Action, события, yield return, using и освобождение ресурсов')

m.lesson('l1', 'Делегаты: Func, Action и свои', r'''
Представь, что ты оставляешь на складе записку: "когда привезут молоко, позвони вот по этому номеру". Ты передаешь не
сам звонок, а **инструкцию, что сделать потом**. Делегат в C# это переменная, в которой лежит **метод**.

В модуле 10 ты уже передавал лямбды в LINQ: `Where(x => x > 0)`. Там параметр имел тип делегата `Func<int, bool>`.

## Готовые делегаты

| Тип | Что за метод | Пример |
|---|---|---|
| `Action` | без параметров, ничего не возвращает | `Action hello = () => Console.WriteLine("привет");` |
| `Action<T>` | принимает `T`, ничего не возвращает | `Action<string> log = s => Console.WriteLine(s);` |
| `Func<TResult>` | без параметров, возвращает `TResult` | `Func<int> dice = () => Random.Shared.Next(1, 7);` |
| `Func<T, TResult>` | принимает `T`, возвращает `TResult` | `Func<int, int> twice = x => x * 2;` |
| `Func<T1, T2, TResult>` | два параметра | `Func<int, int, int> add = (a, b) => a + b;` |
| `Predicate<T>` | принимает `T`, возвращает `bool` | `Predicate<int> isEven = x => x % 2 == 0;` |

Последний параметр типа у `Func` всегда **результат**. Вызывается делегат как обычный метод:

```csharp
Func<decimal, decimal> withVat = price => price * 1.2m;
Console.WriteLine(withVat(100m));   // 120.0
```

## Метод как значение

В делегат можно положить не только лямбду, но и обычный метод (без скобок, это называется **method group**):

```csharp
Func<string, int> parse = int.Parse;
Action<string> print = Console.WriteLine;
print(parse("42").ToString());

var steps = new List<Func<int, int>> { x => x + 1, Square, x => -x };
int value = 3;
foreach (var step in steps) value = step(value);
Console.WriteLine(value);   // -16

static int Square(int x) => x * x;
```

## Свой тип делегата

Иногда удобно дать делегату имя, чтобы было понятно, что он значит:

```csharp
public delegate string? Rule(Product p);   // правило проверки: вернуть ошибку или null

Rule positivePrice = p => p.Price > 0 ? null : "цена должна быть больше 0";
```

`Rule` это то же самое, что `Func<Product, string?>`, только с говорящим именем.

## Замыкания

Лямбда может использовать переменные снаружи себя. Она **запоминает саму переменную**, а не ее значение
в момент создания. Так можно делать "фабрики" функций:

```csharp
Func<int, bool> MoreThan(int limit) => x => x > limit;   // limit запомнился внутри лямбды

var bigOrders = MoreThan(1000);
Console.WriteLine(bigOrders(1500));   // True
```

## Несколько методов в одном делегате

Делегат может хранить **цепочку** методов: `+=` добавляет, `-=` убирает. При вызове они выполнятся по очереди:

```csharp
Action<string> log = s => Console.WriteLine($"консоль: {s}");
log += s => File.AppendAllText("log.txt", s + "\n");
log("отгрузка A1");   // выполнятся оба
```

На этом построены события, о них следующий урок.

> **Частая ошибка новичка.** Вызывать делегат, в котором ничего нет: `Action a = null; a();` дает
> `NullReferenceException`. Безопасный вызов: `a?.Invoke();`.

## Проверь себя

Какой тип у лямбды `(string s, int n) => s.Length > n`?

<details><summary>Ответ</summary>

`Func<string, int, bool>`: два параметра и результат `bool` последним.

</details>
''', links=[('Microsoft Learn: делегаты', f'{ML}/programming-guide/delegates/'),
            ('METANIT: делегаты', f'{MT}/3.13.php')])

m.lesson('l2', 'События', r'''
Ты подписываешься на рассылку магазина: магазин не знает, кто ты и что ты будешь делать с письмом, он просто
отправляет всем подписчикам. Ты в любой момент можешь отписаться. **Событие (event)** в C# работает так же.

## Объявление и вызов

```csharp
var inventory = new Inventory(threshold: 5);
inventory.LowStock += (sender, e) => Console.WriteLine($"Мало {e.Sku}: {e.Quantity}");   // подписка
inventory.Add("A1", 10);
inventory.Remove("A1", 7);   // Мало A1: 3

public class LowStockEventArgs : EventArgs
{
    public string Sku { get; }
    public int Quantity { get; }
    public LowStockEventArgs(string sku, int quantity) { Sku = sku; Quantity = quantity; }
}

public class Inventory
{
    private readonly Dictionary<string, int> _stock = new();
    private readonly int _threshold;
    public Inventory(int threshold) => _threshold = threshold;

    public event EventHandler<LowStockEventArgs>? LowStock;   // событие

    public void Add(string sku, int qty) => _stock[sku] = _stock.GetValueOrDefault(sku) + qty;

    public bool Remove(string sku, int qty)
    {
        int have = _stock.GetValueOrDefault(sku);
        if (have < qty) return false;
        _stock[sku] = have - qty;
        if (_stock[sku] < _threshold)
            LowStock?.Invoke(this, new LowStockEventArgs(sku, _stock[sku]));   // оповестить подписчиков
        return true;
    }
}
```

## Чем событие отличается от обычного делегата

Слово `event` ограничивает, что можно делать **снаружи** класса:

| Действие | Публичное поле-делегат | Событие (`event`) |
|---|---|---|
| подписаться `+=` и отписаться `-=` | да | да |
| вызвать | да, кто угодно | **только сам класс** |
| перезаписать `= null` и стереть чужие подписки | да | нет |

Поэтому для оповещений всегда используют `event`.

## Соглашения .NET

* тип события `EventHandler` или `EventHandler<TEventArgs>`, где аргументы наследуются от `EventArgs`;
* обработчик получает `sender` (кто вызвал) и `e` (данные события);
* вызов через `?.Invoke(...)`, потому что подписчиков может не быть;
* для простых случаев часто используют и `event Action<T>`.

## Отписка

Отписаться можно только от **того же самого** делегата, поэтому обработчик, от которого планируют отписываться,
сохраняют в переменную или делают методом:

```csharp
EventHandler<LowStockEventArgs> handler = (s, e) => Console.WriteLine(e.Sku);
inventory.LowStock += handler;
inventory.LowStock -= handler;   // работает
inventory.LowStock -= (s, e) => Console.WriteLine(e.Sku);   // ничего не отпишет: это новая лямбда
```

> **Частая ошибка новичка.** Подписаться и забыть отписаться. Пока объект-источник жив, он держит ссылки на всех
> подписчиков, и сборщик мусора не может их удалить. Это классическая утечка памяти в .NET.

## Проверь себя

Почему снаружи класса нельзя написать `inventory.LowStock(...)`, если `LowStock` объявлен как `event`?

<details><summary>Ответ</summary>

Ключевое слово `event` разрешает внешнему коду только подписываться и отписываться (`+=` и `-=`). Вызывать событие
может только класс, который его объявил: так никто посторонний не "соврет" подписчикам.

</details>
''', links=[('Microsoft Learn: события', f'{ML}/programming-guide/events/'),
            ('METANIT: события', f'{MT}/3.14.php')])

m.lesson('l3', 'IEnumerable и yield', r'''
Есть два способа отдать покупателю 1000 коробок. Можно сначала **сложить все на поддон** и выдать поддон целиком
(это `List`). А можно поставить **конвейер**: коробка появляется, только когда покупатель готов ее забрать
(это `IEnumerable` с `yield`). Конвейер не требует места под все сразу и может вообще не заканчиваться.

## Что делает foreach

`foreach` работает с любым объектом, у которого есть `GetEnumerator()`. Под капотом он делает примерно так:

```csharp
IEnumerator<int> e = numbers.GetEnumerator();
while (e.MoveNext())          // перейти к следующему элементу; false, если их больше нет
{
    int x = e.Current;         // текущий элемент
    Console.WriteLine(x);
}
```

`IEnumerable<T>` это "то, по чему можно пройти", а `IEnumerator<T>` это "курсор", который идет по элементам.

## yield return

Писать курсор руками долго. C# умеет делать это сам: метод с `yield return` превращается в генератор.

```csharp
foreach (var x in Evens(10)) Console.Write(x + " ");   // 0 2 4 6 8

static IEnumerable<int> Evens(int limit)
{
    for (int i = 0; i < limit; i += 2)
        yield return i;      // отдать элемент и "заморозиться" до следующего запроса
}
```

`yield break` досрочно завершает последовательность.

## Ленивость (отложенное выполнение)

Код метода с `yield` **не выполняется при вызове**. Он идет ровно настолько, сколько элементов у него попросили.
Поэтому можно писать бесконечные последовательности:

```csharp
foreach (var n in Naturals().Where(x => x % 7 == 0).Take(3))
    Console.WriteLine(n);    // 7 14 21, и программа не зависнет

static IEnumerable<int> Naturals()
{
    int i = 1;
    while (true) yield return i++;
}
```

LINQ устроен так же: `Where`, `Select`, `Take` ленивые, а `ToList`, `Count`, `Sum`, `First` заставляют пройти
последовательность.

## Ловушка: повторный проход

Ленивая последовательность выполняется **каждый раз заново**, когда по ней идут:

```csharp
var query = products.Where(p => SlowCheck(p));   // ничего не выполнилось
int count = query.Count();       // прошли все товары
var first = query.First();       // прошли еще раз
var list = query.ToList();       // и еще раз
```

Если результат нужен несколько раз, сохрани его один раз: `var list = query.ToList();`.

## Проверка аргументов в генераторе

Из-за ленивости проверка аргументов в методе с `yield` сработает только при первом `MoveNext`, а не при вызове.
Чтобы ошибка была сразу, метод делят на два: обычный проверяет аргументы, а внутренний делает `yield`:

```csharp
public static IEnumerable<T> EveryNth<T>(IEnumerable<T> source, int n)
{
    if (n <= 0) throw new ArgumentOutOfRangeException(nameof(n));   // сработает сразу
    return Iterate();

    IEnumerable<T> Iterate()
    {
        int i = 0;
        foreach (var x in source)
            if (i++ % n == 0) yield return x;
    }
}
```

## Своя коллекция в foreach

Чтобы по твоему классу можно было пройти `foreach` и применять LINQ, реализуй `IEnumerable<T>`:

```csharp
public class Shelf : IEnumerable<Product>
{
    private readonly List<Product> _items = new();
    public void Add(Product p) => _items.Add(p);

    public IEnumerator<Product> GetEnumerator()
    {
        foreach (var p in _items) yield return p;
    }

    System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() => GetEnumerator();
}
```

Вторая строчка с `GetEnumerator` нужна для старого необобщенного интерфейса: это **явная реализация** из модуля 14.
Бонус: класс с `Add` и `IEnumerable` поддерживает инициализатор `new Shelf { milk, bread }`.

> **Частая ошибка новичка.** Возвращать из метода `List<T>`, хотя вызывающему нужно только пройти по элементам.
> Принимай и возвращай самый простой подходящий интерфейс: `IEnumerable<T>` или `IReadOnlyList<T>`.

## Проверь себя

Сколько раз выполнится `SlowCheck`, если в `products` 10 товаров и код такой?

```csharp
var q = products.Where(p => SlowCheck(p));
var a = q.Count();
var b = q.Any();
```

<details><summary>Ответ</summary>

`Count` проверит все 10. `Any` пойдет заново и остановится на первом подходящем, то есть от 1 до 10 проверок.
Итого от 11 до 20.

</details>
''', links=[('Microsoft Learn: итераторы', f'{ML}/iterators'),
            ('Microsoft Learn: yield', f'{ML}/language-reference/statements/yield'),
            ('METANIT: итераторы и yield', f'{MT}/4.11.php')])

m.lesson('l4', 'IDisposable и using', r'''
В библиотеке книгу надо **вернуть**, когда дочитал. Если все будут держать книги дома "пока не понадобятся
кому-то еще", полки опустеют. Файлы, сетевые соединения, подключения к базе данных это такие же "книги": их
выдает операционная система, и их надо возвращать явно.

## Почему не хватает сборщика мусора

Сборщик мусора (GC) освобождает **память** объектов, но делает это когда сам решит. А открытый файл или соединение
с базой это ресурс операционной системы, и держать его до прихода GC плохо: файл остается заблокированным,
соединений в пуле не хватает.

Поэтому такие классы реализуют интерфейс `IDisposable` с одним методом `Dispose()`: "я закончил, освободи ресурс".

## using

`using` гарантирует вызов `Dispose()`, даже если внутри случилось исключение:

```csharp
using (var writer = new StreamWriter("report.txt"))
{
    writer.WriteLine("Отчет по складу");
}   // здесь вызовется writer.Dispose(), файл закроется

// короткая форма: Dispose вызовется в конце текущего блока (метода)
using var reader = new StreamReader("report.txt");
Console.WriteLine(reader.ReadLine());
```

Это то же самое, что:

```csharp
var writer = new StreamWriter("report.txt");
try
{
    writer.WriteLine("Отчет по складу");
}
finally
{
    writer.Dispose();
}
```

## Свой IDisposable

Шаблон `using` полезен не только для файлов. Его используют везде, где есть пара действий "начать и обязательно закончить":
транзакция, блокировка, замер времени.

```csharp
public class StockTransaction : IDisposable
{
    private bool _disposed;
    private bool _committed;

    public void Commit()
    {
        ObjectDisposedException.ThrowIf(_disposed, this);   // после Dispose пользоваться нельзя
        _committed = true;
    }

    public void Dispose()
    {
        if (_disposed) return;          // повторный Dispose ничего не делает
        if (!_committed) Rollback();    // не подтвердили: откатываем
        _disposed = true;
    }

    private void Rollback() { /* ... */ }
}
```

Правила хорошего `Dispose`:

* его можно вызывать **несколько раз** без ошибок;
* после него методы объекта бросают `ObjectDisposedException`;
* он не должен бросать исключения сам.

> **Частая ошибка новичка.** Создать `HttpClient`, `SqlConnection` или `FileStream` и не вызвать `Dispose`.
> Программа работает, пока ресурсов хватает, а потом падает на нагрузке. Видишь `IDisposable`, пиши `using`.

## Проверь себя

Вызовется ли `Dispose`, если внутри блока `using` выбросилось исключение?

<details><summary>Ответ</summary>

Да. `using` разворачивается в `try ... finally`, а `finally` выполняется всегда.

</details>
''', links=[('Microsoft Learn: using', f'{ML}/language-reference/statements/using'),
            ('Microsoft Learn: реализация Dispose', 'https://learn.microsoft.com/ru-ru/dotnet/standard/garbage-collection/implementing-dispose'),
            ('METANIT: IDisposable', f'{MT}/8.2.php')])

# ---------------------------------------------------------------- задачи m15

m.xproblem('pipeline', 'Конвейер преобразований', 1,
    'Напиши класс `Pipeline`, который хранит шаги-функции `Func<int, int>` и применяет их по очереди:\n\n'
    '* `Pipeline Add(Func<int, int> step)` добавляет шаг и возвращает **этот же** конвейер, чтобы можно было писать цепочкой;\n'
    '* `int Run(int input)` прогоняет число через все шаги по порядку (без шагов вернет само число);\n'
    '* свойство `int Count` количество шагов.\n\n'
    'Еще нужен статический метод `Funcs.Compose(params Func<int, int>[] steps)`, который возвращает **одну** функцию, '
    'равную всем шагам подряд.\n\n' + XUNIT_NOTE,
    r'''public class PipelineTests
{
    static int Square(int x) => x * x;

    [Fact]
    public void Пустой_конвейер()
    {
        var p = new Pipeline();
        Assert.Equal(0, p.Count);
        Assert.Equal(7, p.Run(7));
    }

    [Fact]
    public void Шаги_по_порядку()
    {
        var p = new Pipeline().Add(x => x + 1).Add(Square).Add(x => -x);
        Assert.Equal(3, p.Count);
        Assert.Equal(-16, p.Run(3));
        Assert.Equal(-1, p.Run(0));
    }

    [Fact]
    public void Add_возвращает_тот_же_объект()
    {
        var p = new Pipeline();
        Assert.Same(p, p.Add(x => x));
    }

    [Fact]
    public void Конвейер_можно_запускать_много_раз()
    {
        var p = new Pipeline().Add(x => x * 10);
        Assert.Equal(10, p.Run(1));
        Assert.Equal(20, p.Run(2));
    }

    [Fact]
    public void Композиция()
    {
        Func<int, int> f = Funcs.Compose(x => x * 2, x => x + 3);
        Assert.Equal(13, f(5));
        Assert.Equal(4, Funcs.Compose()(4));
    }
}''',
    r'''public class Pipeline
{
    private readonly List<Func<int, int>> _steps = new();

    public int Count => _steps.Count;

    public Pipeline Add(Func<int, int> step)
    {
        _steps.Add(step);
        return this;
    }

    public int Run(int input)
    {
        foreach (var step in _steps) input = step(input);
        return input;
    }
}

public static class Funcs
{
    public static Func<int, int> Compose(params Func<int, int>[] steps) => x =>
    {
        foreach (var s in steps) x = s(x);
        return x;
    };
}''',
    r'''public class Pipeline
{
    public int Count => throw new NotImplementedException();
    public Pipeline Add(Func<int, int> step) => throw new NotImplementedException();
    public int Run(int input) => throw new NotImplementedException();
}

public static class Funcs
{
    public static Func<int, int> Compose(params Func<int, int>[] steps) => throw new NotImplementedException();
}''',
    hints=['Храни шаги в `List<Func<int, int>>`, а вызывай как обычный метод: `step(value)`.',
           '`return this;` в конце `Add` позволяет писать `new Pipeline().Add(...).Add(...)`.',
           '`Compose` возвращает лямбду, внутри которой цикл по `steps`: лямбда "запомнит" массив.'])

m.xproblem('validators', 'Правила проверки на делегатах', 2,
    'Объяви свой тип делегата `public delegate string? Rule(Product p);`: правило возвращает текст ошибки или `null`, '
    'если все хорошо. `Product` это `record Product(string Name, decimal Price, int Qty)`.\n\n'
    '* `ProductValidator` с методами `void AddRule(Rule rule)` и `IReadOnlyList<string> Validate(Product p)`: '
    'ошибки всех правил в порядке добавления;\n'
    '* статический класс `Rules` с готовыми правилами: поле или свойство `NameRequired` (`нет названия` для пустого или из пробелов '
    'названия), `PositivePrice` (`цена должна быть больше 0`) и метод-фабрика `Rule MaxQty(int max)` '
    '(`количество больше <max>`).\n\n' + XUNIT_NOTE,
    r'''public class ValidatorTests
{
    [Fact]
    public void Rule_это_делегат()
    {
        Assert.True(typeof(Rule).IsSubclassOf(typeof(Delegate)));
    }

    [Fact]
    public void Без_правил_ошибок_нет()
    {
        Assert.Empty(new ProductValidator().Validate(new Product("", -1m, 0)));
    }

    [Fact]
    public void Готовые_правила()
    {
        var v = new ProductValidator();
        v.AddRule(Rules.NameRequired);
        v.AddRule(Rules.PositivePrice);
        v.AddRule(Rules.MaxQty(100));
        Assert.Empty(v.Validate(new Product("Молоко", 42m, 100)));
        Assert.Equal(new[] { "нет названия", "цена должна быть больше 0", "количество больше 100" },
                     v.Validate(new Product("  ", 0m, 101)));
    }

    [Fact]
    public void Фабрика_запоминает_параметр()
    {
        Rule small = Rules.MaxQty(5), big = Rules.MaxQty(500);
        var p = new Product("Сыр", 10m, 50);
        Assert.Equal("количество больше 5", small(p));
        Assert.Null(big(p));
    }

    [Fact]
    public void Свое_правило_лямбдой()
    {
        var v = new ProductValidator();
        v.AddRule(p => p.Name.StartsWith("Тест") ? "тестовый товар" : null);
        v.AddRule(Rules.PositivePrice);
        Assert.Equal(new[] { "тестовый товар" }, v.Validate(new Product("Тест-1", 5m, 1)));
    }
}''',
    r'''public record Product(string Name, decimal Price, int Qty);

public delegate string? Rule(Product p);

public class ProductValidator
{
    private readonly List<Rule> _rules = new();

    public void AddRule(Rule rule) => _rules.Add(rule);

    public IReadOnlyList<string> Validate(Product p)
    {
        var errors = new List<string>();
        foreach (var rule in _rules)
        {
            var error = rule(p);
            if (error is not null) errors.Add(error);
        }
        return errors;
    }
}

public static class Rules
{
    public static Rule NameRequired { get; } = p => string.IsNullOrWhiteSpace(p.Name) ? "нет названия" : null;
    public static Rule PositivePrice { get; } = p => p.Price > 0 ? null : "цена должна быть больше 0";
    public static Rule MaxQty(int max) => p => p.Qty > max ? $"количество больше {max}" : null;
}''',
    r'''public record Product(string Name, decimal Price, int Qty);

// TODO: объяви делегат Rule

public class ProductValidator
{
    // TODO: AddRule и Validate
}

public static class Rules
{
    // TODO: NameRequired, PositivePrice, MaxQty(int max)
}''',
    hints=['Объявление делегата похоже на сигнатуру метода со словом `delegate`: `public delegate string? Rule(Product p);`.',
           'Готовое правило можно хранить в статическом свойстве: `public static Rule PositivePrice { get; } = p => ...;`.',
           '`MaxQty` возвращает лямбду, которая использует параметр `max`: это замыкание.'])

m.xproblem('low-stock-event', 'Событие "мало товара"', 2,
    'Сделай класс `Inventory(int threshold)` с событием\n\n'
    '```csharp\npublic event EventHandler<LowStockEventArgs>? LowStock;\n```\n\n'
    'и классом аргументов `LowStockEventArgs : EventArgs` со свойствами `Sku` и `Quantity`. Методы:\n\n'
    '* `void Add(string sku, int qty)`;\n'
    '* `bool Remove(string sku, int qty)`: если товара не хватает, вернуть `false` и ничего не менять; иначе уменьшить остаток и, '
    'если он стал меньше порога, вызвать событие (отправитель это сам склад);\n'
    '* `int Quantity(string sku)` (неизвестный артикул дает 0).\n\n'
    'Если подписчиков нет, ничего падать не должно.\n\n' + XUNIT_NOTE,
    r'''public class EventTests
{
    [Fact]
    public void LowStock_это_событие()
    {
        Assert.NotNull(typeof(Inventory).GetEvent("LowStock"));
        Assert.True(typeof(LowStockEventArgs).IsSubclassOf(typeof(EventArgs)));
    }

    [Fact]
    public void Остатки()
    {
        var inv = new Inventory(5);
        inv.Add("A1", 10);
        inv.Add("A1", 2);
        Assert.Equal(12, inv.Quantity("A1"));
        Assert.Equal(0, inv.Quantity("B2"));
        Assert.True(inv.Remove("A1", 2));
        Assert.False(inv.Remove("A1", 11));
        Assert.Equal(10, inv.Quantity("A1"));
    }

    [Fact]
    public void Без_подписчиков_не_падает()
    {
        var inv = new Inventory(5);
        inv.Add("A1", 3);
        Assert.True(inv.Remove("A1", 1));
    }

    [Fact]
    public void Событие_при_малом_остатке()
    {
        var inv = new Inventory(5);
        var got = new List<(object? Sender, string Sku, int Qty)>();
        inv.LowStock += (s, e) => got.Add((s, e.Sku, e.Quantity));
        inv.Add("A1", 10);
        inv.Remove("A1", 5);      // осталось 5: не меньше порога
        Assert.Empty(got);
        inv.Remove("A1", 2);      // осталось 3
        inv.Remove("A1", 1);      // осталось 2
        Assert.Equal(2, got.Count);
        Assert.Same(inv, got[0].Sender);
        Assert.Equal("A1", got[0].Sku);
        Assert.Equal(3, got[0].Qty);
        Assert.Equal(2, got[1].Qty);
    }

    [Fact]
    public void Неудачное_списание_не_вызывает_событие()
    {
        var inv = new Inventory(5);
        int calls = 0;
        inv.LowStock += (s, e) => calls++;
        inv.Add("A1", 2);
        inv.Remove("A1", 3);
        Assert.Equal(0, calls);
    }

    [Fact]
    public void Несколько_подписчиков_и_отписка()
    {
        var inv = new Inventory(10);
        int a = 0, b = 0;
        EventHandler<LowStockEventArgs> ha = (s, e) => a++;
        inv.LowStock += ha;
        inv.LowStock += (s, e) => b++;
        inv.Add("X", 5);
        inv.Remove("X", 1);
        inv.LowStock -= ha;
        inv.Remove("X", 1);
        Assert.Equal(1, a);
        Assert.Equal(2, b);
    }
}''',
    r'''public class LowStockEventArgs : EventArgs
{
    public string Sku { get; }
    public int Quantity { get; }
    public LowStockEventArgs(string sku, int quantity) { Sku = sku; Quantity = quantity; }
}

public class Inventory
{
    private readonly Dictionary<string, int> _stock = new();
    private readonly int _threshold;

    public Inventory(int threshold) => _threshold = threshold;

    public event EventHandler<LowStockEventArgs>? LowStock;

    public void Add(string sku, int qty) => _stock[sku] = Quantity(sku) + qty;

    public int Quantity(string sku) => _stock.GetValueOrDefault(sku);

    public bool Remove(string sku, int qty)
    {
        int have = Quantity(sku);
        if (have < qty) return false;
        _stock[sku] = have - qty;
        if (have - qty < _threshold) LowStock?.Invoke(this, new LowStockEventArgs(sku, have - qty));
        return true;
    }
}''',
    r'''public class LowStockEventArgs
{
    // TODO: наследование от EventArgs, свойства Sku и Quantity
    public string Sku => throw new NotImplementedException();
    public int Quantity => throw new NotImplementedException();
}

public class Inventory
{
    public Inventory(int threshold) { }

    // TODO: событие LowStock

    public void Add(string sku, int qty) => throw new NotImplementedException();
    public bool Remove(string sku, int qty) => throw new NotImplementedException();
    public int Quantity(string sku) => throw new NotImplementedException();
}''',
    hints=['Безопасный вызов события: `LowStock?.Invoke(this, new LowStockEventArgs(sku, left));`.',
           'Вызывай событие только после успешного списания.',
           'Для `Quantity` подойдет `_stock.GetValueOrDefault(sku)`.'])

m.xproblem('countdown', 'Обратный отсчет с событиями', 1,
    'Сделай класс `Countdown(int seconds)` с двумя событиями на готовых делегатах:\n\n'
    '* `public event Action<int>? Tick;` вызывается для каждого оставшегося числа секунд: `seconds`, `seconds - 1`, ..., `1`;\n'
    '* `public event Action? Finished;` вызывается один раз в конце.\n\n'
    'Метод `void Run()` проводит отсчет (без реальных пауз). Если `seconds <= 0`, конструктор бросает `ArgumentOutOfRangeException`.\n\n' + XUNIT_NOTE,
    r'''public class CountdownTests
{
    [Fact]
    public void Тики_и_финиш()
    {
        var c = new Countdown(3);
        var log = new List<string>();
        c.Tick += n => log.Add(n.ToString());
        c.Finished += () => log.Add("старт!");
        c.Run();
        Assert.Equal(new[] { "3", "2", "1", "старт!" }, log);
    }

    [Fact]
    public void Без_подписчиков()
    {
        new Countdown(2).Run();
    }

    [Fact]
    public void Отписка()
    {
        var c = new Countdown(2);
        int ticks = 0;
        Action<int> handler = n => ticks++;
        c.Tick += handler;
        c.Run();
        c.Tick -= handler;
        c.Run();
        Assert.Equal(2, ticks);
    }

    [Fact]
    public void Это_события()
    {
        Assert.NotNull(typeof(Countdown).GetEvent("Tick"));
        Assert.NotNull(typeof(Countdown).GetEvent("Finished"));
    }

    [Fact]
    public void Неверное_число()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => new Countdown(0));
    }
}''',
    r'''public class Countdown
{
    private readonly int _seconds;

    public Countdown(int seconds)
    {
        if (seconds <= 0) throw new ArgumentOutOfRangeException(nameof(seconds));
        _seconds = seconds;
    }

    public event Action<int>? Tick;
    public event Action? Finished;

    public void Run()
    {
        for (int s = _seconds; s >= 1; s--) Tick?.Invoke(s);
        Finished?.Invoke();
    }
}''',
    r'''public class Countdown
{
    public Countdown(int seconds) { }

    // TODO: события Tick и Finished

    public void Run() => throw new NotImplementedException();
}''',
    hints=['Событие на готовом делегате: `public event Action<int>? Tick;`.',
           'Отписка работает, потому что тест убирает **ту же самую** переменную `handler`.'])

m.xproblem('sequences', 'Генераторы на yield', 1,
    'Напиши статический класс `Sequences` с тремя методами на `yield return`:\n\n'
    '* `IEnumerable<int> Range(int start, int count, int step)`: `count` чисел, начиная со `start`, с шагом `step`;\n'
    '* `IEnumerable<long> Fibonacci()`: **бесконечная** последовательность 0, 1, 1, 2, 3, 5, ...;\n'
    '* `IEnumerable<T> EveryNth<T>(IEnumerable<T> source, int n)`: элементы с индексами 0, n, 2n, ...\n\n'
    'Все методы должны быть ленивыми: тесты проверят, что они не читают лишнего.\n\n' + XUNIT_NOTE,
    r'''public class SequencesTests
{
    static IEnumerable<int> CountReads(int[] data, List<int> reads)
    {
        foreach (var x in data) { reads.Add(x); yield return x; }
    }

    [Fact]
    public void Диапазон()
    {
        Assert.Equal(new[] { 5, 8, 11, 14 }, Sequences.Range(5, 4, 3));
        Assert.Equal(new[] { 0, -2 }, Sequences.Range(0, 2, -2));
        Assert.Empty(Sequences.Range(1, 0, 1));
    }

    [Fact]
    public void Фибоначчи_бесконечный()
    {
        Assert.Equal(new long[] { 0, 1, 1, 2, 3, 5, 8, 13, 21, 34 }, Sequences.Fibonacci().Take(10));
        Assert.Equal(12586269025L, Sequences.Fibonacci().Skip(50).First());
    }

    [Fact]
    public void Каждый_n_й()
    {
        Assert.Equal(new[] { "a", "d", "g" }, Sequences.EveryNth(new[] { "a", "b", "c", "d", "e", "f", "g" }, 3));
        Assert.Equal(new[] { 1, 2, 3 }, Sequences.EveryNth(new[] { 1, 2, 3 }, 1));
    }

    [Fact]
    public void Ленивость()
    {
        var reads = new List<int>();
        var q = Sequences.EveryNth(CountReads(new[] { 10, 20, 30, 40, 50 }, reads), 2);
        Assert.Empty(reads);                     // при вызове ничего не прочитано
        Assert.Equal(10, q.First());
        Assert.Equal(new[] { 10 }, reads);      // прочитан ровно один элемент
    }

    [Fact]
    public void Range_тоже_ленивый()
    {
        Assert.Equal(new[] { 0, 1, 2 }, Sequences.Range(0, int.MaxValue, 1).Take(3));
    }
}''',
    r'''public static class Sequences
{
    public static IEnumerable<int> Range(int start, int count, int step)
    {
        for (int i = 0; i < count; i++)
            yield return start + i * step;
    }

    public static IEnumerable<long> Fibonacci()
    {
        long a = 0, b = 1;
        while (true)
        {
            yield return a;
            (a, b) = (b, a + b);
        }
    }

    public static IEnumerable<T> EveryNth<T>(IEnumerable<T> source, int n)
    {
        int i = 0;
        foreach (var x in source)
        {
            if (i % n == 0) yield return x;
            i++;
        }
    }
}''',
    r'''public static class Sequences
{
    public static IEnumerable<int> Range(int start, int count, int step) => throw new NotImplementedException();

    public static IEnumerable<long> Fibonacci() => throw new NotImplementedException();

    public static IEnumerable<T> EveryNth<T>(IEnumerable<T> source, int n) => throw new NotImplementedException();
}''',
    hints=['Бесконечный генератор это `while (true) { yield return ...; }`: он не зависнет, потому что выполняется по запросу.',
           'Обмен двух переменных одной строкой: `(a, b) = (b, a + b);`.',
           'Тест на ленивость упадет, если сначала сделать `source.ToList()`: нельзя читать весь источник заранее.'])

m.xproblem('batch', 'Пачки элементов (свой Chunk)', 2,
    'На склад приходят тысячи строк, а отправлять их в базу надо пачками. Напиши метод-расширение\n\n'
    '```csharp\npublic static IEnumerable<T[]> Batch<T>(this IEnumerable<T> source, int size)\n```\n\n'
    'в статическом классе `BatchExtensions`. Он отдает элементы массивами по `size` штук, последняя пачка может быть меньше. '
    'Метод ленивый (работает даже с бесконечным источником), но неверный `size` (≤ 0) должен вызывать '
    '`ArgumentOutOfRangeException` **сразу при вызове**, а не когда начнут перебирать результат. Готовый `Chunk` не используй.\n\n' + XUNIT_NOTE,
    r'''public class BatchTests
{
    static IEnumerable<int> Endless()
    {
        int i = 0;
        while (true) yield return i++;
    }

    [Fact]
    public void Ровные_пачки()
    {
        var b = new[] { 1, 2, 3, 4, 5, 6 }.Batch(2).ToList();
        Assert.Equal(3, b.Count);
        Assert.Equal(new[] { 5, 6 }, b[2]);
    }

    [Fact]
    public void Последняя_пачка_меньше()
    {
        var b = new[] { "a", "b", "c", "d", "e" }.Batch(3).ToList();
        Assert.Equal(new[] { "a", "b", "c" }, b[0]);
        Assert.Equal(new[] { "d", "e" }, b[1]);
    }

    [Fact]
    public void Пустой_источник()
    {
        Assert.Empty(new int[0].Batch(4));
    }

    [Fact]
    public void Бесконечный_источник()
    {
        var b = Endless().Batch(3).Skip(2).First();
        Assert.Equal(new[] { 6, 7, 8 }, b);
    }

    [Fact]
    public void Ошибка_сразу()
    {
        var source = new[] { 1, 2, 3 };
        Assert.Throws<ArgumentOutOfRangeException>(() => source.Batch(0));
        Assert.Throws<ArgumentOutOfRangeException>(() => source.Batch(-5));
    }

    [Fact]
    public void Пачки_независимые()
    {
        var b = Enumerable.Range(1, 4).Batch(2).ToList();
        b[0][0] = 100;
        Assert.Equal(3, b[1][0]);
    }
}''',
    r'''public static class BatchExtensions
{
    public static IEnumerable<T[]> Batch<T>(this IEnumerable<T> source, int size)
    {
        if (size <= 0) throw new ArgumentOutOfRangeException(nameof(size));
        return Iterate();

        IEnumerable<T[]> Iterate()
        {
            var bucket = new List<T>(size);
            foreach (var item in source)
            {
                bucket.Add(item);
                if (bucket.Count == size)
                {
                    yield return bucket.ToArray();
                    bucket.Clear();
                }
            }
            if (bucket.Count > 0) yield return bucket.ToArray();
        }
    }
}''',
    r'''public static class BatchExtensions
{
    public static IEnumerable<T[]> Batch<T>(this IEnumerable<T> source, int size)
    {
        throw new NotImplementedException();
    }
}''',
    hints=['Метод-расширение: статический метод в статическом классе, первый параметр со словом `this`.',
           'Чтобы ошибка была сразу, а перебор ленивый, раздели метод: проверка снаружи, `yield` во внутренней локальной функции.',
           'Каждую пачку отдавай новым массивом (`ToArray()`), иначе все пачки окажутся одним и тем же объектом.'])

m.xproblem('shelf', 'Своя коллекция в foreach', 1,
    'Сделай класс `Shelf`, по которому можно пройти `foreach` и применять LINQ: он реализует `IEnumerable<Product>`. '
    '`Product` это `record Product(string Name, decimal Price)`.\n\n'
    '* `void Add(Product p)` и свойство `int Count`;\n'
    '* перебор отдает товары в порядке добавления;\n'
    '* `IEnumerable<Product> CheaperThan(decimal price)`: ленивый перебор товаров дешевле `price` (через `yield`).\n\n'
    'Если все сделано правильно, заработает и инициализатор коллекции `new Shelf { a, b }`.\n\n' + XUNIT_NOTE,
    r'''public class ShelfTests
{
    static readonly Product Milk = new("Молоко", 42m), Bread = new("Хлеб", 20m), Cheese = new("Сыр", 310m);

    [Fact]
    public void Реализует_IEnumerable()
    {
        Assert.True(typeof(IEnumerable<Product>).IsAssignableFrom(typeof(Shelf)));
    }

    [Fact]
    public void Foreach_в_порядке_добавления()
    {
        var shelf = new Shelf();
        shelf.Add(Milk);
        shelf.Add(Bread);
        var names = new List<string>();
        foreach (var p in shelf) names.Add(p.Name);
        Assert.Equal(new[] { "Молоко", "Хлеб" }, names);
        Assert.Equal(2, shelf.Count);
    }

    [Fact]
    public void Инициализатор_и_LINQ()
    {
        var shelf = new Shelf { Milk, Bread, Cheese };
        Assert.Equal(372m, shelf.Sum(p => p.Price));
        Assert.Equal("Сыр", shelf.OrderByDescending(p => p.Price).First().Name);
    }

    [Fact]
    public void Дешевле()
    {
        var shelf = new Shelf { Milk, Bread, Cheese };
        Assert.Equal(new[] { Milk, Bread }, shelf.CheaperThan(100m));
        Assert.Empty(shelf.CheaperThan(10m));
    }

    [Fact]
    public void Пустая_полка()
    {
        Assert.Empty(new Shelf());
    }
}''',
    r'''using System.Collections;

public record Product(string Name, decimal Price);

public class Shelf : IEnumerable<Product>
{
    private readonly List<Product> _items = new();

    public int Count => _items.Count;

    public void Add(Product p) => _items.Add(p);

    public IEnumerable<Product> CheaperThan(decimal price)
    {
        foreach (var p in _items)
            if (p.Price < price) yield return p;
    }

    public IEnumerator<Product> GetEnumerator()
    {
        foreach (var p in _items) yield return p;
    }

    IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
}''',
    r'''using System.Collections;

public record Product(string Name, decimal Price);

public class Shelf   // TODO: : IEnumerable<Product>
{
    public int Count => throw new NotImplementedException();
    public void Add(Product p) => throw new NotImplementedException();
    public IEnumerable<Product> CheaperThan(decimal price) => throw new NotImplementedException();
}''',
    hints=['Нужны два `GetEnumerator`: обобщенный публичный и явная реализация необобщенного `IEnumerable.GetEnumerator()`.',
           'Внутри `GetEnumerator` достаточно `foreach (var p in _items) yield return p;`.'])

m.xproblem('stock-transaction', 'Транзакция склада через using', 2,
    'Изменения остатков должны применяться **все вместе или никак**. Сделай:\n\n'
    '* класс `Stock` с методами `int Quantity(string sku)`, `void Set(string sku, int qty)` и `StockTransaction Begin()`;\n'
    '* класс `StockTransaction : IDisposable` с методами `void Change(string sku, int delta)` и `void Commit()`.\n\n'
    'Правила:\n\n'
    '* `Change` только запоминает изменение, на складе ничего не меняется до `Commit`;\n'
    '* `Commit` применяет все изменения. Если хоть один остаток стал бы отрицательным, бросает `InvalidOperationException` '
    'и **ничего не применяет**. Повторный `Commit` тоже дает `InvalidOperationException`;\n'
    '* `Dispose` без `Commit` просто отбрасывает изменения. `Dispose` можно вызывать много раз;\n'
    '* после `Dispose` методы `Change` и `Commit` бросают `ObjectDisposedException`.\n\n' + XUNIT_NOTE,
    r'''public class TransactionTests
{
    static Stock Make()
    {
        var s = new Stock();
        s.Set("A1", 10);
        s.Set("B2", 3);
        return s;
    }

    [Fact]
    public void Это_IDisposable()
    {
        Assert.True(typeof(IDisposable).IsAssignableFrom(typeof(StockTransaction)));
    }

    [Fact]
    public void Применяется_только_после_Commit()
    {
        var stock = Make();
        using (var tx = stock.Begin())
        {
            tx.Change("A1", -4);
            tx.Change("C3", 7);
            Assert.Equal(10, stock.Quantity("A1"));
            tx.Commit();
        }
        Assert.Equal(6, stock.Quantity("A1"));
        Assert.Equal(7, stock.Quantity("C3"));
    }

    [Fact]
    public void Без_Commit_откат()
    {
        var stock = Make();
        using (var tx = stock.Begin())
        {
            tx.Change("A1", -4);
        }
        Assert.Equal(10, stock.Quantity("A1"));
    }

    [Fact]
    public void Все_или_ничего()
    {
        var stock = Make();
        var tx = stock.Begin();
        tx.Change("A1", -5);
        tx.Change("B2", -4);
        Assert.Throws<InvalidOperationException>(() => tx.Commit());
        Assert.Equal(10, stock.Quantity("A1"));
        Assert.Equal(3, stock.Quantity("B2"));
    }

    [Fact]
    public void Несколько_изменений_одного_товара()
    {
        var stock = Make();
        var tx = stock.Begin();
        tx.Change("B2", -3);
        tx.Change("B2", 5);
        tx.Commit();
        Assert.Equal(5, stock.Quantity("B2"));
    }

    [Fact]
    public void Повторный_Commit()
    {
        var tx = Make().Begin();
        tx.Commit();
        Assert.Throws<InvalidOperationException>(() => tx.Commit());
    }

    [Fact]
    public void После_Dispose_нельзя()
    {
        var tx = Make().Begin();
        tx.Dispose();
        tx.Dispose();
        Assert.Throws<ObjectDisposedException>(() => tx.Change("A1", 1));
        Assert.Throws<ObjectDisposedException>(() => tx.Commit());
    }
}''',
    r'''public class Stock
{
    private readonly Dictionary<string, int> _qty = new();
    public int Quantity(string sku) => _qty.GetValueOrDefault(sku);
    public void Set(string sku, int qty) => _qty[sku] = qty;
    public StockTransaction Begin() => new StockTransaction(this);
}

public class StockTransaction : IDisposable
{
    private readonly Stock _stock;
    private readonly Dictionary<string, int> _changes = new();
    private bool _committed, _disposed;

    public StockTransaction(Stock stock) => _stock = stock;

    public void Change(string sku, int delta)
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
        _changes[sku] = _changes.GetValueOrDefault(sku) + delta;
    }

    public void Commit()
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
        if (_committed) throw new InvalidOperationException("Транзакция уже подтверждена");
        foreach (var (sku, delta) in _changes)
            if (_stock.Quantity(sku) + delta < 0)
                throw new InvalidOperationException($"Остаток {sku} станет отрицательным");
        foreach (var (sku, delta) in _changes)
            _stock.Set(sku, _stock.Quantity(sku) + delta);
        _committed = true;
    }

    public void Dispose()
    {
        if (_disposed) return;
        _changes.Clear();
        _disposed = true;
    }
}''',
    r'''public class Stock
{
    public int Quantity(string sku) => throw new NotImplementedException();
    public void Set(string sku, int qty) => throw new NotImplementedException();
    public StockTransaction Begin() => throw new NotImplementedException();
}

public class StockTransaction   // TODO: : IDisposable
{
    public void Change(string sku, int delta) => throw new NotImplementedException();
    public void Commit() => throw new NotImplementedException();
}''',
    hints=['Изменения удобно копить в словаре `sku -> суммарная дельта`.',
           'Сначала проверь **все** изменения, и только если проблем нет, применяй. Так получится "все или ничего".',
           '`ObjectDisposedException.ThrowIf(_disposed, this);` одной строкой проверяет, не закрыт ли объект.'])

m.xproblem('connection-pool', 'Пул соединений', 2,
    'Склад ходит в базу данных через ограниченное число соединений. Сделай:\n\n'
    '* `ConnectionPool(int maxConnections)` со свойством `int OpenCount` и методом `Connection Open()`. '
    'Если открыто уже `maxConnections`, `Open` бросает `InvalidOperationException`;\n'
    '* `Connection : IDisposable` с методом `string Send(string query)`, который возвращает `#<номер>: <query>` '
    '(номер соединения в пуле: 1, 2, 3, ... по порядку открытия);\n'
    '* `Dispose` возвращает соединение в пул (уменьшает `OpenCount`) **ровно один раз**, сколько бы его ни вызывали. '
    'После `Dispose` метод `Send` бросает `ObjectDisposedException`.\n\n' + XUNIT_NOTE,
    r'''public class PoolTests
{
    [Fact]
    public void Открытие_и_закрытие()
    {
        var pool = new ConnectionPool(2);
        using (var c = pool.Open())
        {
            Assert.Equal(1, pool.OpenCount);
            Assert.Equal("#1: SELECT 1", c.Send("SELECT 1"));
        }
        Assert.Equal(0, pool.OpenCount);
    }

    [Fact]
    public void Лимит()
    {
        var pool = new ConnectionPool(2);
        var a = pool.Open();
        var b = pool.Open();
        Assert.Equal("#2: x", b.Send("x"));
        Assert.Throws<InvalidOperationException>(() => pool.Open());
        a.Dispose();
        using var c = pool.Open();
        Assert.Equal("#3: y", c.Send("y"));
    }

    [Fact]
    public void Двойной_Dispose()
    {
        var pool = new ConnectionPool(3);
        var a = pool.Open();
        pool.Open();
        a.Dispose();
        a.Dispose();
        Assert.Equal(1, pool.OpenCount);
    }

    [Fact]
    public void После_Dispose_нельзя()
    {
        var pool = new ConnectionPool(1);
        var a = pool.Open();
        a.Dispose();
        Assert.Throws<ObjectDisposedException>(() => a.Send("q"));
    }

    [Fact]
    public void Using_и_исключение()
    {
        var pool = new ConnectionPool(1);
        try
        {
            using var c = pool.Open();
            throw new Exception("сбой");
        }
        catch (Exception) { }
        Assert.Equal(0, pool.OpenCount);
    }
}''',
    r'''public class ConnectionPool
{
    private readonly int _max;
    private int _nextId;

    public ConnectionPool(int maxConnections) => _max = maxConnections;

    public int OpenCount { get; private set; }

    public Connection Open()
    {
        if (OpenCount >= _max) throw new InvalidOperationException("Нет свободных соединений");
        OpenCount++;
        return new Connection(this, ++_nextId);
    }

    internal void Release() => OpenCount--;
}

public class Connection : IDisposable
{
    private readonly ConnectionPool _pool;
    private readonly int _id;
    private bool _disposed;

    internal Connection(ConnectionPool pool, int id) { _pool = pool; _id = id; }

    public string Send(string query)
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
        return $"#{_id}: {query}";
    }

    public void Dispose()
    {
        if (_disposed) return;
        _disposed = true;
        _pool.Release();
    }
}''',
    r'''public class ConnectionPool
{
    public ConnectionPool(int maxConnections) { }
    public int OpenCount => throw new NotImplementedException();
    public Connection Open() => throw new NotImplementedException();
}

public class Connection   // TODO: : IDisposable
{
    public string Send(string query) => throw new NotImplementedException();
}''',
    hints=['Соединение должно знать свой пул, чтобы в `Dispose` вернуть себя: передай пул в конструктор соединения.',
           'Флаг `_disposed` защищает от двойного уменьшения счетчика.',
           'Модификатор `internal` делает конструктор доступным внутри проекта, но не снаружи библиотеки.'])
