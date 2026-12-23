from framework import *
from decimal import Decimal
from fractions import Fraction
import math, random

ML = 'https://learn.microsoft.com/ru-ru/dotnet/csharp'
MT = 'https://metanit.com/sharp/tutorial'
R12 = random.Random(1212)

# =====================================================================
m = Module(12, 'types', 'Типы глубже: value и reference', 'Значимые и ссылочные типы, struct, record, null и nullable')

m.lesson('l1', 'Значимые и ссылочные типы', r'''
Представь два способа поделиться документом с коллегой. Можно **распечатать копию** и отдать ее: коллега чиркает
на своем листе, а твой остается чистым. А можно **дать ссылку на Google Doc**: вы оба смотрите на один и тот же
документ, и правки коллеги сразу видны тебе.

В C# так же устроены два вида типов:

| | Значимые типы (value types) | Ссылочные типы (reference types) |
|---|---|---|
| Что лежит в переменной | само значение | ссылка (адрес) на объект |
| Присваивание `b = a` | копирует значение | копирует ссылку, объект один |
| Примеры | `int`, `double`, `bool`, `char`, `decimal`, `DateTime`, любой `struct`, `enum` | `string`, массивы, `List<T>`, любой `class`, `record` |
| Может быть `null` | нет (только `int?`) | да |

```csharp
int a = 5;
int b = a;      // копия значения
b = 7;
Console.WriteLine(a);   // 5: a не изменилась

var x = new Box { Value = 5 };
var y = x;      // копия ССЫЛКИ, объект тот же
y.Value = 7;
Console.WriteLine(x.Value);   // 7: x и y смотрят на один объект

class Box { public int Value; }
```

Если заменить `class Box` на `struct Box`, вторая часть напечатает `5`: `y` станет отдельной копией.

## Стек и куча (упрощенно)

Обычно говорят так: значимые типы живут "на стеке", ссылочные "в куче". Это упрощение, но оно помогает:

* **стек** это быстрая память для локальных переменных метода, она освобождается сама, когда метод заканчивается;
* **куча** это память для объектов, созданных через `new`; ее чистит **сборщик мусора (GC)**, когда на объект не осталось ссылок.

Важно понимать не "где лежит", а **что копируется при присваивании и при передаче в метод**.

> **На собеседовании** почти всегда спрашивают: "Чем отличаются value и reference типы?". Хороший ответ:
> value тип хранит данные сам и копируется целиком, reference тип хранит ссылку, и при копировании
> две переменные указывают на один объект. Потом пример с `struct` и `class`.

## Передача в метод

По умолчанию в метод передается **копия того, что лежит в переменной**. Для `int` это копия числа,
для объекта это копия ссылки. Поэтому метод может **поменять поля объекта**, но не может **заменить сам объект** у вызывающего:

```csharp
var list = new List<int> { 1, 2 };
AddThree(list);
Console.WriteLine(list.Count);   // 3: метод поменял тот же объект

Replace(list);
Console.WriteLine(list.Count);   // все еще 3: Replace заменил только свою копию ссылки

void AddThree(List<int> l) => l.Add(3);
void Replace(List<int> l) => l = new List<int>();
```

Чтобы метод мог заменить саму переменную, используют `ref`; чтобы вернуть через параметр еще одно значение, `out`:

```csharp
int n = 1;
Twice(ref n);                 // n станет 2
bool ok = int.TryParse("42", out int value);   // out: метод обязан записать value

void Twice(ref int x) => x *= 2;
```

## string особенный

`string` ссылочный тип, но **неизменяемый (immutable)**: любая "правка" создает новую строку. Поэтому строки
ведут себя почти как значения:

```csharp
string s1 = "кот";
string s2 = s1;
s2 += "ик";              // создалась новая строка, s1 не изменилась
Console.WriteLine(s1);  // кот
```

Еще `==` для строк сравнивает **содержимое**, а не ссылки.

## Упаковка (boxing)

Когда значимый тип кладут в переменную типа `object` (или интерфейса), он **упаковывается**: создается объект в куче
с копией значения. Обратно его достают **распаковкой**:

```csharp
int n = 5;
object o = n;        // boxing: копия 5 уехала в кучу
int m = (int)o;      // unboxing
```

Упаковка стоит памяти и времени, поэтому старые коллекции вроде `ArrayList` (хранят `object`) медленнее, чем `List<int>`.

> **Частая ошибка новичка.** Думать, что `var copy = list;` делает копию списка. Нет, это вторая ссылка на тот же список.
> Копия делается явно: `var copy = new List<int>(list);` или `list.ToList()`.

## Проверь себя

Что напечатает код, если `Point` это `struct`? А если `class`?

```csharp
var p = new Point { X = 1 };
var q = p;
q.X = 10;
Console.WriteLine(p.X);
```

<details><summary>Ответ</summary>

Для `struct` напечатает `1` (q это копия), для `class` напечатает `10` (одна и та же точка).

</details>
''', links=[('Microsoft Learn: типы значений', f'{ML}/language-reference/builtin-types/value-types'),
            ('Microsoft Learn: ссылочные типы', f'{ML}/language-reference/keywords/reference-types'),
            ('METANIT: типы значений и ссылочные типы', f'{MT}/2.16.php')])

m.lesson('l2', 'struct и record', r'''
## struct: маленькое значение

`struct` похож на класс, но это **значимый тип**: копируется целиком. Подходит для маленьких "значений" без
собственной личности: точка, цвет, деньги, координаты ячейки на складе.

```csharp
var a = new Cell(3, 5);
var b = a;            // полная копия
b = new Cell(1, 1);    // b теперь другая ячейка
Console.WriteLine(a);  // 3-5: a не изменилась

public readonly struct Cell
{
    public int Row { get; }
    public int Shelf { get; }
    public Cell(int row, int shelf) { Row = row; Shelf = shelf; }
    public override string ToString() => $"{Row}-{Shelf}";
}
```

Правила хорошего тона для `struct`:

* делай его **маленьким** (несколько полей) и **неизменяемым** (`readonly struct`);
* не наследуется и не может быть базой для других типов, но **может реализовывать интерфейсы**;
* поля по умолчанию нули: `default(Cell)` это `0-0`.

> **Ловушка.** Изменяемый struct в коллекции: `list[0].X = 5;` не скомпилируется, потому что `list[0]` возвращает
> **копию**. Для `Dictionary` с struct-значениями приходится доставать копию, менять и класть обратно.

## Операторы для своих типов

Для типов-значений удобно определить операторы:

```csharp
public readonly struct Money
{
    public decimal Amount { get; }
    public Money(decimal amount) => Amount = amount;
    public static Money operator +(Money a, Money b) => new(a.Amount + b.Amount);
    public static Money operator *(Money a, int qty) => new(a.Amount * qty);
}
```

## decimal для денег

`double` хранит числа в двоичной системе, поэтому `0.1 + 0.2` у него равно `0.30000000000000004`.
Для денег в C# используют **`decimal`**: он хранит десятичные дроби точно. Литерал пишется с суффиксом `m`: `19.99m`.

```csharp
Console.WriteLine(0.1 + 0.2);      // 0.30000000000000004
Console.WriteLine(0.1m + 0.2m);    // 0.3
```

## record: класс для данных

`record` это ссылочный тип, у которого компилятор сам пишет:

* **сравнение по значению**: два record равны, если равны все их свойства;
* `ToString()` с перечислением свойств;
* деконструкцию и поддержку выражения **`with`**.

```csharp
var milk = new Product("A1", "Молоко", 42);
var same = new Product("A1", "Молоко", 42);
Console.WriteLine(milk == same);   // True: сравнение по значению
Console.WriteLine(milk);           // Product { Sku = A1, Name = Молоко, Price = 42 }

var cheaper = milk with { Price = 39 };   // новая копия с одним измененным свойством
Console.WriteLine(milk.Price);            // 42: исходный не изменился

public record Product(string Sku, string Name, int Price);
```

Это короткая запись "позиционного" record: свойства `Sku`, `Name`, `Price` создаются автоматически и доступны
**только для чтения** (`init`). Поэтому record удобно класть в `HashSet` и использовать как ключ словаря:
равные по значению record дают одинаковый хеш.

Есть и **`record struct`**: то же самое, но значимый тип.

## Что выбрать

| Нужно | Бери |
|---|---|
| объект с поведением и изменяемым состоянием (склад, корзина, сервис) | `class` |
| неизменяемые данные, которые сравнивают по значению (DTO, товар в накладной, событие) | `record` |
| маленькое значение, которого будет очень много (точка, деньги, цвет) | `readonly struct` или `record struct` |

> **Частая ошибка новичка.** Сравнивать два обычных класса через `==` и удивляться `False`. Для `class` оператор `==`
> по умолчанию сравнивает **ссылки**. Для сравнения по значению нужен `record` или свой `Equals`.

## Проверь себя

Что напечатает код?

```csharp
var a = new P(1, 2);
var b = a with { Y = 2 };
Console.WriteLine(a == b);
Console.WriteLine(ReferenceEquals(a, b));

record P(int X, int Y);
```

<details><summary>Ответ</summary>

`True` (значения равны) и `False` (`with` всегда создает новый объект).

</details>
''', links=[('Microsoft Learn: структуры', f'{ML}/language-reference/builtin-types/struct'),
            ('Microsoft Learn: записи (record)', f'{ML}/language-reference/builtin-types/record'),
            ('METANIT: record', f'{MT}/3.51.php')])

