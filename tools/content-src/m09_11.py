from framework import *
import math

ML = 'https://learn.microsoft.com/ru-ru/dotnet/csharp'
MT = 'https://metanit.com/sharp/tutorial'

# =====================================================================
m = Module(9, 'oop', 'Классы и ООП', 'Классы, свойства, конструкторы, наследование, интерфейсы')

m.lesson('l1', 'Классы и объекты', r'''
Класс это **чертеж**, а объект это **дом, построенный по чертежу**. По одному чертежу можно построить много домов:
у всех одинаковое устройство, но у каждого свой цвет стен и свои жильцы.

```csharp
var cat = new Cat("Мурка", 3);   // построили объект по чертежу
cat.Meow();
cat.Age = 4;
Console.WriteLine($"{cat.Name}, {cat.Age} года");

class Cat
{
    public string Name { get; }          // свойство только для чтения
    public int Age { get; set; }         // свойство для чтения и записи

    public Cat(string name, int age)     // конструктор: вызывается при new
    {
        Name = name;
        Age = age;
    }

    public void Meow() => Console.WriteLine($"{Name}: мяу!");
}
```

В программе с инструкциями верхнего уровня **классы пишутся ниже** основного кода.

## Из чего состоит класс

| Член | Зачем | Пример |
|---|---|---|
| поле | данные внутри объекта | `private int balance;` |
| свойство | "умное поле" с контролем доступа | `public int Age { get; set; }` |
| конструктор | начальная настройка объекта | `public Cat(string name)` |
| метод | действие объекта | `public void Meow()` |

## Инкапсуляция

Объект сам отвечает за правильность своих данных. Снаружи нельзя напрямую испортить баланс счета,
можно только вызвать методы, которые проверяют правила:

```csharp
var acc = new BankAccount();
acc.Deposit(100);
Console.WriteLine(acc.Withdraw(500));  // False: не хватает денег
Console.WriteLine(acc.Balance);        // 100

class BankAccount
{
    public decimal Balance { get; private set; }   // читать можно всем, менять только самому классу

    public void Deposit(decimal amount)
    {
        if (amount <= 0) throw new ArgumentException("Сумма должна быть положительной");
        Balance += amount;
    }

    public bool Withdraw(decimal amount)
    {
        if (amount > Balance) return false;
        Balance -= amount;
        return true;
    }
}
```

`public` виден всем, `private` только внутри класса (по умолчанию члены класса `private`).

## static

`static` члены принадлежат **классу**, а не объекту: `Math.Sqrt`, `Console.WriteLine`. Для их вызова
объект не нужен.

## ToString

Если переопределить `ToString`, объект будет красиво печататься:

```csharp
var p = new Point(3, 4);
Console.WriteLine(p);   // (3, 4)

class Point
{
    public int X { get; }
    public int Y { get; }
    public Point(int x, int y) { X = x; Y = y; }
    public override string ToString() => $"({X}, {Y})";
}
```

> **Частая ошибка новичка.** Объявить переменную и забыть `new`: `Cat c; c.Meow();` не скомпилируется,
> а поле класса `Cat c;` без `new` будет `null`, и вызов упадет с `NullReferenceException`.
> Вторая ошибка: делать все поля `public` и менять их откуда угодно. Так теряется контроль над данными.

## Проверь себя

Чем `public int Age { get; private set; }` отличается от `public int Age;`?

<details><summary>Ответ</summary>

Первое: свойство, которое снаружи можно только читать, а менять может только сам класс. Второе: открытое поле,
которое кто угодно может присвоить любым значением, в том числе неправильным.

</details>
''', links=[
    ('Microsoft Learn: Объектно-ориентированное программирование', f'{ML}/fundamentals/object-oriented/'),
    ('Metanit: Классы и объекты', f'{MT}/3.1.php'),
    ('Metanit: Конструкторы', f'{MT}/3.35.php'),
    ('Metanit: Свойства', f'{MT}/3.4.php'),
    ('Metanit: Модификаторы доступа', f'{MT}/3.2.php'),
])

