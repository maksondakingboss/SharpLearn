# Код, который открывается в редакторе рядом с уроком, если первый пример урока не запускается сам по себе.
STARTERS = {}

STARTERS['m13-l1'] = r'''var shelf = new Shelf<string>(capacity: 2);
Console.WriteLine(shelf.Put("молоко"));
Console.WriteLine(shelf.Put("хлеб"));
Console.WriteLine(shelf.Put("сыр"));      // False: полка полна
Console.WriteLine(shelf.Take(0));

Console.WriteLine(First(new[] { 3, 1, 2 }));     // T = int
Console.WriteLine(First(new[] { "a", "b" }));    // T = string

static T First<T>(T[] items) => items[0];

public class Shelf<T>
{
    private readonly List<T> _items = new();
    private readonly int _capacity;

    public Shelf(int capacity) => _capacity = capacity;

    public bool Put(T item)
    {
        if (_items.Count >= _capacity) return false;
        _items.Add(item);
        return true;
    }

    public T Take(int index) => _items[index];
}
'''

STARTERS['m14-l1'] = r'''var deliveries = new List<Delivery> { new Courier(), new Post() };
foreach (var d in deliveries)
    Console.WriteLine($"{d.GetType().Name}: {d.Cost(3)}");

object[] items = { new Milk(42m, 1.0), "просто строка", new Milk(30m, 0.5) };
double weight = 0;
foreach (var item in items)
    if (item is IWeighted w) weight += w.WeightKg;
Console.WriteLine($"Общий вес: {weight} кг");

public abstract class Delivery
{
    public decimal Cost(double weightKg) => Math.Max(MinCost, BaseCost(weightKg));
    protected abstract decimal BaseCost(double weightKg);
    protected virtual decimal MinCost => 0m;
}

public class Courier : Delivery
{
    protected override decimal BaseCost(double kg) => 80m + 10m * (decimal)kg;
}

public class Post : Delivery
{
    protected override decimal BaseCost(double kg) => 30m + 5m * (decimal)kg;
    protected override decimal MinCost => 50m;
}

public interface IWeighted { double WeightKg { get; } }

public class Milk : IWeighted
{
    public decimal Price { get; }
    public double WeightKg { get; }
    public Milk(decimal price, double weightKg) { Price = price; WeightKg = weightKg; }
}
'''

STARTERS['m14-l2'] = r'''var cart = new Cart();
cart.Add("milk", 40m, 5);
cart.Add("bread", 20m, 2);

var checkout = new Checkout(new IDiscountRule[] { new PercentOverThreshold(200m, 10m) });
Console.WriteLine(checkout.Total(cart));   // 216

// Новая акция это новый класс, Checkout не меняется
var withCoupon = new Checkout(new IDiscountRule[] { new PercentOverThreshold(200m, 10m), new FixedCoupon(50m) });
Console.WriteLine(withCoupon.Total(cart)); // 166

public class Cart
{
    private readonly List<(string Sku, decimal Price, int Qty)> _lines = new();
    public void Add(string sku, decimal price, int qty) => _lines.Add((sku, price, qty));
    public decimal Subtotal => _lines.Sum(l => l.Price * l.Qty);
}

public interface IDiscountRule { decimal GetDiscount(Cart cart); }

public class PercentOverThreshold : IDiscountRule
{
    private readonly decimal _threshold, _percent;
    public PercentOverThreshold(decimal threshold, decimal percent) { _threshold = threshold; _percent = percent; }
    public decimal GetDiscount(Cart cart) => cart.Subtotal >= _threshold ? cart.Subtotal * _percent / 100m : 0m;
}

public class FixedCoupon : IDiscountRule
{
    private readonly decimal _amount;
    public FixedCoupon(decimal amount) => _amount = amount;
    public decimal GetDiscount(Cart cart) => _amount;
}

public class Checkout
{
    private readonly List<IDiscountRule> _rules;
    public Checkout(IEnumerable<IDiscountRule> rules) => _rules = rules.ToList();
    public decimal Total(Cart cart) => Math.Max(0m, cart.Subtotal - _rules.Sum(r => r.GetDiscount(cart)));
}
'''

STARTERS['m14-l3'] = r'''var repo = new InMemoryStockRepository();
repo.SetQuantity("A1", 10);
var service = new StockService(repo, new ConsoleNotifier(), lowStockThreshold: 5);

Console.WriteLine(service.Ship("A1", 7));     // True, и придет уведомление
Console.WriteLine(repo.GetQuantity("A1"));    // 3

public interface IStockRepository
{
    int GetQuantity(string sku);
    void SetQuantity(string sku, int qty);
}

public interface INotifier { void Send(string to, string message); }

public class InMemoryStockRepository : IStockRepository
{
    private readonly Dictionary<string, int> _stock = new();
    public int GetQuantity(string sku) => _stock.GetValueOrDefault(sku);
    public void SetQuantity(string sku, int qty) => _stock[sku] = qty;
}

public class ConsoleNotifier : INotifier
{
    public void Send(string to, string message) => Console.WriteLine($"[письмо для {to}] {message}");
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
        int left = _repo.GetQuantity(sku) - qty;
        if (left < 0) return false;
        _repo.SetQuantity(sku, left);
        if (left < _threshold) _notifier.Send("manager@sklad", $"Мало товара {sku}: осталось {left}");
        return true;
    }
}
'''