m.lesson('l3', 'null и nullable', r'''
Представь анкету на складе: поле "Отчество" может быть **пустым**, а поле "Количество" пустым быть не должно,
но иногда его еще **не заполнили**. `null` это и есть "значения нет".

## Nullable значимые типы: int?

Обычный `int` всегда содержит число. Чтобы разрешить "нет значения", пишут `int?` (это сокращение `Nullable<int>`):

```csharp
int? stock = null;            // остаток неизвестен
if (stock.HasValue) Console.WriteLine(stock.Value);
Console.WriteLine(stock ?? 0);   // 0, если null
stock = 15;
int real = stock.Value;          // если там null, будет InvalidOperationException
```

## Операторы для работы с null

| Оператор | Что делает | Пример |
|---|---|---|
| `??` | значение по умолчанию, если слева null | `name ?? "без имени"` |
| `??=` | присвоить, только если сейчас null | `cache ??= Load();` |
| `?.` | обратиться к члену, только если объект не null, иначе результат null | `order.Customer?.Name` |
| `?[]` | то же для индексатора | `items?[0]` |
| `is null` / `is not null` | проверка на null | `if (x is null) ...` |

Цепочка `?.` останавливается на первом `null` и возвращает `null`, а `??` подставляет запасное значение:

```csharp
string city = order.Customer?.Address?.City ?? "самовывоз";
```

## Nullable reference types

В новых проектах C# включена проверка **nullable reference types**: компилятор считает, что `string` **никогда не null**,
а если null возможен, тип надо пометить `string?`:

```csharp
string name = null;     // предупреждение: сюда null класть нельзя
string? middle = null;  // так можно
Console.WriteLine(middle.Length);   // предупреждение: middle может быть null
Console.WriteLine(middle?.Length ?? 0);   // правильно
```

Это **предупреждения**, а не ошибки: программа скомпилируется. Но они ловят самую частую ошибку в C#,
`NullReferenceException`, еще до запуска. Если ты **точно знаешь**, что значение не null, можно сказать компилятору
`value!` (оператор "поверь мне"). Злоупотреблять им не стоит.

> **Частая ошибка новичка.** `Console.ReadLine()` возвращает `string?`: в конце ввода будет `null`.
> Поэтому в задачах пишут `Console.ReadLine()!` или проверяют на null.

## default

У каждого типа есть значение по умолчанию: `default(int)` это `0`, `default(bool)` это `false`,
для ссылочных типов и `int?` это `null`. Такие значения получают поля класса и элементы нового массива.

## Проверь себя

Что напечатает код?

```csharp
int? a = null;
int b = a ?? -1;
string? s = null;
Console.WriteLine($"{b} {s?.Length ?? 0} {s is null}");
```

<details><summary>Ответ</summary>

`-1 0 True`.

</details>
''', links=[('Microsoft Learn: nullable value types', f'{ML}/language-reference/builtin-types/nullable-value-types'),
            ('Microsoft Learn: nullable reference types', f'{ML}/nullable-references'),
            ('METANIT: Nullable', f'{MT}/2.17.php')])

# ---------------------------------------------------------------- задачи m12

def vr_o(s):
    lines = s.split('\n')
    kind = lines[0].strip(); n = int(lines[1])
    out = []
    if kind == 'struct':
        v = {}
        for c in lines[2:2 + n]:
            p = c.split()
            if p[0] == 'new': v[p[1]] = int(p[2])
            elif p[0] == 'copy': v[p[1]] = v[p[2]]
            elif p[0] == 'set': v[p[1]] = int(p[2])
            else: out.append(str(v[p[1]]))
    else:
        ref, objs, nxt = {}, {}, 0
        for c in lines[2:2 + n]:
            p = c.split()
            if p[0] == 'new':
                objs[nxt] = int(p[2]); ref[p[1]] = nxt; nxt += 1
            elif p[0] == 'copy': ref[p[1]] = ref[p[2]]
            elif p[0] == 'set': objs[ref[p[1]]] = int(p[2])
            else: out.append(str(objs[ref[p[1]]]))
    return '\n'.join(out) + '\n'

def gen_vr(kind, n):
    names = ['A', 'B', 'C', 'D', 'E']
    cmds, have = [], []
    while len(cmds) < n:
        r = R12.random()
        if not have or r < 0.15:
            x = R12.choice(names); cmds.append(f'new {x} {R12.randint(0, 99)}')
            if x not in have: have.append(x)
        elif r < 0.4:
            x = R12.choice(names); y = R12.choice(have); cmds.append(f'copy {x} {y}')
            if x not in have: have.append(x)
        elif r < 0.7:
            cmds.append(f'set {R12.choice(have)} {R12.randint(0, 99)}')
        else:
            cmds.append(f'print {R12.choice(have)}')
    return f'{kind}\n{n}\n' + '\n'.join(cmds) + '\n'

m.problem('copy-or-ref', 'Копия или ссылка', 2,
    'Смоделируй переменные, в которых лежат коробки `Box` с одним полем `Value`. Первая строка говорит, чем является '
    '`Box`: `struct` или `class`. Команды:\n\n'
    '* `new X v` создать новую коробку со значением `v` и положить в переменную `X`;\n'
    '* `copy X Y` выполнить `X = Y`;\n'
    '* `set X v` выполнить `X.Value = v`;\n'
    '* `print X` вывести `X.Value`.\n\n'
    'Для `struct` присваивание копирует коробку, для `class` копирует ссылку, и две переменные начинают указывать на одну коробку.\n\n'
    'Лучший способ решить: объявить настоящие `struct BoxS` и `class BoxC` и хранить переменные в словаре. '
    'Тогда C# сам покажет разницу.',
    'Первая строка `struct` или `class`, вторая число команд `n` (1 ≤ n ≤ 10⁵), далее команды. '
    'Имена переменных это одна заглавная латинская буква. `copy`, `set` и `print` применяются только к уже созданным переменным.',
    'Результаты команд `print`, каждый в отдельной строке.',
    r'''var kind = Console.ReadLine()!.Trim();
int n = int.Parse(Console.ReadLine()!);
var sb = new System.Text.StringBuilder();
var structs = new Dictionary<string, BoxS>();
var classes = new Dictionary<string, BoxC>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    if (kind == "struct")
    {
        switch (p[0])
        {
            case "new": structs[p[1]] = new BoxS { Value = int.Parse(p[2]) }; break;
            case "copy": structs[p[1]] = structs[p[2]]; break;          // копия значения
            case "set":
                var b = structs[p[1]];      // достали копию
                b.Value = int.Parse(p[2]);
                structs[p[1]] = b;          // положили обратно
                break;
            default: sb.AppendLine(structs[p[1]].Value.ToString()); break;
        }
    }
    else
    {
        switch (p[0])
        {
            case "new": classes[p[1]] = new BoxC { Value = int.Parse(p[2]) }; break;
            case "copy": classes[p[1]] = classes[p[2]]; break;          // копия ссылки
            case "set": classes[p[1]].Value = int.Parse(p[2]); break;  // меняем общий объект
            default: sb.AppendLine(classes[p[1]].Value.ToString()); break;
        }
    }
}
Console.Write(sb);

struct BoxS { public int Value; }
class BoxC { public int Value; }''',
    vr_o, ['struct\n6\nnew A 5\ncopy B A\nset B 7\nprint A\nprint B\nprint A\n',
           'class\n6\nnew A 5\ncopy B A\nset B 7\nprint A\nprint B\nprint A\n',
           'class\n7\nnew A 1\ncopy B A\nnew A 2\nset B 3\nprint A\nprint B\nprint B\n',
           gen_vr('struct', 40), gen_vr('class', 40), gen_vr('class', 100000), gen_vr('struct', 100000)],
    samples=2,
    hints=['Для `class` после `copy B A` в словаре по ключам `A` и `B` лежит **одна и та же** ссылка.',
           'Для `struct` нельзя написать `structs["A"].Value = 5`: словарь вернет копию. Достань в переменную, измени, положи обратно.',
           'Внимательно с `new A 2` после `copy B A`: в `A` кладется новая коробка, а `B` продолжает смотреть на старую.'])

def total_o(s):
    lines = s.split('\n'); n = int(lines[0])
    total = Decimal(0); best = None; bestv = None
    for l in lines[1:1 + n]:
        name, price, qty = l.split()
        v = Decimal(price) * int(qty)
        total += v
        if bestv is None or v > bestv:
            best, bestv = name, v
    return f'{total:.2f}\nСамая дорогая позиция: {best} ({bestv:.2f})\n'

def gen_total(n):
    names = ['moloko', 'hleb', 'syr', 'maslo', 'kefir', 'chai', 'kofe', 'sahar', 'ris', 'grechka']
    rows = []
    for i in range(n):
        price = f'{R12.randint(0, 999)}.{R12.choice(["10", "20", "30", "99", "01", "05", "50"])}'
        rows.append(f'{R12.choice(names)}{i} {price} {R12.randint(1, 1000)}')
    return f'{n}\n' + '\n'.join(rows) + '\n'