m.lesson('l2', 'Наследование, полиморфизм, интерфейсы', r'''
В зоопарке есть общее понятие "животное": у всех есть имя, все издают звук. Но звук у каждого свой.
**Наследование** позволяет описать общее один раз, а **полиморфизм** позволяет каждому наследнику
сделать по-своему.

## Наследование и virtual/override

```csharp
Animal[] zoo = { new Dog("Рекс"), new Cat("Мурка"), new Animal("Нечто") };
foreach (Animal a in zoo)
    a.Speak();             // у каждого свой вариант

class Animal
{
    public string Name { get; }
    public Animal(string name) => Name = name;
    public virtual string Sound() => "...";        // virtual: наследники могут переопределить
    public void Speak() => Console.WriteLine($"{Name}: {Sound()}");
}

class Dog : Animal                                  // Dog наследует Animal
{
    public Dog(string name) : base(name) { }        // base: вызвать конструктор родителя
    public override string Sound() => "Гав";        // override: свой вариант
}

class Cat : Animal
{
    public Cat(string name) : base(name) { }
    public override string Sound() => "Мяу";
}
```

Переменная типа `Animal` может хранить `Dog` или `Cat`, и вызов `Sound()` выберет нужную версию
**во время выполнения**. Это и есть полиморфизм.

## Абстрактные классы

Если "просто животное" создавать не нужно, класс делают `abstract`, а метод без реализации тоже `abstract`:

```csharp
Shape s = new Circle(2);
Console.WriteLine(s);   // Circle: 12.57

abstract class Shape
{
    public abstract double Area();                  // наследник обязан реализовать
    public override string ToString() => $"{GetType().Name}: {Area():F2}";
}

class Circle : Shape
{
    public double R { get; }
    public Circle(double r) => R = r;
    public override double Area() => Math.PI * R * R;
}
```

## Интерфейсы

Интерфейс это **договор**: "кто меня реализует, тот умеет вот это". Класс наследует только один класс,
но может реализовать много интерфейсов.

```csharp
IPayable[] items = { new Salary(1000), new Invoice(250) };
decimal total = 0;
foreach (var i in items) total += i.GetAmount();
Console.WriteLine(total);

interface IPayable
{
    decimal GetAmount();
}

class Salary : IPayable
{
    private readonly decimal _amount;
    public Salary(decimal a) => _amount = a;
    public decimal GetAmount() => _amount;
}

class Invoice : IPayable
{
    private readonly decimal _sum;
    public Invoice(decimal s) => _sum = s;
    public decimal GetAmount() => _sum;
}
```

## record: класс для данных

Для простых "контейнеров данных" есть `record`: конструктор, свойства, сравнение по значению и `ToString` готовы сразу.

```csharp
var a = new Student("Max", 95);
var b = new Student("Max", 95);
Console.WriteLine(a == b);  // True: сравнение по значениям
Console.WriteLine(a);       // Student { Name = Max, Score = 95 }

record Student(string Name, int Score);
```

> **Частая ошибка новичка.** Написать в наследнике метод с тем же именем **без** `override`
> (и без `virtual` в родителе). Тогда это не переопределение, а сокрытие: через переменную типа
> родителя вызовется старая версия, и полиморфизм "не работает". Компилятор предупредит CS0108/CS0114.

## Проверь себя

Почему в массиве `Animal[] zoo` можно хранить и `Dog`, и `Cat`?

<details><summary>Ответ</summary>

Потому что `Dog` и `Cat` наследуют `Animal`, то есть каждый из них "является" животным. Переменная базового
типа может ссылаться на объект любого наследника.

</details>
''', links=[
    ('Metanit: Наследование', f'{MT}/3.7.php'),
    ('Metanit: Виртуальные методы и свойства', f'{MT}/3.19.php'),
    ('Metanit: Абстрактные классы', f'{MT}/3.8.php'),
    ('Metanit: Интерфейсы', f'{MT}/3.9.php'),
    ('Metanit: Records', f'{MT}/3.51.php'),
])

OOP_STARTER = '''// Основной код здесь, классы ниже

'''

def bank_o(s):
    t = s.split('\n'); q = int(t[0]); bal = 0; out = []
    for i in range(q):
        c = t[1+i].split()
        if c[0] == 'deposit': bal += int(c[1]); out.append('OK')
        elif c[0] == 'withdraw':
            x = int(c[1])
            if x > bal: out.append('Insufficient funds')
            else: bal -= x; out.append('OK')
        else: out.append(str(bal))
    return '\n'.join(out) + '\n'
def gen_bank(q):
    lines = [str(q)]
    for _ in range(q):
        r = R.random()
        lines.append(f"deposit {R.randint(1, 10**6)}" if r < 0.4 else f"withdraw {R.randint(1, 2*10**6)}" if r < 0.8 else 'balance')
    return '\n'.join(lines) + '\n'
m.problem('bank', 'Банковский счет', 1,
    'Напиши класс `BankAccount` с методами `Deposit`, `Withdraw` и свойством `Balance`. Обработай команды:\n\n'
    '* `deposit x` положить x на счет, вывести `OK`;\n'
    '* `withdraw x` снять x, если денег хватает (вывести `OK`), иначе вывести `Insufficient funds` и ничего не менять;\n'
    '* `balance` вывести текущий баланс.\n\n'
    'Изначально на счете 0.',
    'В первой строке количество команд `q` (1 ≤ q ≤ 10⁵), далее команды. Суммы целые, от 1 до 10⁶.',
    'Результат каждой команды в отдельной строке.',
    '''int q = int.Parse(Console.ReadLine());
var account = new BankAccount();
var sb = new System.Text.StringBuilder();
for (int i = 0; i < q; i++)
{
    var c = Console.ReadLine().Split(' ');
    switch (c[0])
    {
        case "deposit":
            account.Deposit(long.Parse(c[1]));
            sb.AppendLine("OK");
            break;
        case "withdraw":
            sb.AppendLine(account.Withdraw(long.Parse(c[1])) ? "OK" : "Insufficient funds");
            break;
        case "balance":
            sb.AppendLine(account.Balance.ToString());
            break;
    }
}
Console.Write(sb);

class BankAccount
{
    public long Balance { get; private set; }

    public void Deposit(long amount) => Balance += amount;

    public bool Withdraw(long amount)
    {
        if (amount > Balance) return false;
        Balance -= amount;
        return true;
    }
}''',
    bank_o, ['5\ndeposit 100\nwithdraw 30\nbalance\nwithdraw 100\nbalance\n', '1\nbalance\n', gen_bank(30), gen_bank(100000)],
    starter=OOP_STARTER,
    hints=['Начни с класса: `class BankAccount { public long Balance { get; private set; } ... }`.',
           '`Withdraw` удобно сделать `bool`: `true`, если снятие прошло.',
           '10⁵ пополнений по 10⁶ дают 10¹¹: баланс в `long`.'])

def pt_o(s):
    x1, y1, x2, y2 = map(float, s.split()); return f"{math.hypot(x2-x1, y2-y1):.6f}\n"