STARTERS['m15-l3'] = r'''foreach (var x in Evens(10)) Console.Write(x + " ");
Console.WriteLine();

// Бесконечная последовательность не зависает: элементы считаются по запросу
foreach (var n in Naturals().Where(x => x % 7 == 0).Take(3))
    Console.WriteLine(n);

static IEnumerable<int> Evens(int limit)
{
    for (int i = 0; i < limit; i += 2)
    {
        Console.Write("[считаю] ");
        yield return i;
    }
}

static IEnumerable<int> Naturals()
{
    int i = 1;
    while (true) yield return i++;
}
'''

STARTERS['m16-l2'] = r'''var items = new List<(decimal Price, int Qty)> { (100m, 2), (50m, 1) };

var calc = new PriceCalculator(new RegularPricing());
Console.WriteLine(calc.Calculate(items));        // 250
calc.SetStrategy(new BlackFridayPricing());
Console.WriteLine(calc.Calculate(items));        // 175.0

public interface IPricingStrategy { decimal Apply(decimal subtotal); }

public class RegularPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal) => subtotal;
}

public class BlackFridayPricing : IPricingStrategy
{
    public decimal Apply(decimal subtotal) => subtotal * 0.7m;
}

public class PriceCalculator
{
    private IPricingStrategy _strategy;
    public PriceCalculator(IPricingStrategy strategy) => _strategy = strategy;
    public void SetStrategy(IPricingStrategy strategy) => _strategy = strategy;
    public decimal Calculate(IEnumerable<(decimal Price, int Qty)> items) => _strategy.Apply(items.Sum(i => i.Price * i.Qty));
}
'''

STARTERS['m17-l1'] = r'''var checker = new StockChecker(new FakeApi());
Console.WriteLine("Запрос ушел...");
Console.WriteLine(await checker.DescribeAsync("A1"));
Console.WriteLine(await checker.DescribeAsync("B2"));

public interface IStockApi { Task<int> GetStockAsync(string sku); }

public class FakeApi : IStockApi
{
    public async Task<int> GetStockAsync(string sku)
    {
        await Task.Delay(300);                 // имитация сетевого запроса
        return sku == "A1" ? 5 : 0;
    }
}

public class StockChecker
{
    private readonly IStockApi _api;
    public StockChecker(IStockApi api) => _api = api;

    public async Task<string> DescribeAsync(string sku)
    {
        int qty = await _api.GetStockAsync(sku);
        return qty > 0 ? $"{sku}: {qty} шт." : $"{sku}: нет в наличии";
    }
}
'''

STARTERS['m17-l2'] = r'''using System.Diagnostics;

string[] skus = { "A1", "B2", "C3", "D4", "E5" };

var sw = Stopwatch.StartNew();
int total = 0;
foreach (var sku in skus) total += await GetStockAsync(sku);       // по очереди
Console.WriteLine($"По очереди: {total} за {sw.ElapsedMilliseconds} мс");

sw.Restart();
int[] all = await Task.WhenAll(skus.Select(GetStockAsync));         // одновременно
Console.WriteLine($"Одновременно: {all.Sum()} за {sw.ElapsedMilliseconds} мс");

using var cts = new CancellationTokenSource(TimeSpan.FromMilliseconds(250));
try
{
    await Task.Delay(1000, cts.Token);
}
catch (OperationCanceledException)
{
    Console.WriteLine("Отменено по таймауту");
}

static async Task<int> GetStockAsync(string sku)
{
    await Task.Delay(200);
    return sku.Length;
}
'''

STARTERS['m17-l3'] = r'''// Ошибка из async Task ловится обычным try/catch вокруг await
try
{
    await SaveAsync("bad");
}
catch (InvalidOperationException ex)
{
    Console.WriteLine($"Поймали: {ex.Message}");
}

// Забытый await: работа ушла "в фон", и следующая строка выполнится раньше
var task = SaveAsync("A1");
Console.WriteLine("Эта строка напечатается до сохранения");
await task;

static async Task SaveAsync(string sku)
{
    await Task.Delay(100);
    if (sku == "bad") throw new InvalidOperationException("не удалось сохранить");
    Console.WriteLine($"Сохранено: {sku}");
}
'''