m.problem('order-total', 'Сумма заказа в decimal', 1,
    'В накладной `n` позиций: название, цена за штуку (в гривнах с копейками) и количество. Посчитай общую сумму '
    'и найди позицию с самой большой стоимостью (цена × количество). Если таких несколько, выбери первую.\n\n'
    'Считай в **`decimal`**: это тип для денег, он не теряет копейки. На `double` здесь можно получить ответ, '
    'который отличается в последней цифре.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵). Далее `n` строк: название (без пробелов), цена с ровно двумя знаками после точки '
    '(от 0.01 до 999.99), количество (от 1 до 1000).',
    'В первой строке общая сумма с двумя знаками после точки. Во второй `Самая дорогая позиция: <название> (<стоимость>)`.',
    r'''int n = int.Parse(Console.ReadLine()!);
decimal total = 0, bestValue = -1;
string bestName = "";
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    decimal value = decimal.Parse(p[1]) * int.Parse(p[2]);
    total += value;
    if (value > bestValue) { bestValue = value; bestName = p[0]; }
}
Console.WriteLine(total.ToString("F2"));
Console.WriteLine($"Самая дорогая позиция: {bestName} ({bestValue:F2})");''',
    total_o, ['3\nmoloko 42.50 2\nhleb 19.99 3\nsyr 120.00 1\n', '2\nchai 0.10 3\nkofe 0.20 1\n',
              gen_total(20), gen_total(1000), gen_total(100000)],
    hints=['`decimal.Parse("42.50")` превращает строку в decimal. Точка работает, потому что в SharpLearn включена инвариантная культура.',
           'Формат с двумя знаками: `total.ToString("F2")` или `$"{total:F2}"`.',
           'Строгое `>` при сравнении сохраняет первую из равных позиций.'])

def uniq_o(s):
    lines = s.split('\n'); n = int(lines[0])
    seen, order = set(), []
    for l in lines[1:1 + n]:
        sku, name, price = l.split(';')
        key = (sku, name, int(price))
        if key not in seen:
            seen.add(key); order.append(f'{sku};{name};{int(price)}')
    return f'{len(order)}\n' + ''.join(x + '\n' for x in order)

def gen_uniq(n, pool):
    base = [(f'A{R12.randint(1, 30)}', R12.choice(['moloko', 'hleb', 'syr', 'kefir']), R12.randint(10, 15)) for _ in range(pool)]
    return f'{n}\n' + '\n'.join(';'.join(map(str, R12.choice(base))) for _ in range(n)) + '\n'

m.problem('unique-lines', 'Дубликаты в накладной', 2,
    'Кладовщик несколько раз вбил одни и те же строки накладной. Строка это артикул, название и цена. '
    'Две строки считаются одинаковыми, только если совпадают **все три** поля (один артикул с разной ценой это разные строки).\n\n'
    'Выведи количество уникальных строк и сами строки в порядке первого появления.\n\n'
    'Опиши строку как `record` и положи в `HashSet`: record сравниваются по значению, поэтому `HashSet` сам уберет дубли.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵). Далее `n` строк вида `артикул;название;цена` (цена целая, от 1 до 10⁶).',
    'В первой строке число уникальных строк, далее они сами в том же формате.',
    r'''int n = int.Parse(Console.ReadLine()!);
var seen = new HashSet<Line>();
var order = new List<Line>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(';');
    var line = new Line(p[0], p[1], int.Parse(p[2]));
    if (seen.Add(line)) order.Add(line);   // Add вернет false, если такой record уже есть
}
var sb = new System.Text.StringBuilder();
sb.AppendLine(order.Count.ToString());
foreach (var l in order) sb.AppendLine($"{l.Sku};{l.Name};{l.Price}");
Console.Write(sb);

record Line(string Sku, string Name, int Price);''',
    uniq_o, ['5\nA1;moloko;42\nB7;hleb;20\nA1;moloko;42\nA1;moloko;40\nB7;hleb;20\n', '1\nX;syr;100\n',
             gen_uniq(30, 6), gen_uniq(1000, 50), gen_uniq(100000, 300)],
    hints=['`record Line(string Sku, string Name, int Price);` одной строкой в конце файла.',
           '`HashSet<T>.Add` возвращает `true`, только если элемента еще не было. Это удобно для "первого появления".'])

def hist_o(s):
    lines = s.split('\n'); n = int(lines[0])
    hist, order = {}, []
    for l in lines[1:1 + n]:
        sku, name, price = l.split()
        hist[sku] = [(name, int(price))]; order.append(sku)
    m_ = int(lines[1 + n])
    for l in lines[2 + n:2 + n + m_]:
        cmd, sku, val = l.split()
        if sku not in hist: continue
        name, price = hist[sku][-1]
        new = (val, price) if cmd == 'rename' else (name, int(val))
        if new != hist[sku][-1]:
            hist[sku].append(new)
    return ''.join(f'{sku}: ' + ' | '.join(f'{a} {b}' for a, b in hist[sku]) + '\n' for sku in order)

def gen_hist(n, m_):
    skus = [f'S{i}' for i in range(n)]
    names = ['hleb', 'baton', 'moloko', 'kefir', 'syr']
    rows = [f'{s} {R12.choice(names)} {R12.randint(10, 20)}' for s in skus]
    cmds = []
    for _ in range(m_):
        sku = R12.choice(skus) if R12.random() < 0.95 else 'NOPE'
        if R12.random() < 0.5: cmds.append(f'price {sku} {R12.randint(10, 20)}')
        else: cmds.append(f'rename {sku} {R12.choice(names)}')
    return f'{n}\n' + '\n'.join(rows) + f'\n{m_}\n' + '\n'.join(cmds) + '\n'

m.problem('price-history', 'История цен через with', 2,
    'Товар описан неизменяемым record `Product(string Sku, string Name, int Price)`. Изменить его нельзя, '
    'можно только получить новую версию через `with`. Для каждого товара храни список его версий.\n\n'
    'Команды:\n\n'
    '* `price SKU p` новая версия с ценой `p`;\n'
    '* `rename SKU name` новая версия с названием `name`.\n\n'
    'Если новая версия **равна** последней (record сравнивает по значению), в историю она не добавляется. '
    'Команды для неизвестного артикула игнорируются.',
    'В первой строке `n` (1 ≤ n ≤ 1000), далее `n` строк `SKU название цена` (артикулы разные). '
    'Затем `m` (0 ≤ m ≤ 10⁵) и `m` команд. Названия без пробелов, цены от 1 до 10⁶.',
    'Для каждого товара в исходном порядке строка `SKU: название цена | название цена | ...` со всеми версиями.',
    r'''int n = int.Parse(Console.ReadLine()!);
var history = new Dictionary<string, List<Product>>();
var order = new List<string>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    history[p[0]] = new List<Product> { new Product(p[0], p[1], int.Parse(p[2])) };
    order.Add(p[0]);
}
int m = int.Parse(Console.ReadLine()!);
for (int i = 0; i < m; i++)
{
    var c = Console.ReadLine()!.Split(' ');
    if (!history.TryGetValue(c[1], out var versions)) continue;
    var last = versions[^1];
    var next = c[0] == "price" ? last with { Price = int.Parse(c[2]) } : last with { Name = c[2] };
    if (next != last) versions.Add(next);   // record: сравнение по значению
}
var sb = new System.Text.StringBuilder();
foreach (var sku in order)
    sb.AppendLine($"{sku}: " + string.Join(" | ", history[sku].Select(v => $"{v.Name} {v.Price}")));
Console.Write(sb);

record Product(string Sku, string Name, int Price);''',
    hist_o, ['2\nA1 hleb 20\nB2 moloko 42\n4\nprice A1 25\nrename A1 baton\nprice B2 42\nprice C3 10\n',
             '1\nX kefir 30\n0\n', gen_hist(5, 30), gen_hist(100, 5000), gen_hist(1000, 100000)],
    hints=['`var next = last with { Price = 25 };` создает копию с новой ценой, `last` не меняется.',
           'Сравнение `next != last` для record сравнивает все свойства. Для обычного класса оно сравнило бы ссылки и всегда давало бы `true`.',
           'Последний элемент списка: `versions[^1]`.'])

def sensor_o(s):
    lines = s.split('\n'); n = int(lines[0])
    vals = [None if t == '-' else int(t) for t in lines[1].split()]
    pres = [v for v in vals if v is not None]
    out = f'Заполнено: {len(pres)} из {n}\n'
    if not pres:
        return out + 'Нет данных\n'
    avg = Decimal(sum(pres)) / Decimal(len(pres))
    return out + f'Мин: {min(pres)}, макс: {max(pres)}, среднее: {avg.quantize(Decimal("0.01"), rounding="ROUND_HALF_UP")}\n'

def gen_sensor(n, p):
    return f'{n}\n' + ' '.join('-' if R12.random() < p else str(R12.randint(-1000, 1000)) for _ in range(n)) + '\n'

m.problem('missing-values', 'Пропуски в данных', 1,
    'Датчик температуры на складе каждый час присылает показание, но иногда связь пропадает, и вместо числа приходит `-`. '
    'Сохрани показания в массив `int?[]` и посчитай статистику только по заполненным значениям.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵). Во второй `n` значений через пробел: целое от -1000 до 1000 или `-`.',
    'В первой строке `Заполнено: k из n`. Во второй, если k > 0, `Мин: a, макс: b, среднее: c` '
    '(среднее с двумя знаками после точки), иначе `Нет данных`.',
    r'''int n = int.Parse(Console.ReadLine()!);
int?[] values = Console.ReadLine()!.Split(' ').Select(t => t == "-" ? (int?)null : int.Parse(t)).ToArray();
var present = values.Where(v => v.HasValue).Select(v => v!.Value).ToList();
Console.WriteLine($"Заполнено: {present.Count} из {n}");
if (present.Count == 0) Console.WriteLine("Нет данных");
else
{
    decimal avg = (decimal)present.Sum() / present.Count;
    Console.WriteLine($"Мин: {present.Min()}, макс: {present.Max()}, среднее: {avg:F2}");
}''',
    sensor_o, ['5\n12 - 15 - 18\n', '3\n- - -\n', '1\n-7\n', gen_sensor(20, 0.3), gen_sensor(1000, 0.5),
               gen_sensor(100000, 0.1), gen_sensor(50, 1.0)],
    hints=['`(int?)null` или `default(int?)` дают пустое значение типа `int?`.',
           '`values.Where(v => v.HasValue)` оставит только заполненные, а `.Value` достанет число.',
           'Среднее считай в `decimal`, чтобы округление до двух знаков было точным.'])