m.problem('point', 'Расстояние между точками', 1,
    'Создай класс `Point` со свойствами `X`, `Y` и методом `double DistanceTo(Point other)`. '
    'Найди расстояние между двумя точками по формуле √((x₂−x₁)² + (y₂−y₁)²).',
    'Четыре дробных числа `x1 y1 x2 y2` через пробел (по модулю до 10⁴).',
    'Расстояние. Ответ принимается с точностью 10⁻⁶.',
    '''double[] v = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(double.Parse).ToArray();
var a = new Point(v[0], v[1]);
var b = new Point(v[2], v[3]);
Console.WriteLine(a.DistanceTo(b).ToString("F6"));

class Point
{
    public double X { get; }
    public double Y { get; }

    public Point(double x, double y)
    {
        X = x;
        Y = y;
    }

    public double DistanceTo(Point other)
    {
        double dx = other.X - X, dy = other.Y - Y;
        return Math.Sqrt(dx * dx + dy * dy);
    }
}''',
    pt_o, ['0 0 3 4', '1 1 1 1', '-1.5 2.5 3.5 -2.5', '10000 10000 -10000 -10000', f"{R.uniform(-1e4,1e4):.3f} {R.uniform(-1e4,1e4):.3f} {R.uniform(-1e4,1e4):.3f} {R.uniform(-1e4,1e4):.3f}"],
    checker='float', eps=1e-6, starter=OOP_STARTER,
    hints=['`Math.Sqrt` для корня.', 'Выводи с запасом знаков, например `ToString("F6")`.'])

def shapes_o(s):
    t = s.split('\n'); n = int(t[0]); tot = 0; best = None; bt = ''
    for i in range(n):
        c = t[1+i].split()
        if c[0] == 'circle': a = math.pi * float(c[1])**2
        elif c[0] == 'rect': a = float(c[1]) * float(c[2])
        else:
            x, y, z = map(float, c[1:]); p = (x+y+z)/2; a = math.sqrt(max(0, p*(p-x)*(p-y)*(p-z)))
        tot += a
        if best is None or a > best: best = a; bt = c[0]
    return f"{tot:.6f}\n{bt}\n"
def gen_shapes(n):
    lines = [str(n)]
    for _ in range(n):
        k = R.choice(['circle', 'rect', 'triangle'])
        if k == 'circle': lines.append(f"circle {R.randint(1, 1000)}")
        elif k == 'rect': lines.append(f"rect {R.randint(1, 1000)} {R.randint(1, 1000)}")
        else:
            a, b = R.randint(1, 1000), R.randint(1, 1000); c = R.randint(abs(a-b)+1, a+b-1); lines.append(f"triangle {a} {b} {c}")
    return '\n'.join(lines) + '\n'
m.problem('shapes', 'Фигуры', 2,
    'Даны фигуры трех видов: `circle r` (круг радиуса r), `rect a b` (прямоугольник), `triangle a b c` (треугольник по трем сторонам, '
    'площадь по формуле Герона: p = (a+b+c)/2, S = √(p(p−a)(p−b)(p−c))).\n\n'
    'Сделай абстрактный класс `Shape` с методом `double Area()` и три наследника. Выведи суммарную площадь всех фигур '
    'и вид фигуры с наибольшей площадью (первой из таких).',
    'В первой строке `n` (1 ≤ n ≤ 10⁴), далее `n` строк с фигурами. Все размеры целые от 1 до 1000, треугольники существуют.',
    'В первой строке суммарная площадь (точность 10⁻⁶), во второй вид фигуры: `circle`, `rect` или `triangle`.',
    '''int n = int.Parse(Console.ReadLine());
var shapes = new List<Shape>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine().Split(' ');
    double[] v = p.Skip(1).Select(double.Parse).ToArray();
    Shape s = p[0] switch
    {
        "circle" => new Circle(v[0]),
        "rect" => new Rect(v[0], v[1]),
        _ => new Triangle(v[0], v[1], v[2]),
    };
    shapes.Add(s);
}
double total = 0;
Shape best = shapes[0];
foreach (var s in shapes)
{
    total += s.Area();
    if (s.Area() > best.Area()) best = s;
}
Console.WriteLine(total.ToString("F6"));
Console.WriteLine(best.Kind);

abstract class Shape
{
    public abstract string Kind { get; }
    public abstract double Area();
}

class Circle : Shape
{
    private readonly double _r;
    public Circle(double r) => _r = r;
    public override string Kind => "circle";
    public override double Area() => Math.PI * _r * _r;
}

class Rect : Shape
{
    private readonly double _a, _b;
    public Rect(double a, double b) { _a = a; _b = b; }
    public override string Kind => "rect";
    public override double Area() => _a * _b;
}

class Triangle : Shape
{
    private readonly double _a, _b, _c;
    public Triangle(double a, double b, double c) { _a = a; _b = b; _c = c; }
    public override string Kind => "triangle";
    public override double Area()
    {
        double p = (_a + _b + _c) / 2;
        return Math.Sqrt(p * (p - _a) * (p - _b) * (p - _c));
    }
}''',
    shapes_o, ['3\ncircle 1\nrect 2 3\ntriangle 3 4 5\n', '1\nrect 1 1\n', '2\ntriangle 5 5 5\ncircle 2\n', gen_shapes(50), gen_shapes(10000)],
    checker='float', eps=1e-6, starter=OOP_STARTER,
    hints=['`abstract class Shape { public abstract double Area(); }` и наследники с `override`.',
           'Тип фигуры можно хранить в свойстве `Kind`, которое тоже переопределяет каждый наследник.',
           'Создание объекта по слову удобно делать `switch`-выражением.'])

def stud_o(s):
    t = s.split('\n'); n = int(t[0]); a = []
    for i in range(n):
        nm, sc = t[1+i].split(); a.append((nm, int(sc)))
    a.sort(key=lambda x: (-x[1], x[0]))
    return ''.join(f"{nm} {sc}\n" for nm, sc in a)