def city_o(s):
    lines = s.split('\n'); n = int(lines[0]); out = []; pick = 0
    for l in lines[1:1 + n]:
        oid, cust, city = l.split()
        if cust == '-': out.append(f'{oid}: нет клиента')
        elif city == '-': out.append(f'{oid}: самовывоз'); pick += 1
        else: out.append(f'{oid}: {city}')
    return '\n'.join(out) + f'\nСамовывоз: {pick}\n'

def gen_city(n):
    cities = ['Kyiv', 'Lviv', 'Odesa', 'Dnipro', 'Kharkiv']
    rows = []
    for i in range(n):
        r = R12.random()
        if r < 0.2: rows.append(f'{i + 1} - -')
        elif r < 0.45: rows.append(f'{i + 1} client{i} -')
        else: rows.append(f'{i + 1} client{i} {R12.choice(cities)}')
    return f'{n}\n' + '\n'.join(rows) + '\n'

m.problem('delivery-city', 'Город доставки', 1,
    'У заказа может не быть клиента (заказ оформили без регистрации), а у клиента может не быть адреса. '
    'Опиши классы `Order`, `Customer?`, `Address?` и для каждого заказа выведи, куда его везти:\n\n'
    '* клиента нет: `нет клиента`;\n'
    '* клиент есть, адреса нет: `самовывоз`;\n'
    '* иначе город из адреса.\n\n'
    'В конце выведи, сколько заказов на самовывоз. Попробуй обойтись без вложенных `if`: '
    'операторы `?.` и `??` как раз для этого.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵). Далее `n` строк: номер заказа, имя клиента или `-`, город или `-`. '
    'Если клиента нет, город тоже `-`.',
    'Для каждого заказа строка `номер: результат`, в конце `Самовывоз: k`.',
    r'''int n = int.Parse(Console.ReadLine()!);
var sb = new System.Text.StringBuilder();
int pickup = 0;
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    var order = new Order(p[0], p[1] == "-" ? null : new Customer(p[1], p[2] == "-" ? null : new Address(p[2])));
    string where = order.Customer is null ? "нет клиента" : order.Customer.Address?.City ?? "самовывоз";
    if (where == "самовывоз") pickup++;
    sb.AppendLine($"{order.Id}: {where}");
}
sb.AppendLine($"Самовывоз: {pickup}");
Console.Write(sb);

record Address(string City);
record Customer(string Name, Address? Address);
record Order(string Id, Customer? Customer);''',
    city_o, ['4\n1 ivan Kyiv\n2 - -\n3 olha -\n4 petro Lviv\n', '1\n7 - -\n', gen_city(30), gen_city(100000)],
    hints=['`order.Customer?.Address?.City` вернет `null`, если на любом шаге встретился `null`.',
           'Но "нет клиента" и "нет адреса" дают разные ответы, поэтому отсутствие клиента проверь отдельно: `order.Customer is null`.'])

def parse_o(s):
    lines = s.split('\n'); n = int(lines[0]); tot, order, bad = {}, [], 0
    for l in lines[1:1 + n]:
        parts = l.split(':')
        ok = len(parts) == 2 and parts[0] != ''
        q = None
        if ok:
            t = parts[1]
            if t.lstrip('-').isdigit() and t.count('-') <= 1 and (not t.startswith('-') or len(t) > 1) and t.lstrip('-')[0:1] != '' and len(t.lstrip('-')) <= 9:
                q = int(t)
            ok = q is not None and q > 0
        if not ok: bad += 1; continue
        if parts[0] not in tot: tot[parts[0]] = 0; order.append(parts[0])
        tot[parts[0]] += q
    return ''.join(f'{k} {tot[k]}\n' for k in order) + f'Ошибок: {bad}\n'

def gen_parse(n):
    rows = []
    for _ in range(n):
        r = R12.random(); sku = f'A{R12.randint(1, 20)}'
        if r < 0.6: rows.append(f'{sku}:{R12.randint(1, 1000)}')
        elif r < 0.7: rows.append(f'{sku}{R12.randint(1, 1000)}')
        elif r < 0.78: rows.append(f'{sku}:x{R12.randint(1, 9)}')
        elif r < 0.85: rows.append(f'{sku}:-{R12.randint(1, 9)}')
        elif r < 0.9: rows.append(f':{R12.randint(1, 9)}')
        elif r < 0.95: rows.append(f'{sku}:0')
        else: rows.append(f'{sku}:1:2')
    return f'{n}\n' + '\n'.join(rows) + '\n'

m.problem('try-parse', 'Разбор накладной через out', 1,
    'Строки накладной имеют вид `артикул:количество`, но кладовщик иногда ошибается. Напиши метод\n\n'
    '```csharp\nstatic bool TryParseLine(string line, out string sku, out int qty)\n```\n\n'
    'по образцу `int.TryParse`: вернуть `true` и заполнить `sku` и `qty`, если строка правильная, иначе вернуть `false`. '
    'Строка правильная, если в ней ровно одно двоеточие, артикул не пустой, а количество это целое число больше нуля.\n\n'
    'Сложи количества по артикулам (в порядке первого появления правильной строки) и посчитай ошибочные строки.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵), далее `n` строк без пробелов. Числа в строках по модулю меньше 10⁹.',
    'Для каждого артикула строка `артикул сумма`, в конце `Ошибок: k`.',
    r'''int n = int.Parse(Console.ReadLine()!);
var total = new Dictionary<string, long>();
var order = new List<string>();
int bad = 0;
for (int i = 0; i < n; i++)
{
    if (!TryParseLine(Console.ReadLine()!, out var sku, out var qty)) { bad++; continue; }
    if (!total.ContainsKey(sku)) { total[sku] = 0; order.Add(sku); }
    total[sku] += qty;
}
var sb = new System.Text.StringBuilder();
foreach (var s in order) sb.AppendLine($"{s} {total[s]}");
sb.AppendLine($"Ошибок: {bad}");
Console.Write(sb);

static bool TryParseLine(string line, out string sku, out int qty)
{
    sku = "";
    qty = 0;
    var parts = line.Split(':');
    if (parts.Length != 2 || parts[0].Length == 0) return false;
    if (!int.TryParse(parts[1], out qty) || qty <= 0) return false;
    sku = parts[0];
    return true;
}''',
    parse_o, ['6\nA1:5\nB2:3\nA1:10\nC3\nD4:-2\nE5:abc\n', '2\n:5\nX:1:2\n', gen_parse(40), gen_parse(100000)],
    hints=['Параметр `out` метод обязан заполнить на **любом** пути выхода, поэтому в начале присвой `sku = ""; qty = 0;`.',
           '`int.TryParse(parts[1], out qty)` сам разберется со строками вроде `x5`.',
           'Суммы складывай в `long`: правильных строк может быть 10⁵.'])

def frac_o(s):
    lines = s.split('\n'); n = int(lines[0]); out = []
    for l in lines[1:1 + n]:
        a, op, b = l.split()
        x = Fraction(*map(int, a.split('/'))); y = Fraction(*map(int, b.split('/')))
        r = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x / y
        out.append(str(r.numerator) if r.denominator == 1 else f'{r.numerator}/{r.denominator}')
    return '\n'.join(out) + '\n'

def gen_frac(n, lim):
    rows = []
    for _ in range(n):
        def f():
            return f'{R12.randint(-lim, lim)}/{R12.choice([1, -1]) * R12.randint(1, lim)}'
        op = R12.choice('+-*/')
        a, b = f(), f()
        while op == '/' and b.startswith('0/'):
            b = f()
        rows.append(f'{a} {op} {b}')
    return f'{n}\n' + '\n'.join(rows) + '\n'

m.problem('fraction', 'Дроби: struct с операторами', 3,
    'Напиши `readonly struct Fraction` (числитель и знаменатель) с операторами `+`, `-`, `*`, `/` и методом `ToString()`. '
    'Дробь всегда хранится **сокращенной**, со знаменателем больше нуля. Посчитай `n` выражений.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵). Далее `n` строк вида `a/b op c/d`, где op один из `+ - * /`. '
    'Числители и знаменатели по модулю не больше 10⁴, знаменатели не равны нулю, при делении вторая дробь не равна нулю.',
    'Для каждого выражения сокращенный результат `p/q`. Если знаменатель равен 1, выведи только `p`.',
    r'''int n = int.Parse(Console.ReadLine()!);
var sb = new System.Text.StringBuilder();
for (int i = 0; i < n; i++)
{
    var t = Console.ReadLine()!.Split(' ');
    Fraction a = Fraction.Parse(t[0]), b = Fraction.Parse(t[2]);
    Fraction r = t[1] switch { "+" => a + b, "-" => a - b, "*" => a * b, _ => a / b };
    sb.AppendLine(r.ToString());
}
Console.Write(sb);

readonly struct Fraction
{
    public long Num { get; }
    public long Den { get; }

    public Fraction(long num, long den)
    {
        if (den < 0) { num = -num; den = -den; }
        long g = Gcd(Math.Abs(num), den);
        Num = num / g;
        Den = den / g;
    }

    static long Gcd(long a, long b) => b == 0 ? (a == 0 ? 1 : a) : Gcd(b, a % b);

    public static Fraction Parse(string s)
    {
        var p = s.Split('/');
        return new Fraction(long.Parse(p[0]), long.Parse(p[1]));
    }

    public static Fraction operator +(Fraction a, Fraction b) => new(a.Num * b.Den + b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator -(Fraction a, Fraction b) => new(a.Num * b.Den - b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator *(Fraction a, Fraction b) => new(a.Num * b.Num, a.Den * b.Den);
    public static Fraction operator /(Fraction a, Fraction b) => new(a.Num * b.Den, a.Den * b.Num);

    public override string ToString() => Den == 1 ? Num.ToString() : $"{Num}/{Den}";
}''',
    frac_o, ['4\n1/2 + 1/3\n3/4 - 1/4\n2/3 * 3/2\n1/2 / -1/4\n', '2\n0/5 + 0/7\n-6/4 * 1/1\n',
             gen_frac(30, 10), gen_frac(1000, 100), gen_frac(100000, 10000)],
    hints=['Сокращай в конструкторе: тогда любая созданная дробь уже правильная.',
           'Знак держи в числителе: если знаменатель отрицательный, умножь обе части на -1.',
           'НОД (gcd) для `0` и `d`: удобно считать, что результат 0/1.',
           'Произведения доходят до 10⁸ и суммы до 2·10⁸: `int` хватает, но `long` спокойнее.'])

# =====================================================================
m = Module(13, 'generics', 'Обобщения (generics)', 'Обобщенные методы и классы, ограничения where, свои коллекции')

m.lesson('l1', 'Обобщенные методы и классы', r'''
Представь коробку на складе. Коробка не знает, что в ней будет лежать: молоко, гвозди или книги. Но правила
работы с ней одинаковые: положить, достать, посчитать. **Обобщения (generics)** позволяют написать такую
"коробку" один раз и использовать для любого типа, не теряя проверок компилятора.

Ты уже пользовался обобщениями: `List<int>`, `Dictionary<string, int>`, `HashSet<string>`. Буква в угловых
скобках это **параметр типа**.

## Зачем: проблема без generics

Без обобщений есть два плохих варианта: копировать класс для каждого типа (`IntStack`, `StringStack`, ...) или
хранить все как `object`:

```csharp
var items = new List<object> { 1, "два", 3.0 };
int x = (int)items[1];   // скомпилируется, но упадет при запуске: InvalidCastException
```

С `List<int>` такая ошибка не пройдет компиляцию. Плюс нет упаковки (boxing) значимых типов.

## Обобщенный метод

```csharp
Console.WriteLine(First(new[] { 3, 1, 2 }));      // 3, T = int
Console.WriteLine(First(new[] { "a", "b" }));     // a, T = string

static T First<T>(T[] items) => items[0];
```

Обычно тип `T` указывать не нужно, компилятор **выводит** его по аргументам. Можно и явно: `First<int>(...)`.

## Обобщенный класс

```csharp
var s = new Shelf<string>(capacity: 2);
s.Put("молоко");
s.Put("хлеб");
Console.WriteLine(s.Put("сыр"));   // False: полка полна

public class Shelf<T>
{
    private readonly List<T> _items = new();
    private readonly int _capacity;

    public Shelf(int capacity) => _capacity = capacity;

    public int Count => _items.Count;

    public bool Put(T item)
    {
        if (_items.Count >= _capacity) return false;
        _items.Add(item);
        return true;
    }

    public T Take(int index) => _items[index];
}
```

Параметров типа может быть несколько: `Dictionary<TKey, TValue>`, `Pair<TFirst, TSecond>`. Принято называть их
`T` или `TЧтоТо`.

## default(T)

Иногда надо вернуть "пустое" значение, не зная тип. Для этого `default`: для `int` это `0`, для классов `null`.

```csharp
static T FirstOrDefault<T>(List<T> items) => items.Count > 0 ? items[0] : default!;
```

## Своя коллекция на массиве

Внутри `List<T>` лежит обычный массив, который **удваивается**, когда заканчивается место. Так добавление в среднем
работает за O(1). Тот же прием пригодится в задаче про свой стек:

```csharp
private T[] _data = new T[4];
private int _count;

public void Push(T item)
{
    if (_count == _data.Length) Array.Resize(ref _data, _data.Length * 2);
    _data[_count++] = item;
}
```

> **Частая ошибка новичка.** Писать `T x = 0;` или `x + y` для `T`. Компилятор ничего не знает про `T`, поэтому
> разрешает только то, что есть у **любого** типа: присваивание, `Equals`, `ToString`. Чтобы сравнивать или вызывать
> методы, нужны **ограничения**, о них в следующем уроке.

## Проверь себя

Почему `List<object>` хуже, чем `List<int>`, для списка чисел? Назови две причины.

<details><summary>Ответ</summary>

Нет проверки типов на этапе компиляции (можно положить строку и упасть при приведении) и каждое число упаковывается
в объект в куче (boxing), что медленнее и тратит память.

</details>
''', links=[('Microsoft Learn: универсальные шаблоны', f'{ML}/fundamentals/types/generics'),
            ('METANIT: обобщения', f'{MT}/3.12.php')])

m.lesson('l2', 'Ограничения where и обобщенные интерфейсы', r'''
Чтобы с `T` можно было что-то делать, компилятору надо пообещать, какой это тип. Для этого есть **ограничения** `where`.

```csharp
Console.WriteLine(Max(new[] { 3, 9, 2 }));          // 9
Console.WriteLine(Max(new[] { "kiwi", "apple" }));   // kiwi

static T Max<T>(IEnumerable<T> items) where T : IComparable<T>
{
    using var e = items.GetEnumerator();
    if (!e.MoveNext()) throw new InvalidOperationException("пустая последовательность");
    T best = e.Current;
    while (e.MoveNext())
        if (e.Current.CompareTo(best) > 0) best = e.Current;   // CompareTo доступен благодаря where
    return best;
}
```

`IComparable<T>` реализуют `int`, `double`, `string`, `DateTime` и многие другие типы. `a.CompareTo(b)` возвращает
отрицательное число, если `a < b`, ноль, если равны, и положительное, если `a > b`.

## Виды ограничений

| Ограничение | Значит |
|---|---|
| `where T : SomeInterface` | `T` реализует интерфейс, можно вызывать его методы |
| `where T : SomeBase` | `T` это `SomeBase` или наследник |
| `where T : class` | `T` ссылочный тип |
| `where T : struct` | `T` значимый тип |
| `where T : new()` | у `T` есть конструктор без параметров, можно писать `new T()` |
| `where T : notnull` | `T` не может быть nullable |

Можно комбинировать: `where T : class, IEntity, new()`.

## Пример со склада: репозиторий

В реальных .NET-проектах часто встречается **обобщенный репозиторий**: одно хранилище для товаров, поставщиков, заказов.
Общее у них то, что у всех есть `Id`:

```csharp
var products = new Repository<Product>();
products.Add(new Product(1, "Молоко"));
Console.WriteLine(products.Get(1)?.Name);   // Молоко

public interface IEntity { int Id { get; } }

public record Product(int Id, string Name) : IEntity;

public class Repository<T> where T : IEntity
{
    private readonly Dictionary<int, T> _items = new();
    public bool Add(T item) => _items.TryAdd(item.Id, item);   // item.Id доступен благодаря where
    public T? Get(int id) => _items.TryGetValue(id, out var x) ? x : default;
    public int Count => _items.Count;
}
```

Такой же репозиторий будет в проекте на ASP.NET Core, только данные будут лежать в базе.

## IComparer&lt;T&gt;: правило сравнения отдельно от типа

Иногда тип один, а сортировать надо по-разному: по цене, по названию. Тогда правило выносят в отдельный объект
`IComparer<T>`:

```csharp
var byPrice = Comparer<Product>.Create((a, b) => a.Price.CompareTo(b.Price));
products.Sort(byPrice);
```

## Устойчивая сортировка

Сортировка **устойчивая (stable)**, если равные элементы остаются в исходном порядке. `List.Sort` и `Array.Sort`
в .NET **неустойчивые**, а `OrderBy` из LINQ устойчивый. Если порядок равных важен, это нужно помнить.

## LinkedList&lt;T&gt;

Двусвязный список: вставка и удаление узла за O(1), если узел уже найден. Вместе со словарем
дает классический **LRU-кэш**: словарь находит узел за O(1), а список хранит порядок использования.

```csharp
var list = new LinkedList<int>();
var node = list.AddFirst(5);
list.Remove(node);        // O(1)
list.AddLast(7);
Console.WriteLine(list.First!.Value);   // 7
```

> **Частая ошибка новичка.** Сравнивать `T` через `==`. Для неограниченного `T` оператор `==` недоступен,
> а для `where T : class` он сравнит **ссылки**. Используй `EqualityComparer<T>.Default.Equals(a, b)` или `CompareTo`.

## Проверь себя

Какое ограничение нужно, чтобы внутри метода написать `var item = new T();`?

<details><summary>Ответ</summary>

`where T : new()`.

</details>
''', links=[('Microsoft Learn: ограничения параметров типа', f'{ML}/programming-guide/generics/constraints-on-type-parameters'),
            ('METANIT: ограничения обобщений', f'{MT}/3.13.php')])