def gen_stud(n):
    return f"{n}\n" + ''.join(f"{''.join(R.choice('abcdefgh') for _ in range(R.randint(2, 6))).capitalize()} {R.randint(0, 100)}\n" for _ in range(n))
m.problem('students', 'Рейтинг студентов', 2,
    'Отсортируй студентов по убыванию баллов, а при равных баллах по имени (в обычном порядке символов). '
    'Используй `record Student(string Name, int Score)` или свой класс.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵), далее `n` строк `имя баллы`. Имена из латинских букв, баллы от 0 до 100.',
    '`n` строк в отсортированном порядке, в формате `имя баллы`.',
    '''int n = int.Parse(Console.ReadLine());
var students = new List<Student>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine().Split(' ');
    students.Add(new Student(p[0], int.Parse(p[1])));
}
students.Sort((a, b) =>
    a.Score != b.Score ? b.Score.CompareTo(a.Score) : string.CompareOrdinal(a.Name, b.Name));

var sb = new System.Text.StringBuilder();
foreach (var s in students)
    sb.AppendLine($"{s.Name} {s.Score}");
Console.Write(sb);

record Student(string Name, int Score);''',
    stud_o, ['4\nMax 90\nAnna 95\nBob 90\nEve 70\n', '1\nSolo 0\n', '3\nb 5\na 5\nB 5\n', gen_stud(100), gen_stud(100000)],
    starter=OOP_STARTER,
    hints=['`List<Student>.Sort` принимает функцию сравнения `(a, b) => ...`, которая возвращает отрицательное число, 0 или положительное.',
           'Сначала сравни баллы в обратном порядке: `b.Score.CompareTo(a.Score)`. Если равны, имена: `string.CompareOrdinal(a.Name, b.Name)`.',
           'Можно и через LINQ: `OrderByDescending(s => s.Score).ThenBy(s => s.Name, StringComparer.Ordinal)`.'])

def frac_o(s):
    from fractions import Fraction
    a, b = s.split(); f = Fraction(a) + Fraction(b)
    return f"{f.numerator}/{f.denominator}\n"
def rf(): return f"{R.randint(1, 10**4)}/{R.randint(1, 10**4)}"
m.problem('fractions', 'Сложение дробей', 2,
    'Создай класс `Fraction` (числитель, знаменатель) с методом сложения и сокращением через НОД. '
    'Сложи две дроби и выведи результат в виде несократимой дроби `p/q` (даже если q = 1).',
    'Две дроби вида `a/b c/d` через пробел (1 ≤ a, b, c, d ≤ 10⁹).',
    'Сумма в виде `p/q`.',
    '''var parts = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
var sum = Fraction.Parse(parts[0]).Add(Fraction.Parse(parts[1]));
Console.WriteLine(sum);

class Fraction
{
    public long Num { get; }
    public long Den { get; }

    public Fraction(long num, long den)
    {
        long g = Gcd(num, den);
        Num = num / g;
        Den = den / g;
    }

    public static Fraction Parse(string s)
    {
        var p = s.Split('/');
        return new Fraction(long.Parse(p[0]), long.Parse(p[1]));
    }

    public Fraction Add(Fraction o) => new Fraction(Num * o.Den + o.Num * Den, Den * o.Den);

    public override string ToString() => $"{Num}/{Den}";

    static long Gcd(long a, long b)
    {
        while (b != 0) (a, b) = (b, a % b);
        return a;
    }
}''',
    frac_o, ['1/2 1/3', '1/2 1/2', '2/4 3/6', '1/1 1/1', '7/10 3/10', '1000000000/1 1000000000/1', '999999999/1000000000 1/1000000000',
             '123456/7890 98765/4321', f"{rf()} {rf()}", f"{rf()} {rf()}"],
    starter=OOP_STARTER,
    hints=['a/b + c/d = (a·d + c·b) / (b·d).', 'Сокращай в конструкторе: подели числитель и знаменатель на их НОД (алгоритм Евклида из модуля про циклы).',
           'Произведения до 10¹⁸: используй `long`. Знаменатели после сокращения ≤ 10⁹, так что `b·d ≤ 10¹⁸` влезает.'])

SOUNDS = {'dog': 'Woof', 'cat': 'Meow', 'cow': 'Moo', 'duck': 'Quack'}
m.problem('animals', 'Голоса животных', 1,
    'Создай интерфейс `IAnimal` со свойством `Name` и методом `string Speak()`, и классы `Dog`, `Cat`, `Cow`, `Duck`, '
    'которые его реализуют. По списку животных выведи для каждого строку `name: sound`.\n\n'
    'Звуки: dog `Woof`, cat `Meow`, cow `Moo`, duck `Quack`.',
    'В первой строке `n` (1 ≤ n ≤ 100), далее `n` строк с видами: `dog`, `cat`, `cow` или `duck`.',
    '`n` строк вида `dog: Woof`.',
    '''int n = int.Parse(Console.ReadLine());
var animals = new List<IAnimal>();
for (int i = 0; i < n; i++)
{
    IAnimal a = Console.ReadLine().Trim() switch
    {
        "dog" => new Dog(),
        "cat" => new Cat(),
        "cow" => new Cow(),
        _ => new Duck(),
    };
    animals.Add(a);
}
foreach (var a in animals)
    Console.WriteLine($"{a.Name}: {a.Speak()}");

interface IAnimal
{
    string Name { get; }
    string Speak();
}

class Dog : IAnimal { public string Name => "dog"; public string Speak() => "Woof"; }
class Cat : IAnimal { public string Name => "cat"; public string Speak() => "Meow"; }
class Cow : IAnimal { public string Name => "cow"; public string Speak() => "Moo"; }
class Duck : IAnimal { public string Name => "duck"; public string Speak() => "Quack"; }''',
    lambda s: ''.join(f"{a}: {SOUNDS[a]}\n" for a in s.split()[1:]),
    ['3\ndog\ncat\ncow\n', '1\nduck\n', '100\n' + '\n'.join(R.choice(list(SOUNDS)) for _ in range(100)) + '\n'],
    starter=OOP_STARTER,
    hints=['Интерфейс: `interface IAnimal { string Name { get; } string Speak(); }`.',
           'Список `List<IAnimal>` может хранить объекты любых классов, реализующих интерфейс.'])