# ---------------------------------------------------------------- задачи m13
R13 = random.Random(1313)

def max_o(s):
    lines = s.split('\n'); t = lines[0].strip(); toks = lines[2].split()
    if t == 'int': v = [int(x) for x in toks]; f = str
    elif t == 'double': v = [float(x) for x in toks]; f = repr
    else: v = toks; f = str
    return f'{f(max(v))}\n{f(min(v))}\n'

def gen_max(t, n):
    if t == 'int': v = [str(R13.randint(-10**9, 10**9)) for _ in range(n)]
    elif t == 'double':
        v = []
        for _ in range(n):
            k = R13.randint(-99999, 99999)
            if k % 10 == 0: k += 1
            v.append(repr(k / 10))
    else: v = [''.join(R13.choice('abcdefghij') for _ in range(R13.randint(1, 6))) for _ in range(n)]
    return f'{t}\n{n}\n' + ' '.join(v) + '\n'

m.problem('generic-max', 'Максимум для любого типа', 1,
    'Напиши **один** обобщенный метод `static T Max<T>(IEnumerable<T> items) where T : IComparable<T>` '
    '(и такой же `Min`) и найди максимум и минимум последовательности. Тип элементов задан в первой строке.\n\n'
    'Не используй `Enumerable.Max`: смысл задачи в том, чтобы написать обобщенный метод самому.',
    'В первой строке тип: `int`, `double` или `string`. Во второй `n` (1 ≤ n ≤ 10⁵). В третьей `n` значений через пробел. '
    'Строки состоят из строчных латинских букв.',
    'В первой строке максимум, во второй минимум. Числа выводи стандартным `ToString()`.',
    r'''var type = Console.ReadLine()!.Trim();
Console.ReadLine();
var tokens = Console.ReadLine()!.Split(' ');
switch (type)
{
    case "int": Print(tokens.Select(int.Parse).ToList()); break;
    case "double": Print(tokens.Select(double.Parse).ToList()); break;
    default: Print(tokens.ToList()); break;
}

static void Print<T>(List<T> items) where T : IComparable<T>
{
    Console.WriteLine(Max(items));
    Console.WriteLine(Min(items));
}

static T Max<T>(IEnumerable<T> items) where T : IComparable<T>
{
    bool first = true;
    T best = default!;
    foreach (var x in items)
        if (first || x.CompareTo(best) > 0) { best = x; first = false; }
    return best;
}

static T Min<T>(IEnumerable<T> items) where T : IComparable<T>
{
    bool first = true;
    T best = default!;
    foreach (var x in items)
        if (first || x.CompareTo(best) < 0) { best = x; first = false; }
    return best;
}''',
    max_o, ['int\n5\n3 -7 12 0 5\n', 'string\n3\nkiwi apple banana\n', 'double\n3\n2.5 -0.1 1.7\n',
            gen_max('int', 50), gen_max('double', 50), gen_max('string', 50),
            gen_max('int', 100000), gen_max('double', 100000), gen_max('string', 100000)],
    hints=['Без ограничения `where T : IComparable<T>` вызов `x.CompareTo(best)` не скомпилируется.',
           'Для разбора используй `tokens.Select(int.Parse)`, потом передай результат в обобщенный метод.',
           'Чтобы не писать вывод три раза, сделай обобщенный `Print<T>(List<T> items) where T : IComparable<T>`.'])

def stack_o(s):
    lines = s.split('\n'); n = int(lines[0]); st = []; out = []
    for l in lines[1:1 + n]:
        p = l.split()
        if p[0] == 'push': st.append(p[1])
        elif p[0] == 'pop': out.append(st.pop() if st else 'empty')
        elif p[0] == 'peek': out.append(st[-1] if st else 'empty')
        else: out.append(str(len(st)))
    return '\n'.join(out) + '\n'

def gen_stack(n):
    cmds = []
    for _ in range(n):
        r = R13.random()
        if r < 0.5: cmds.append(f'push {R13.randint(-1000, 1000)}')
        elif r < 0.75: cmds.append('pop')
        elif r < 0.9: cmds.append('peek')
        else: cmds.append('size')
    return f'{n}\n' + '\n'.join(cmds) + '\n'

m.problem('my-stack', 'Свой стек MyStack<T>', 1,
    'Напиши обобщенный класс `MyStack<T>` **на массиве** (без `Stack<T>` и `List<T>` внутри) с методами `Push`, `Pop`, '
    '`Peek` и свойством `Count`. Когда массив заполнен, увеличивай его вдвое. Обработай команды для стека строк:\n\n'
    '* `push x` положить `x`;\n'
    '* `pop` снять верхний элемент и вывести его;\n'
    '* `peek` вывести верхний элемент, не снимая;\n'
    '* `size` вывести количество элементов.\n\n'
    'Если стек пуст, `pop` и `peek` выводят `empty`.',
    'В первой строке `n` (1 ≤ n ≤ 2·10⁵), далее команды.',
    'Результаты команд `pop`, `peek`, `size`, каждый в отдельной строке.',
    r'''int n = int.Parse(Console.ReadLine()!);
var stack = new MyStack<string>();
var sb = new System.Text.StringBuilder();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    switch (p[0])
    {
        case "push": stack.Push(p[1]); break;
        case "pop": sb.AppendLine(stack.Count > 0 ? stack.Pop() : "empty"); break;
        case "peek": sb.AppendLine(stack.Count > 0 ? stack.Peek() : "empty"); break;
        default: sb.AppendLine(stack.Count.ToString()); break;
    }
}
Console.Write(sb);

public class MyStack<T>
{
    private T[] _data = new T[4];
    public int Count { get; private set; }

    public void Push(T item)
    {
        if (Count == _data.Length) Array.Resize(ref _data, _data.Length * 2);
        _data[Count++] = item;
    }

    public T Peek()
    {
        if (Count == 0) throw new InvalidOperationException("Стек пуст");
        return _data[Count - 1];
    }

    public T Pop()
    {
        T item = Peek();
        _data[--Count] = default!;   // не держим ссылку на снятый объект
        return item;
    }
}''',
    stack_o, ['7\npush 5\npush 8\npeek\npop\nsize\npop\npop\n', '2\npeek\nsize\n', gen_stack(50), gen_stack(200000)],
    hints=['Поля: `T[] _data` и счетчик. Вершина стека это `_data[Count - 1]`.',
           '`Array.Resize(ref _data, _data.Length * 2)` создает новый массив и копирует элементы.',
           'В `Pop` полезно записать `default!` в освободившуюся ячейку, чтобы сборщик мусора мог удалить объект.'])

def repo_o(s):
    lines = s.split('\n'); n = int(lines[0]); repos = {'product': {}, 'supplier': {}}; out = []
    for l in lines[1:1 + n]:
        p = l.split()
        r = repos[p[1]]
        if p[0] == 'add':
            i = int(p[2])
            if i in r: out.append('уже есть')
            else: r[i] = p[3]; out.append('OK')
        elif p[0] == 'get':
            out.append(r.get(int(p[2]), 'не найдено'))
        elif p[0] == 'remove':
            i = int(p[2])
            if i in r: del r[i]; out.append('удалено')
            else: out.append('не найдено')
        else:
            out.append(str(len(r)))
    return '\n'.join(out) + '\n'

def gen_repo(n, ids):
    cmds = []
    for _ in range(n):
        kind = R13.choice(['product', 'supplier']); r = R13.random(); i = R13.randint(1, ids)
        if r < 0.45: cmds.append(f'add {kind} {i} {kind[:3]}{R13.randint(1, 999)}')
        elif r < 0.75: cmds.append(f'get {kind} {i}')
        elif r < 0.9: cmds.append(f'remove {kind} {i}')
        else: cmds.append(f'count {kind}')
    return f'{n}\n' + '\n'.join(cmds) + '\n'

m.problem('repository', 'Обобщенный репозиторий склада', 2,
    'Сделай интерфейс `IEntity { int Id { get; } }`, два типа `Product` и `Supplier` с полями `Id` и `Name` '
    'и **один** класс `Repository<T> where T : IEntity` с методами `Add`, `Get`, `Remove` и свойством `Count`. '
    'Создай два репозитория и обработай команды:\n\n'
    '* `add product|supplier id name` добавить; вывести `OK` или `уже есть`, если такой `id` уже занят;\n'
    '* `get product|supplier id` вывести название или `не найдено`;\n'
    '* `remove product|supplier id` вывести `удалено` или `не найдено`;\n'
    '* `count product|supplier` вывести количество.\n\n'
    'Товар и поставщик с одинаковым `id` друг другу не мешают: это разные репозитории.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵), далее команды. `id` от 1 до 10⁹, названия без пробелов.',
    'Результат каждой команды в отдельной строке.',
    r'''int n = int.Parse(Console.ReadLine()!);
var products = new Repository<Product>();
var suppliers = new Repository<Supplier>();
var sb = new System.Text.StringBuilder();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    bool isProduct = p[1] == "product";
    string result = p[0] switch
    {
        "add" => (isProduct ? products.Add(new Product(int.Parse(p[2]), p[3]))
                            : suppliers.Add(new Supplier(int.Parse(p[2]), p[3]))) ? "OK" : "уже есть",
        "get" => (isProduct ? products.Get(int.Parse(p[2]))?.Name : suppliers.Get(int.Parse(p[2]))?.Name) ?? "не найдено",
        "remove" => (isProduct ? products.Remove(int.Parse(p[2])) : suppliers.Remove(int.Parse(p[2]))) ? "удалено" : "не найдено",
        _ => (isProduct ? products.Count : suppliers.Count).ToString()
    };
    sb.AppendLine(result);
}
Console.Write(sb);

public interface IEntity { int Id { get; } }
public record Product(int Id, string Name) : IEntity;
public record Supplier(int Id, string Name) : IEntity;

public class Repository<T> where T : IEntity
{
    private readonly Dictionary<int, T> _items = new();
    public int Count => _items.Count;
    public bool Add(T item) => _items.TryAdd(item.Id, item);
    public T? Get(int id) => _items.TryGetValue(id, out var item) ? item : default;
    public bool Remove(int id) => _items.Remove(id);
}''',
    repo_o, ['7\nadd product 1 moloko\nadd supplier 1 romashka\nadd product 1 hleb\nget product 1\ncount product\nremove supplier 1\nget supplier 1\n',
             '1\ncount supplier\n', gen_repo(60, 10), gen_repo(100000, 1000)],
    hints=['Внутри репозитория удобно держать `Dictionary<int, T>`. Ключ берется из `item.Id`, это работает благодаря `where T : IEntity`.',
           '`Dictionary.TryAdd` возвращает `false`, если ключ уже есть, а `Remove` возвращает `false`, если ключа не было.',
           'Для `Product` и `Supplier` хватит `record Product(int Id, string Name) : IEntity;`.'])

def ring_o(s):
    lines = s.split('\n'); cap = int(lines[0]); n = int(lines[1]); buf = []; out = []
    for l in lines[2:2 + n]:
        p = l.split()
        if p[0] == 'add':
            buf.append(p[1])
            if len(buf) > cap: buf.pop(0)
        else:
            out.append(' '.join(buf) if buf else 'пусто')
    return '\n'.join(out) + '\n'

def gen_ring(cap, n, pr):
    cmds = [f'add e{R13.randint(1, 999)}' if R13.random() > pr else 'print' for _ in range(n)]
    return f'{cap}\n{n}\n' + '\n'.join(cmds) + '\n'

m.problem('ring-buffer', 'Кольцевой буфер последних событий', 2,
    'Склад хранит только последние `k` событий. Напиши `RingBuffer<T>(int capacity)` на массиве фиксированного размера: '
    '`Add` добавляет элемент, а если буфер полон, **затирает самый старый**. Метод `ToArray()` возвращает элементы от старого к новому.\n\n'
    'Команды: `add x` и `print` (вывести содержимое через пробел или `пусто`).\n\n'
    'Не сдвигай элементы массива при каждом добавлении: храни индекс начала и количество, а позицию считай по модулю `capacity`.',
    'В первой строке `k` (1 ≤ k ≤ 100), во второй `n` (1 ≤ n ≤ 2·10⁵), далее команды. Не больше 2000 команд `print`.',
    'Результаты команд `print`.',
    r'''int k = int.Parse(Console.ReadLine()!);
int n = int.Parse(Console.ReadLine()!);
var buf = new RingBuffer<string>(k);
var sb = new System.Text.StringBuilder();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    if (p[0] == "add") buf.Add(p[1]);
    else sb.AppendLine(buf.Count == 0 ? "пусто" : string.Join(" ", buf.ToArray()));
}
Console.Write(sb);

public class RingBuffer<T>
{
    private readonly T[] _data;
    private int _start;
    public int Count { get; private set; }

    public RingBuffer(int capacity) => _data = new T[capacity];

    public void Add(T item)
    {
        if (Count < _data.Length)
        {
            _data[(_start + Count) % _data.Length] = item;
            Count++;
        }
        else
        {
            _data[_start] = item;                    // затираем самый старый
            _start = (_start + 1) % _data.Length;    // начало сдвигается
        }
    }

    public T[] ToArray()
    {
        var result = new T[Count];
        for (int i = 0; i < Count; i++) result[i] = _data[(_start + i) % _data.Length];
        return result;
    }
}''',
    ring_o, ['3\n7\nadd a\nadd b\nprint\nadd c\nadd d\nprint\nadd e\n', '2\n1\nprint\n', gen_ring(1, 30, 0.3),
             gen_ring(5, 100, 0.2), gen_ring(100, 200000, 0.008)],
    hints=['Элемент номер `i` от начала лежит в ячейке `(_start + i) % capacity`.',
           'Пока буфер не полон, просто пиши в следующую свободную ячейку. Когда полон, пиши в `_start` и сдвигай `_start` на 1.'])

def sort_o(s):
    lines = s.split('\n'); n = int(lines[0]); rows = []
    for l in lines[1:1 + n]:
        name, price, qty = l.split(); rows.append((name, int(price), int(qty)))
    key, order = lines[1 + n].split()
    idx = {'name': 0, 'price': 1, 'qty': 2}[key]
    res = sorted(rows, key=lambda r: r[idx], reverse=(order == 'desc'))
    return ' '.join(r[0] for r in res) + '\n'

def gen_sort(n, key, order, names_pool):
    rows = [f'{R13.choice(names_pool)}{R13.randint(1, 9)} {R13.randint(1, 50)} {R13.randint(1, 20)}' for _ in range(n)]
    return f'{n}\n' + '\n'.join(rows) + f'\n{key} {order}\n'

NAMES = ['milk', 'bread', 'cheese', 'tea', 'rice', 'salt']
m.problem('stable-sort', 'Своя устойчивая сортировка', 2,
    'Напиши обобщенный метод `static void InsertionSort<T>(T[] items, IComparer<T> comparer)` (сортировка вставками) '
    'и отсортируй товары по заданному полю. Сортировка должна быть **устойчивой**: товары с равным ключом остаются '
    'в исходном порядке, в том числе при сортировке по убыванию.\n\n'
    'Вся разница между режимами должна быть только в `IComparer<Product>`, сам метод сортировки один.',
    'В первой строке `n` (1 ≤ n ≤ 2000). Далее `n` строк `название цена количество` (название из строчных латинских букв и цифр, '
    'числа от 1 до 1000). В последней строке поле (`name`, `price` или `qty`) и направление (`asc` или `desc`).',
    'Названия товаров в отсортированном порядке через пробел.',
    r'''int n = int.Parse(Console.ReadLine()!);
var items = new Product[n];
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    items[i] = new Product(p[0], int.Parse(p[1]), int.Parse(p[2]));
}
var q = Console.ReadLine()!.Split(' ');
Comparison<Product> cmp = q[0] switch
{
    "name" => (a, b) => string.CompareOrdinal(a.Name, b.Name),
    "price" => (a, b) => a.Price.CompareTo(b.Price),
    _ => (a, b) => a.Qty.CompareTo(b.Qty)
};
if (q[1] == "desc") { var asc = cmp; cmp = (a, b) => asc(b, a); }
InsertionSort(items, Comparer<Product>.Create(cmp));
Console.WriteLine(string.Join(" ", items.Select(x => x.Name)));

static void InsertionSort<T>(T[] items, IComparer<T> comparer)
{
    for (int i = 1; i < items.Length; i++)
    {
        T cur = items[i];
        int j = i - 1;
        while (j >= 0 && comparer.Compare(items[j], cur) > 0)   // строго больше: равные не обгоняют друг друга
        {
            items[j + 1] = items[j];
            j--;
        }
        items[j + 1] = cur;
    }
}

record Product(string Name, int Price, int Qty);''',
    sort_o, ['4\nmilk 30 2\nbread 20 5\ntea 30 1\nrice 20 5\nprice asc\n',
             '4\nmilk 30 2\nbread 20 5\ntea 30 1\nrice 20 5\nprice desc\n',
             '3\nb 1 1\na 1 1\nc 1 1\nname desc\n',
             gen_sort(30, 'qty', 'asc', NAMES), gen_sort(30, 'name', 'desc', NAMES), gen_sort(2000, 'price', 'desc', NAMES),
             gen_sort(2000, 'qty', 'desc', NAMES), gen_sort(2000, 'name', 'asc', NAMES)],
    samples=2,
    hints=['Устойчивость дает строгое сравнение `> 0` во внутреннем цикле: равный элемент не сдвигается левее.',
           'Убывание: тот же компаратор с переставленными аргументами `(a, b) => asc(b, a)`. Так равные элементы сохраняют порядок.',
           '`Comparer<Product>.Create(...)` превращает лямбду в `IComparer<Product>`.',
           'Названия сравнивай через `string.CompareOrdinal`: посимвольно, без правил языка.'])

def lru_o(s):
    from collections import OrderedDict
    lines = s.split('\n'); cap = int(lines[0]); n = int(lines[1]); d = OrderedDict(); out = []
    for l in lines[2:2 + n]:
        p = l.split()
        if p[0] == 'get':
            k = p[1]
            if k in d: d.move_to_end(k); out.append(d[k])
            else: out.append('-1')
        else:
            k, v = p[1], p[2]
            if k in d: d.move_to_end(k)
            d[k] = v
            if len(d) > cap: d.popitem(last=False)
    return '\n'.join(out) + '\n'

def gen_lru(cap, n, keys):
    cmds = []
    for _ in range(n):
        k = f'k{R13.randint(1, keys)}'
        cmds.append(f'put {k} {R13.randint(1, 10**6)}' if R13.random() < 0.5 else f'get {k}')
    return f'{cap}\n{n}\n' + '\n'.join(cmds) + '\n'