# =====================================================================
m = Module(10, 'linq', 'Лямбды и LINQ', 'Func, лямбда-выражения, Where, Select, OrderBy, GroupBy')

m.lesson('l1', 'Лямбды и LINQ', r'''
LINQ похож на **конвейер на фабрике**: детали едут по ленте, и на каждом посту с ними что-то делают.
Один пост отбрасывает брак (`Where`), другой красит (`Select`), третий раскладывает по порядку (`OrderBy`).
Ты описываешь посты, а не пишешь циклы вручную.

## Лямбда-выражения

Лямбда это короткая безымянная функция: `x => x * 2` читается "x переходит в x умножить на 2".

```csharp
Func<int, int> twice = x => x * 2;        // принимает int, возвращает int
Func<int, int, int> add = (a, b) => a + b;
Func<string, bool> isLong = s => s.Length > 5;
Action<string> hello = name => Console.WriteLine($"Привет, {name}");

Console.WriteLine(twice(21));      // 42
Console.WriteLine(add(2, 3));      // 5
hello("Max");
```

## Основные операции LINQ

```csharp
int[] nums = { 5, 3, 8, 1, 9, 2, 8 };

var evens = nums.Where(x => x % 2 == 0);          // фильтр: 8 2 8
var squares = nums.Select(x => x * x);            // преобразование: 25 9 64 ...
var sorted = nums.OrderBy(x => x);                // сортировка: 1 2 3 5 8 8 9
var desc = nums.OrderByDescending(x => x);
var distinct = nums.Distinct();                   // без повторов
var top3 = nums.OrderByDescending(x => x).Take(3); // 9 8 8

Console.WriteLine(string.Join(" ", evens));
Console.WriteLine(nums.Sum());       // 36
Console.WriteLine(nums.Max());       // 9
Console.WriteLine(nums.Average());   // 5.142857...
Console.WriteLine(nums.Count(x => x > 4));   // 4
Console.WriteLine(nums.Any(x => x > 8));     // True
Console.WriteLine(nums.All(x => x > 0));     // True
Console.WriteLine(nums.First(x => x > 6));   // 8
```

Операции **соединяются в цепочку**:

```csharp
string[] words = { "apple", "kiwi", "banana", "fig", "cherry" };
var result = words
    .Where(w => w.Length > 3)
    .OrderBy(w => w.Length)
    .ThenBy(w => w)
    .Select(w => w.ToUpper());
Console.WriteLine(string.Join(", ", result));   // KIWI, APPLE, BANANA, CHERRY
```

## Группировка

```csharp
string[] words = { "cat", "dog", "apple", "ant", "banana" };
var byFirst = words.GroupBy(w => w[0]).OrderBy(g => g.Key);
foreach (var g in byFirst)
    Console.WriteLine($"{g.Key}: {string.Join(" ", g)}  (всего {g.Count()})");
```

`GroupBy` дает группы: у каждой есть `Key` и сами элементы, по ним тоже можно делать `Count()`, `Sum()`, `Average()`.

## Синтаксис запросов

То же самое можно писать в стиле SQL, но в реальном коде чаще встречаются методы:

```csharp
int[] nums = { 5, 3, 8, 1 };
var q = from x in nums
        where x > 2
        orderby x
        select x * 10;
Console.WriteLine(string.Join(" ", q));  // 30 50 80
```

> **Частая ошибка новичка: отложенное выполнение.** `var q = list.Where(...)` еще ничего не посчитал, это
> только "рецепт". Он выполняется при переборе, и **каждый раз заново**. Если список потом изменился,
> результат тоже изменится. Чтобы зафиксировать результат, добавь `.ToList()` или `.ToArray()`.
> Вторая ловушка: `First()` на пустой последовательности бросает исключение, а `FirstOrDefault()` вернет значение по умолчанию.

## Проверь себя

Что выведет `new[] { 1, 2, 3, 4 }.Where(x => x % 2 == 1).Select(x => x * 10).Sum()`?

<details><summary>Ответ</summary>

`40`: нечетные 1 и 3, умноженные на 10 дают 10 и 30, сумма 40.

</details>
''', links=[
    ('Microsoft Learn: LINQ', f'{ML}/linq/'),
    ('Metanit: Лямбды', f'{MT}/3.16.php'),
    ('Metanit: Основы LINQ', f'{MT}/15.1.php'),
    ('Metanit: Фильтрация', f'{MT}/15.2.php'),
    ('Metanit: Сортировка', f'{MT}/15.3.php'),
    ('Metanit: Группировка', f'{MT}/15.6.php'),
    ('Metanit: Агрегатные операции', f'{MT}/15.5.php'),
])

LINQ_STARTER = '''// Попробуй решить одной цепочкой LINQ

'''
def arr_input(xs): return f"{len(xs)}\n{line(xs)}\n"

def esq_o(s):
    a = [int(x) for x in s.split()[1:] if int(x) % 2 == 0]
    r = sorted(x*x for x in a); return (line(r) if r else 'NONE') + '\n'