m.problem('lru-cache', 'LRU-кэш', 3,
    'Склад часто запрашивает остатки одних и тех же товаров, и их выгодно держать в кэше на `capacity` записей. '
    'Когда место кончается, выбрасывается запись, которую **дольше всех не использовали** (Least Recently Used).\n\n'
    'Напиши `LruCache<TKey, TValue>` с методами `bool TryGet(TKey key, out TValue value)` и `void Put(TKey key, TValue value)`, '
    'обе операции за O(1). Использованием считаются и `get` найденного ключа, и `put`. '
    '`put` существующего ключа обновляет значение.\n\n'
    'Команды: `put key value` и `get key` (вывести значение или `-1`).',
    'В первой строке `capacity` (1 ≤ capacity ≤ 10⁴), во второй `n` (1 ≤ n ≤ 2·10⁵), далее команды. Ключи и значения без пробелов.',
    'Результаты команд `get`.',
    r'''int cap = int.Parse(Console.ReadLine()!);
int n = int.Parse(Console.ReadLine()!);
var cache = new LruCache<string, string>(cap);
var sb = new System.Text.StringBuilder();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    if (p[0] == "put") cache.Put(p[1], p[2]);
    else sb.AppendLine(cache.TryGet(p[1], out var v) ? v : "-1");
}
Console.Write(sb);

public class LruCache<TKey, TValue> where TKey : notnull
{
    private readonly int _capacity;
    private readonly Dictionary<TKey, LinkedListNode<(TKey Key, TValue Value)>> _map = new();
    private readonly LinkedList<(TKey Key, TValue Value)> _order = new();   // в начале самые свежие

    public LruCache(int capacity) => _capacity = capacity;

    public bool TryGet(TKey key, out TValue value)
    {
        if (_map.TryGetValue(key, out var node))
        {
            _order.Remove(node);
            _order.AddFirst(node);
            value = node.Value.Value;
            return true;
        }
        value = default!;
        return false;
    }

    public void Put(TKey key, TValue value)
    {
        if (_map.TryGetValue(key, out var node))
        {
            _order.Remove(node);
            node.Value = (key, value);
            _order.AddFirst(node);
            return;
        }
        if (_map.Count == _capacity)
        {
            var last = _order.Last!;
            _order.RemoveLast();
            _map.Remove(last.Value.Key);
        }
        _map[key] = _order.AddFirst((key, value));
    }
}''',
    lru_o, ['2\n9\nput a 1\nput b 2\nget a\nput c 3\nget b\nget c\nput a 10\nget a\nget c\n', '1\n3\nget x\nput x 5\nget x\n',
            gen_lru(3, 60, 6), gen_lru(100, 20000, 300), gen_lru(10000, 200000, 20000), gen_lru(50, 200000, 80)],
    hints=['Словарь `key -> узел LinkedList` находит запись за O(1), а список хранит порядок использования.',
           'При каждом использовании перемещай узел в начало списка. Самый старый тогда всегда в конце.',
           'В узле храни и ключ, и значение: при вытеснении из конца списка ключ нужен, чтобы удалить запись из словаря.',
           'Это LeetCode #146 LRU Cache (Medium), классическая задача на собеседованиях.'])

def cnt_o(s):
    lines = s.split('\n'); n = int(lines[0]); rows = [l.split() for l in lines[1:1 + n]]
    key = lines[1 + n].strip(); idx = 1 if key == 'category' else 2
    c = {}
    for r in rows: c[r[idx]] = c.get(r[idx], 0) + 1
    items = sorted(c.items(), key=lambda kv: (-kv[1], [ord(ch) for ch in kv[0]]))
    return ''.join(f'{k}: {v}\n' for k, v in items)

def gen_cnt(n, key):
    cats = ['dairy', 'bakery', 'drinks', 'frozen', 'snacks', 'fruit']
    sups = ['alpha', 'beta', 'gamma', 'delta']
    rows = [f'item{i} {R13.choice(cats)} {R13.choice(sups)}' for i in range(n)]
    return f'{n}\n' + '\n'.join(rows) + f'\n{key}\n'

m.problem('count-by', 'Подсчет по ключу', 2,
    'Напиши обобщенный метод\n\n'
    '```csharp\nstatic Dictionary<TKey, int> CountBy<T, TKey>(IEnumerable<T> items, Func<T, TKey> keySelector)\n```\n\n'
    'который считает, сколько элементов приходится на каждый ключ. С его помощью посчитай товары по категориям '
    'или по поставщикам. Готовые `GroupBy` и `CountBy` из LINQ не используй.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵). Далее `n` строк `название категория поставщик`. '
    'В последней строке `category` или `supplier`.',
    'Строки `ключ: количество`, отсортированные по убыванию количества, при равенстве по ключу (посимвольно).',
    r'''int n = int.Parse(Console.ReadLine()!);
var items = new List<Item>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine()!.Split(' ');
    items.Add(new Item(p[0], p[1], p[2]));
}
var by = Console.ReadLine()!.Trim();
var counts = by == "category" ? CountBy(items, x => x.Category) : CountBy(items, x => x.Supplier);
foreach (var kv in counts.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key, StringComparer.Ordinal))
    Console.WriteLine($"{kv.Key}: {kv.Value}");

static Dictionary<TKey, int> CountBy<T, TKey>(IEnumerable<T> items, Func<T, TKey> keySelector) where TKey : notnull
{
    var result = new Dictionary<TKey, int>();
    foreach (var item in items)
    {
        var key = keySelector(item);
        result[key] = result.GetValueOrDefault(key) + 1;
    }
    return result;
}

record Item(string Name, string Category, string Supplier);''',
    cnt_o, ['5\nmilk dairy alpha\nkefir dairy beta\nbread bakery alpha\ncola drinks alpha\nbun bakery gamma\ncategory\n',
            '5\nmilk dairy alpha\nkefir dairy beta\nbread bakery alpha\ncola drinks alpha\nbun bakery gamma\nsupplier\n',
            gen_cnt(40, 'category'), gen_cnt(100000, 'supplier'), gen_cnt(100000, 'category')],
    hints=['`Func<T, TKey>` это "функция, которая из элемента достает ключ". Вызывай ее как обычный метод: `keySelector(item)`.',
           '`result.GetValueOrDefault(key) + 1` работает и для нового ключа: вернет 0.',
           'Для словаря с ключом `TKey` нужно ограничение `where TKey : notnull`.'])

def page_o(s):
    lines = s.split('\n'); n = int(lines[0]); names = lines[1].split(); q = int(lines[2]); out = []
    for l in lines[3:3 + q]:
        p, size = map(int, l.split())
        total = (n + size - 1) // size
        chunk = names[(p - 1) * size:p * size] if p <= total else []
        out.append(f'Страница {p} из {total}: ' + (', '.join(chunk) if chunk else 'пусто'))
    return '\n'.join(out) + '\n'

def gen_page(n, q):
    names = [f'item{i}' for i in range(1, n + 1)]
    qs = []
    for _ in range(q):
        size = R13.randint(1, max(1, n // 2) + 3)
        total = (n + size - 1) // size
        qs.append(f'{R13.randint(1, total + 2)} {size}')
    return f'{n}\n' + ' '.join(names) + f'\n{q}\n' + '\n'.join(qs) + '\n'

m.problem('paging', 'Постраничный вывод Page<T>', 1,
    'Каталог склада показывают по страницам. Сделай обобщенный класс `Page<T>` со свойствами `Items` (элементы страницы), '
    '`Number` (номер страницы) и `TotalPages`, и метод, который строит страницу из списка: '
    '`static Page<T> GetPage<T>(IReadOnlyList<T> all, int number, int size)`. Страницы нумеруются с 1.',
    'В первой строке `n` (1 ≤ n ≤ 1000), во второй `n` названий через пробел. В третьей `q` (1 ≤ q ≤ 1000), '
    'далее `q` строк `номер размер` (номер от 1, размер от 1 до 1000).',
    'Для каждого запроса `Страница p из t: a, b, c`. Если страницы с таким номером нет, вместо списка `пусто`.',
    r'''int n = int.Parse(Console.ReadLine()!);
var names = Console.ReadLine()!.Split(' ');
int q = int.Parse(Console.ReadLine()!);
var sb = new System.Text.StringBuilder();
for (int i = 0; i < q; i++)
{
    var p = Console.ReadLine()!.Split(' ').Select(int.Parse).ToArray();
    var page = GetPage(names, p[0], p[1]);
    sb.AppendLine($"Страница {page.Number} из {page.TotalPages}: " +
                  (page.Items.Count == 0 ? "пусто" : string.Join(", ", page.Items)));
}
Console.Write(sb);

static Page<T> GetPage<T>(IReadOnlyList<T> all, int number, int size)
{
    int total = (all.Count + size - 1) / size;            // деление с округлением вверх
    var items = new List<T>();
    for (int i = (number - 1) * size; i < Math.Min(all.Count, number * size); i++) items.Add(all[i]);
    return new Page<T>(items, number, total);
}

public record Page<T>(IReadOnlyList<T> Items, int Number, int TotalPages);''',
    page_o, ['5\nmilk bread tea rice salt\n4\n1 2\n3 2\n4 2\n1 10\n', '1\nsolo\n2\n1 1\n2 1\n', gen_page(30, 30), gen_page(1000, 1000)],
    hints=['Количество страниц: `(n + size - 1) / size`, это деление с округлением вверх без `double`.',
           'Первый элемент страницы `p` имеет индекс `(p - 1) * size`.',
           'Record тоже бывает обобщенным: `public record Page<T>(IReadOnlyList<T> Items, int Number, int TotalPages);`.'])