m.problem('even-squares', 'Квадраты четных', 1,
    'Выбери из массива четные числа, возведи их в квадрат и выведи по возрастанию. Если четных нет, выведи `NONE`. '
    'Реши через `Where`, `Select`, `OrderBy`.',
    'В первой строке `n`, во второй `n` целых чисел (1 ≤ n ≤ 10⁵, по модулю до 10⁴).',
    'Квадраты через пробел или `NONE`.',
    '''Console.ReadLine();
var result = Console.ReadLine()
    .Split(' ', StringSplitOptions.RemoveEmptyEntries)
    .Select(int.Parse)
    .Where(x => x % 2 == 0)
    .Select(x => (long)x * x)
    .OrderBy(x => x)
    .ToList();
Console.WriteLine(result.Count > 0 ? string.Join(" ", result) : "NONE");''',
    esq_o, [arr_input([1, 2, 3, 4, -6]), arr_input([1, 3, 5]), arr_input([0]), arr_input(ints(100000, -10**4, 10**4))],
    starter=LINQ_STARTER)

def top3_o(s):
    a = sorted(set(map(int, s.split()[1:])), reverse=True)[:3]; return line(a) + '\n'
m.problem('top3', 'Три лучших результата', 1,
    'Выведи три самых больших **различных** значения массива по убыванию. Если различных значений меньше трех, выведи все.',
    'В первой строке `n`, во второй `n` целых чисел (1 ≤ n ≤ 10⁵).',
    'До трех чисел через пробел.',
    '''Console.ReadLine();
var top = Console.ReadLine()
    .Split(' ', StringSplitOptions.RemoveEmptyEntries)
    .Select(int.Parse)
    .Distinct()
    .OrderByDescending(x => x)
    .Take(3);
Console.WriteLine(string.Join(" ", top));''',
    top3_o, [arr_input([5, 1, 9, 9, 7, 3]), arr_input([4, 4]), arr_input([1]), arr_input(ints(100000, -10**9, 10**9))],
    starter=LINQ_STARTER, hints=['`Distinct()`, потом `OrderByDescending`, потом `Take(3)`.'])

def gl_o(s):
    w = s.split(); seen = [];
    for x in w:
        if x not in seen: seen.append(x)
    groups = {}
    for x in seen: groups.setdefault(len(x), []).append(x)
    return ''.join(f"{k}: {line(groups[k])}\n" for k in sorted(groups))
m.problem('group-length', 'Группы по длине', 2,
    'Сгруппируй различные слова по длине. Для каждой длины по возрастанию выведи строку `длина: слова`, '
    'где слова идут в порядке первого появления в тексте.',
    'Одна строка слов из строчных латинских букв через пробел (до 10⁴ слов).',
    'Строки вида `3: cat dog`.',
    '''var groups = Console.ReadLine()
    .Split(' ', StringSplitOptions.RemoveEmptyEntries)
    .Distinct()
    .GroupBy(w => w.Length)
    .OrderBy(g => g.Key);
foreach (var g in groups)
    Console.WriteLine($"{g.Key}: {string.Join(" ", g)}");''',
    gl_o, ['cat apple dog banana cat kiwi', 'a', 'bb aa bb cc a', ' '.join(R.choice('the quick brown fox jumps over lazy dog code sharp linq select where'.split()) for _ in range(10000))],
    starter=LINQ_STARTER,
    hints=['`Distinct` сохраняет порядок первого появления. Потом `GroupBy(w => w.Length)` и `OrderBy(g => g.Key)`.'])

def stats_o(s):
    a = list(map(int, s.split()[1:])); return f"{len(a)} {sum(a)} {min(a)} {max(a)} {sum(a)/len(a):.2f}\n"
m.problem('stats', 'Статистика', 1,
    'Выведи через пробел: количество чисел, сумму, минимум, максимум и среднее (с двумя знаками после точки). '
    'Для каждого значения есть готовый метод LINQ.',
    'В первой строке `n`, во второй `n` целых чисел (1 ≤ n ≤ 10⁵, по модулю до 10⁹).',
    'Пять чисел через пробел. Среднее проверяется с точностью 0.01.',
    '''Console.ReadLine();
long[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(long.Parse).ToArray();
Console.WriteLine($"{a.Length} {a.Sum()} {a.Min()} {a.Max()} {a.Average():F2}");''',
    stats_o, [arr_input([1, 2, 3, 4]), arr_input([-5]), arr_input([10**9] * 3), arr_input(ints(100000, -10**9, 10**9))],
    checker='float', eps=0.006, starter=LINQ_STARTER,
    hints=['`Count()` (или `Length`), `Sum()`, `Min()`, `Max()`, `Average()`.', 'Сумма до 10¹⁴: читай числа как `long`, иначе `Sum()` переполнится.'])

def grp_o(s):
    t = s.split('\n'); n = int(t[0]); g = {}
    for i in range(n):
        nm, sc = t[1+i].split(); g.setdefault(nm, []).append(int(sc))
    return ''.join(f"{k} {len(v)} {sum(v)/len(v):.2f}\n" for k, v in sorted(g.items()))
def gen_grp(n):
    names = ['IT-21', 'SE-29', 'BA-11', 'EC-05', 'MA-17', 'CS-30']
    return f"{n}\n" + ''.join(f"{R.choice(names)} {R.randint(0, 100)}\n" for _ in range(n))
m.problem('group-avg', 'Средний балл по группам', 2,
    'Есть оценки студентов разных учебных групп. Для каждой группы (в порядке возрастания названия) выведи название, '
    'количество оценок и средний балл с двумя знаками после точки.',
    'В первой строке `n` (1 ≤ n ≤ 10⁵), далее `n` строк `группа оценка`. Названия групп без пробелов, оценки от 0 до 100.',
    'Строки вида `SE-29 3 87.33`. Средний балл проверяется с точностью 0.01.',
    '''int n = int.Parse(Console.ReadLine());
var rows = Enumerable.Range(0, n)
    .Select(_ => Console.ReadLine().Split(' '))
    .Select(p => (Group: p[0], Score: int.Parse(p[1])))
    .ToList();

var stats = rows
    .GroupBy(r => r.Group)
    .OrderBy(g => g.Key, StringComparer.Ordinal)
    .Select(g => $"{g.Key} {g.Count()} {g.Average(r => r.Score):F2}");

Console.WriteLine(string.Join("\\n", stats));''',
    grp_o, ['4\nSE-29 90\nIT-21 70\nSE-29 85\nSE-29 87\n', '1\nA 100\n', gen_grp(30), gen_grp(100000)],
    checker='float', eps=0.006, starter=LINQ_STARTER,
    hints=['Прочитай строки в список кортежей `(Group, Score)`.', '`GroupBy(r => r.Group)`, внутри группы `g.Count()` и `g.Average(r => r.Score)`.',
           'Сортируй названия через `StringComparer.Ordinal`, это обычный порядок символов.'])

def topw_o(s):
    from collections import Counter
    w = [x.lower() for x in s.split()]; c = Counter(w)
    best = sorted(c.items(), key=lambda t: (-t[1], t[0]))[0]
    return f"{len(c)}\n{best[0]} {best[1]}\n"
m.problem('top-word', 'Самое частое слово', 2,
    'Регистр букв не важен (`The` и `the` одно слово). Выведи количество различных слов, а затем самое частое слово '
    '(в нижнем регистре) и сколько раз оно встретилось. Если таких слов несколько, выведи первое по алфавиту.',
    'Одна строка из латинских слов через пробел (до 10⁵ слов).',
    'В первой строке количество различных слов, во второй `слово количество`.',
    '''var words = Console.ReadLine()
    .Split(' ', StringSplitOptions.RemoveEmptyEntries)
    .Select(w => w.ToLowerInvariant())
    .ToList();

var top = words
    .GroupBy(w => w)
    .Select(g => (Word: g.Key, Count: g.Count()))
    .OrderByDescending(x => x.Count)
    .ThenBy(x => x.Word, StringComparer.Ordinal)
    .First();

Console.WriteLine(words.Distinct().Count());
Console.WriteLine($"{top.Word} {top.Count}");''',
    topw_o, ['The cat and THE dog and the bird', 'one', 'b A a B', ' '.join(R.choice(['Linq', 'linq', 'Sharp', 'code', 'CODE', 'Data', 'net']) for _ in range(100000))],
    starter=LINQ_STARTER,
    hints=['Сначала `Select(w => w.ToLowerInvariant())`.', '`GroupBy`, потом сортировка по количеству убыванием и по слову, и `First()`.'])

# =====================================================================
m = Module(11, 'exceptions', 'Исключения и надежный код', 'try/catch, TryParse, свои исключения')

m.lesson('l1', 'Исключения и проверка ввода', r'''
Исключение это **пожарная тревога**: случилось что-то, с чем текущий код справиться не может, и выполнение
прерывается, пока кто-нибудь не "поймает" тревогу. Если никто не поймал, программа падает с сообщением
`Unhandled exception`.

```csharp
int[] a = { 1, 2, 3 };
Console.WriteLine(a[10]);   // IndexOutOfRangeException: программа упадет здесь
Console.WriteLine("сюда не дойдем");
```

## try / catch / finally

```csharp
try
{
    int x = int.Parse(Console.ReadLine());
    Console.WriteLine(100 / x);
}
catch (FormatException)
{
    Console.WriteLine("Это не число");
}
catch (DivideByZeroException)
{
    Console.WriteLine("На ноль делить нельзя");
}
catch (Exception ex)          // все остальное; ловим последним
{
    Console.WriteLine("Что-то пошло не так: " + ex.Message);
}
finally
{
    Console.WriteLine("finally выполняется всегда");
}
```

Блоки `catch` проверяются сверху вниз, срабатывает первый подходящий, поэтому общий `Exception` ставят в конец.

## Частые исключения

| Исключение | Когда |
|---|---|
| `FormatException` | `int.Parse("abc")` |
| `OverflowException` | число не влезает в тип при `Parse` или в `checked` |
| `IndexOutOfRangeException` | индекс за пределами массива |
| `NullReferenceException` | обращение к членам `null` |
| `DivideByZeroException` | целочисленное деление на 0 |
| `KeyNotFoundException` | нет ключа в словаре |
| `InvalidOperationException` | например, `First()` на пустой коллекции |

## TryParse: без исключений

Если ошибочный ввод это нормальная ситуация, лучше не ловить исключения, а проверять заранее:

```csharp
string s = Console.ReadLine();
if (int.TryParse(s, out int value))
    Console.WriteLine($"Число: {value}");
else
    Console.WriteLine("Это не целое число");
```

`TryParse` возвращает `bool` и кладет результат в `out`-переменную. Это быстрее и понятнее, чем `try/catch`.

## Как бросить свое исключение

```csharp
static double Sqrt(double x)
{
    if (x < 0)
        throw new ArgumentException("Нельзя извлечь корень из отрицательного числа", nameof(x));
    return Math.Sqrt(x);
}
```

## checked: ловим переполнение

По умолчанию переполнение `int` молча дает мусор. В блоке `checked` оно бросает исключение:

```csharp
int big = int.MaxValue;
try
{
    int r = checked(big + 1);
}
catch (OverflowException)
{
    Console.WriteLine("Переполнение!");
}
```

> **Частая ошибка новичка.** Пустой `catch { }`, который "глотает" все ошибки. Программа не падает, но
> работает неправильно, и найти причину почти невозможно. Лови только те исключения, которые знаешь как обработать.

## Проверь себя

Что лучше для проверки пользовательского ввода "число или нет": `try { int.Parse } catch` или `int.TryParse`?

<details><summary>Ответ</summary>

`int.TryParse`: неправильный ввод это ожидаемая ситуация, а не авария. Исключения оставляют для действительно
исключительных случаев.

</details>
''', links=[
    ('Microsoft Learn: Исключения и их обработка', f'{ML}/fundamentals/exceptions/'),
    ('Metanit: Конструкция try..catch..finally', f'{MT}/2.14.php'),
])

def safesum_o(s):
    t = s.split('\n'); n = int(t[0]); tot = 0; bad = 0
    for i in range(n):
        x = t[1+i].strip()
        try:
            if x and (x.lstrip('-+').isdigit()) and x.isascii():
                v = int(x)
                if -2**31 <= v < 2**31: tot += v; continue
            bad += 1
        except ValueError:
            bad += 1
    return f"{tot}\n{bad}\n"
def gen_safe(n):
    junk = ['abc', '12a', '3.14', '', 'NaN', '--5', '99999999999', '1e5', 'one', '0x1F', '-', '+']
    lines = [str(n)]
    for _ in range(n):
        lines.append(str(R.randint(-10**9, 10**9)) if R.random() < 0.7 else R.choice(junk))
    return '\n'.join(lines) + '\n'
m.problem('safe-sum', 'Сумма корректных чисел', 1,
    'Дано `n` строк. Некоторые из них содержат целые числа типа `int`, а некоторые мусор: буквы, дробные числа, '
    'слишком большие числа, пустые строки. Найди сумму всех корректных чисел и количество некорректных строк.\n\n'
    'Корректной считается строка, которую принимает `int.TryParse` (после удаления пробелов по краям).',
    'В первой строке `n` (1 ≤ n ≤ 10⁵), далее `n` строк.',
    'В первой строке сумма корректных чисел, во второй количество некорректных строк.',
    '''int n = int.Parse(Console.ReadLine());
long sum = 0;
int bad = 0;
for (int i = 0; i < n; i++)
{
    string s = Console.ReadLine()?.Trim() ?? "";
    if (int.TryParse(s, out int value))
        sum += value;
    else
        bad++;
}
Console.WriteLine(sum);
Console.WriteLine(bad);''',
    safesum_o, ['5\n10\nabc\n-3\n3.14\n7\n', '3\n\n2147483647\n2147483648\n', '2\n+5\n-0\n', gen_safe(100), gen_safe(100000)],
    hints=['`int.TryParse(s, out int value)` вернет `false` для мусора, исключений не будет.', 'Сумма может выйти за `int`, копи в `long`.'])

def calc_o(s):
    t = s.split('\n'); n = int(t[0]); out = []
    for i in range(n):
        a, op, b = t[1+i].split(); a = int(a); b = int(b)
        if op == '+': out.append(str(a + b))
        elif op == '-': out.append(str(a - b))
        elif op == '*': out.append(str(a * b))
        elif op in '/%':
            if b == 0: out.append('Error: division by zero'); continue
            q = abs(a) // abs(b) * (1 if (a >= 0) == (b > 0) else -1)
            out.append(str(q) if op == '/' else str(a - q * b))
        else: out.append('Error: unknown operator')
    return '\n'.join(out) + '\n'
def gen_calc(n):
    lines = [str(n)]
    for _ in range(n):
        op = R.choice('+-*/%/^')
        b = R.randint(-10**9, 10**9) if R.random() < 0.85 else 0
        lines.append(f"{R.randint(-10**9, 10**9)} {op} {b}")
    return '\n'.join(lines) + '\n'
m.problem('calculator', 'Калькулятор', 2,
    'Обработай выражения вида `a op b`, где `op` это `+`, `-`, `*`, `/` (целочисленное деление, как в C#) или `%`.\n\n'
    '* Если делитель равен нулю, выведи `Error: division by zero`.\n'
    '* Если операция неизвестна, выведи `Error: unknown operator`.\n\n'
    'Попробуй внутри метода `Calc` бросать исключения (`DivideByZeroException`, `ArgumentException`), а в основном коде их ловить.',
    'В первой строке `n` (1 ≤ n ≤ 10⁴), далее `n` строк `a op b` через пробел (|a|, |b| ≤ 10⁹).',
    'Результат каждого выражения в отдельной строке.',
    '''int n = int.Parse(Console.ReadLine());
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
    long a = long.Parse(p[0]), b = long.Parse(p[2]);
    try
    {
        Console.WriteLine(Calc(a, p[1], b));
    }
    catch (DivideByZeroException)
    {
        Console.WriteLine("Error: division by zero");
    }
    catch (ArgumentException)
    {
        Console.WriteLine("Error: unknown operator");
    }
}

static long Calc(long a, string op, long b) => op switch
{
    "+" => a + b,
    "-" => a - b,
    "*" => a * b,
    "/" => a / b,      // при b == 0 сам бросит DivideByZeroException
    "%" => a % b,
    _ => throw new ArgumentException($"Неизвестная операция {op}"),
};''',
    calc_o, ['5\n7 + 3\n7 / 2\n-7 / 2\n5 / 0\n2 ^ 3\n', '3\n-7 % 3\n7 % -3\n0 % 5\n', '2\n1000000000 * 1000000000\n-1000000000 * 1000000000\n', gen_calc(50), gen_calc(10000)],
    hints=['Целочисленное деление `long` на ноль бросает `DivideByZeroException`, его и лови.',
           'Для неизвестной операции брось `throw new ArgumentException(...)` в ветке `_` у `switch`.',
           'Произведение до 10¹⁸: считай в `long`. Обрати внимание: в C# `-7 / 2 == -3`, а `-7 % 3 == -1`.'])
