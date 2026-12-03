from framework import *

ML = 'https://learn.microsoft.com/ru-ru/dotnet/csharp'
MT = 'https://metanit.com/sharp/tutorial'


def arr_input(xs):
    return f"{len(xs)}\n{line(xs)}\n"


ARR_FMT = 'В первой строке `n`, во второй `n` целых чисел через пробел.'

# =====================================================================
m = Module(5, 'arrays', 'Массивы', 'Индексы, перебор, сортировка, двумерные массивы')

m.lesson('l1', 'Массивы', r'''
Представь ряд пронумерованных шкафчиков в спортзале: все одинакового размера, стоят подряд,
и к любому можно сразу подойти по номеру. Это **массив**: набор элементов одного типа под одним именем,
доступ по **индексу**. Нумерация начинается с **нуля**.

```csharp
int[] scores = new int[5];          // 5 шкафчиков, в каждом 0
scores[0] = 90;
scores[4] = 75;

int[] primes = { 2, 3, 5, 7, 11 };  // сразу со значениями
Console.WriteLine(primes[0]);        // 2
Console.WriteLine(primes.Length);    // 5
Console.WriteLine(primes[^1]);       // 11, последний элемент (индекс с конца)
```

Индексы идут от `0` до `Length - 1`. Обращение к `primes[5]` бросит `IndexOutOfRangeException`.

## Перебор

```csharp
int[] a = { 4, 8, 15, 16, 23, 42 };

// for: когда нужен индекс
for (int i = 0; i < a.Length; i++)
    Console.WriteLine($"a[{i}] = {a[i]}");

// foreach: когда нужны только значения
int sum = 0;
foreach (int x in a)
    sum += x;
Console.WriteLine(sum);
```

## Чтение массива из входных данных

Типичный формат: в первой строке `n`, во второй `n` чисел.

```csharp
int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
```

## Поиск максимума

Классический шаблон: считаем первый элемент лучшим и сравниваем с остальными.

```csharp
int[] a = { 3, 9, 2, 9, 5 };
int max = a[0], pos = 0;
for (int i = 1; i < a.Length; i++)
{
    if (a[i] > max)
    {
        max = a[i];
        pos = i;
    }
}
Console.WriteLine($"max = {max} at index {pos}");
```

## Полезные методы

```csharp
int[] a = { 5, 2, 9, 1 };
Array.Sort(a);                          // 1 2 5 9
Array.Reverse(a);                       // 9 5 2 1
Console.WriteLine(string.Join(" ", a)); // вывести через пробел
Console.WriteLine(Array.IndexOf(a, 2)); // 2
```

## Двумерные массивы

Таблица: строки и столбцы.

```csharp
int[,] grid = new int[2, 3];   // 2 строки, 3 столбца
grid[1, 2] = 7;
for (int r = 0; r < grid.GetLength(0); r++)
{
    for (int c = 0; c < grid.GetLength(1); c++)
        Console.Write(grid[r, c] + " ");
    Console.WriteLine();
}

int[][] jagged = new int[3][];  // "зубчатый": массив массивов разной длины
jagged[0] = new[] { 1, 2 };
```

> **Частая ошибка новичка.** Массив это **ссылка**. `int[] b = a;` не копирует элементы:
> теперь `a` и `b` указывают на одни и те же шкафчики, и изменение `b[0]` изменит `a[0]`.
> Для копии используй `(int[])a.Clone()` или `a.ToArray()`.

## Проверь себя

Что выведет код?

```csharp
int[] a = { 1, 2, 3 };
int[] b = a;
b[0] = 100;
Console.WriteLine(a[0]);
```

<details><summary>Ответ</summary>

`100`: `a` и `b` ссылаются на один массив.

</details>
''', links=[
    ('Microsoft Learn: Массивы', f'{ML}/language-reference/builtin-types/arrays'),
    ('Metanit: Массивы', f'{MT}/2.4.php'),
    ('Metanit: Задачи с массивами', f'{MT}/2.7.php'),
])

def rnd_arr(n, lo, hi): return arr_input(ints(n, lo, hi))

m.problem('sum', 'Сумма элементов', 1,
    'Дан массив целых чисел. Найди сумму его элементов.',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵, числа по модулю не больше 10⁹.',
    'Сумма.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
long sum = 0;
foreach (int x in a)
    sum += x;
Console.WriteLine(sum);''',
    lambda s: f"{sum(map(int, s.split()[1:]))}\n",
    [arr_input([1, 2, 3, 4]), arr_input([-5]), arr_input([10**9]*5), rnd_arr(100, -10**9, 10**9), rnd_arr(100000, -10**9, 10**9)],
    hints=['Сумма до 10⁵ · 10⁹ = 10¹⁴, нужен `long`.'])

def maxpos_o(s):
    a = list(map(int, s.split()[1:])); m_ = max(a); return f"{m_} {a.index(m_)+1}\n"
m.problem('max-pos', 'Максимум и его позиция', 1,
    'Найди максимальный элемент массива и номер его **первого** вхождения (нумерация с 1).',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵, числа по модулю не больше 10⁹.',
    'Максимум и номер через пробел.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
int best = 0;
for (int i = 1; i < n; i++)
    if (a[i] > a[best])
        best = i;
Console.WriteLine($"{a[best]} {best + 1}");''',
    maxpos_o, [arr_input([3, 9, 2, 9, 5]), arr_input([-1, -2, -3]), arr_input([7]), arr_input([1, 1, 1]),
               rnd_arr(1000, -10**9, 10**9), rnd_arr(100000, -5, 5)],
    hints=['Храни индекс лучшего элемента. Сравнивай строго `>`, тогда при равенстве останется первый.',
           'Не начинай максимум с 0: если все числа отрицательные, ответ будет неверным. Начни с `a[0]`.',
           'Индекс в массиве с 0, а в ответе нумерация с 1: не забудь `+ 1`.'])

def pnz_o(s):
    a = list(map(int, s.split()[1:])); return f"{sum(x>0 for x in a)} {sum(x<0 for x in a)} {sum(x==0 for x in a)}\n"
m.problem('signs', 'Положительные, отрицательные, нули', 1,
    'Посчитай, сколько в массиве положительных, отрицательных чисел и нулей.',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵.',
    'Три числа через пробел: количество положительных, отрицательных и нулей.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
int pos = 0, neg = 0, zero = 0;
foreach (int x in a)
{
    if (x > 0) pos++;
    else if (x < 0) neg++;
    else zero++;
}
Console.WriteLine($"{pos} {neg} {zero}");''',
    pnz_o, [arr_input([1, -2, 0, 5, 0]), arr_input([0]), arr_input([-1, -1]), rnd_arr(500, -3, 3), rnd_arr(100000, -100, 100)])

m.problem('reverse', 'Развернуть массив', 1,
    'Выведи элементы массива в обратном порядке. Попробуй сделать это циклом, а потом через `Array.Reverse`.',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵.',
    'Элементы в обратном порядке через пробел.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
// разворот "на месте": меняем местами пары с краев
for (int i = 0, j = n - 1; i < j; i++, j--)
    (a[i], a[j]) = (a[j], a[i]);
Console.WriteLine(string.Join(" ", a));''',
    lambda s: line(s.split()[1:][::-1]) + '\n',
    [arr_input([1, 2, 3, 4, 5]), arr_input([42]), arr_input([1, 2]), rnd_arr(1000, -10**9, 10**9), rnd_arr(100000, 0, 9)],
    hints=['Цикл от `n - 1` до `0` с `i--`.', 'Вывести массив через пробел: `string.Join(" ", a)`.'])

def shift_o(s):
    t = s.split('\n'); n, k = map(int, t[0].split()); a = t[1].split(); k %= n
    return line(a[n-k:] + a[:n-k]) + '\n'
m.problem('shift', 'Циклический сдвиг', 2,
    'Сдвинь массив циклически **вправо** на `k` позиций: последние элементы переходят в начало. '
    'Например, `1 2 3 4 5` при k = 2 превращается в `4 5 1 2 3`.',
    'В первой строке `n` и `k` (1 ≤ n ≤ 10⁵, 0 ≤ k ≤ 10⁹), во второй `n` целых чисел.',
    'Сдвинутый массив через пробел.',
    '''var first = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int n = int.Parse(first[0]);
int k = int.Parse(first[1]) % n;   // сдвиг на n возвращает массив на место
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
int[] b = new int[n];
for (int i = 0; i < n; i++)
    b[(i + k) % n] = a[i];
Console.WriteLine(string.Join(" ", b));''',
    shift_o, ['5 2\n1 2 3 4 5\n', '3 0\n1 2 3\n', '4 4\n1 2 3 4\n', '3 1000000000\n1 2 3\n', '1 7\n9\n',
              f"1000 {R.randint(0, 10**9)}\n{line(ints(1000, -100, 100))}\n", f"100000 {R.randint(0, 10**9)}\n{line(ints(100000, 0, 9))}\n"],
    hints=['Элемент с индексом `i` после сдвига окажется на месте `(i + k) % n`. Заведи второй массив.',
           'k бывает до 10⁹. Сдвиг на `n` ничего не меняет, поэтому сначала возьми `k % n`, иначе сдвигать по одному будет очень долго.'])

def second_o(s):
    a = set(map(int, s.split()[1:]))
    return (f"{sorted(a)[-2]}" if len(a) >= 2 else 'NONE') + '\n'
m.problem('second-max', 'Второй максимум', 2,
    'Найди второе по величине **различное** значение в массиве. Например, для `5 9 9 3` ответ `5`. '
    'Если все элементы одинаковые, выведи `NONE`. Реши за один проход по массиву, без сортировки.',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵, числа по модулю не больше 10⁹.',
    'Второй максимум или `NONE`.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
long max1 = long.MinValue, max2 = long.MinValue;
foreach (int x in a)
{
    if (x > max1)
    {
        max2 = max1;
        max1 = x;
    }
    else if (x < max1 && x > max2)
    {
        max2 = x;
    }
}
Console.WriteLine(max2 == long.MinValue ? "NONE" : max2.ToString());''',
    second_o, [arr_input([5, 9, 9, 3]), arr_input([1, 1, 1]), arr_input([7]), arr_input([2, 1]), arr_input([-5, -1, -1, -3]),
               arr_input([3, 3, 2, 3]), rnd_arr(1000, -10**9, 10**9), rnd_arr(100000, -10, 10)],
    hints=['Храни два значения: `max1` (лучшее) и `max2` (второе).',
           'Когда нашел новый максимум, старый `max1` становится `max2`. Числа, равные `max1`, пропускай.',
           'Начальное значение `long.MinValue` удобно как "еще ничего не нашли".'])

def sort_o(s):
    a = sorted(map(int, s.split()[1:])); return line(a) + '\n' + line(a[::-1]) + '\n'
m.problem('sort', 'Сортировка', 1,
    'Отсортируй массив по возрастанию, а потом выведи его еще и по убыванию.',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵.',
    'Две строки: массив по возрастанию и по убыванию.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
Array.Sort(a);
Console.WriteLine(string.Join(" ", a));
Array.Reverse(a);
Console.WriteLine(string.Join(" ", a));''',
    sort_o, [arr_input([5, 2, 9, 1]), arr_input([1]), arr_input([3, 3, 1]), rnd_arr(1000, -10**9, 10**9), rnd_arr(100000, -10**9, 10**9)],
    hints=['`Array.Sort(a)` сортирует по возрастанию на месте, `Array.Reverse(a)` разворачивает.'])

def rows_o(s):
    t = s.split('\n'); n, mm = map(int, t[0].split())
    return ''.join(f"{sum(map(int, t[1+i].split()))}\n" for i in range(n))
def matrix(n, mm, lo, hi): return f"{n} {mm}\n" + ''.join(line(ints(mm, lo, hi)) + '\n' for _ in range(n))
m.problem('row-sums', 'Суммы строк таблицы', 1,
    'Дана таблица из `n` строк и `m` столбцов. Для каждой строки выведи сумму ее элементов.',
    'В первой строке `n` и `m` (1 ≤ n, m ≤ 300). Далее `n` строк по `m` целых чисел, по модулю не больше 10⁶.',
    '`n` чисел, каждое в отдельной строке.',
    '''var nm = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int n = int.Parse(nm[0]), m = int.Parse(nm[1]);
int[,] t = new int[n, m];
for (int i = 0; i < n; i++)
{
    int[] row = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
    for (int j = 0; j < m; j++)
        t[i, j] = row[j];
}
for (int i = 0; i < n; i++)
{
    long s = 0;
    for (int j = 0; j < m; j++)
        s += t[i, j];
    Console.WriteLine(s);
}''',
    rows_o, ['2 3\n1 2 3\n4 5 6\n', '1 1\n-7\n', matrix(5, 4, -10, 10), matrix(300, 300, -10**6, 10**6)],
    hints=['Каждую строку таблицы читай отдельным `ReadLine` и разбирай `Split`.',
           'Попробуй сохранить таблицу в `int[,]`: это пригодится в следующей задаче.'])

def tr_o(s):
    t = s.split('\n'); n, mm = map(int, t[0].split()); a = [t[1+i].split() for i in range(n)]
    return ''.join(line([a[i][j] for i in range(n)]) + '\n' for j in range(mm))
m.problem('transpose', 'Транспонирование', 2,
    'Транспонируй таблицу: строки становятся столбцами. Таблица n × m превращается в m × n, '
    'и элемент `[i, j]` переходит на место `[j, i]`.',
    'В первой строке `n` и `m` (1 ≤ n, m ≤ 300). Далее `n` строк по `m` целых чисел.',
    '`m` строк по `n` чисел через пробел.',
    '''var nm = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int n = int.Parse(nm[0]), m = int.Parse(nm[1]);
int[,] a = new int[n, m];
for (int i = 0; i < n; i++)
{
    var row = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
    for (int j = 0; j < m; j++)
        a[i, j] = int.Parse(row[j]);
}
var sb = new System.Text.StringBuilder();
for (int j = 0; j < m; j++)
{
    for (int i = 0; i < n; i++)
    {
        if (i > 0) sb.Append(' ');
        sb.Append(a[i, j]);
    }
    sb.AppendLine();
}
Console.Write(sb);''',
    tr_o, ['2 3\n1 2 3\n4 5 6\n', '1 1\n5\n', '1 4\n1 2 3 4\n', matrix(7, 3, 0, 99), matrix(300, 250, -1000, 1000)],
    hints=['Внешний цикл по столбцам `j`, внутренний по строкам `i`, выводи `a[i, j]`.'])

def pref_o(s):
    t = s.split('\n'); n, q = map(int, t[0].split()); a = list(map(int, t[1].split()))
    p = [0]
    for x in a: p.append(p[-1] + x)
    out = []
    for i in range(q):
        l, r = map(int, t[2+i].split()); out.append(str(p[r] - p[l-1]))
    return '\n'.join(out) + '\n'
def pref_test(n, q, lo, hi):
    lines = [f"{n} {q}", line(ints(n, lo, hi))]
    for _ in range(q):
        l = R.randint(1, n); r = R.randint(l, n); lines.append(f"{l} {r}")
    return '\n'.join(lines) + '\n'
m.problem('prefix-sums', 'Суммы на отрезках', 3,
    'Дан массив из `n` чисел и `q` запросов. Каждый запрос: два числа `l` и `r`, нужно вывести сумму элементов '
    'с номера `l` по номер `r` включительно (нумерация с 1).\n\n'
    'Запросов много, поэтому складывать элементы заново для каждого запроса слишком долго (до 2·10¹⁰ операций).',
    'В первой строке `n` и `q` (1 ≤ n, q ≤ 2·10⁵). Во второй `n` целых чисел, по модулю не больше 10⁹. '
    'Далее `q` строк по два числа `l r` (1 ≤ l ≤ r ≤ n).',
    'Для каждого запроса сумму в отдельной строке.',
    '''var nq = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int n = int.Parse(nq[0]), q = int.Parse(nq[1]);
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();

// prefix[i] = сумма первых i элементов
long[] prefix = new long[n + 1];
for (int i = 0; i < n; i++)
    prefix[i + 1] = prefix[i] + a[i];

var sb = new System.Text.StringBuilder();
for (int k = 0; k < q; k++)
{
    var lr = Console.ReadLine().Split(' ');
    int l = int.Parse(lr[0]), r = int.Parse(lr[1]);
    sb.Append(prefix[r] - prefix[l - 1]).Append('\\n');
}
Console.Write(sb);''',
    pref_o, ['5 3\n1 2 3 4 5\n1 5\n2 3\n4 4\n', '1 1\n-7\n1 1\n', pref_test(10, 10, -10, 10), pref_test(200000, 200000, -10**9, 10**9)],
    tl=2000,
    hints=['Посчитай заранее массив префиксных сумм: `prefix[i]` равен сумме первых `i` элементов.',
           'Сумма на отрезке `[l, r]` равна `prefix[r] - prefix[l - 1]`. Это одна операция на запрос.',
           'Вывод 2·10⁵ строк лучше собрать в `StringBuilder` и напечатать один раз. Суммы храни в `long`.'])

# =====================================================================
m = Module(6, 'strings', 'Строки', 'string, char, методы строк, StringBuilder')

m.lesson('l1', 'Строки и символы', r'''
Строка похожа на **бусы**: последовательность символов-бусин, у каждой свой номер с нуля.
К любой бусине можно обратиться по индексу, но **заменить бусину нельзя**: строки в C# неизменяемые.
Любой "изменяющий" метод возвращает **новую** строку.

```csharp
string s = "Hello, C#";
Console.WriteLine(s.Length);     // 9
Console.WriteLine(s[0]);         // H  (это char)
Console.WriteLine(s[^1]);        // #  последний символ
Console.WriteLine(s.ToUpper());  // HELLO, C#
Console.WriteLine(s);            // Hello, C#  исходная не изменилась
```

## char: один символ

```csharp
char c = 'a';                        // одинарные кавычки
Console.WriteLine(char.IsLetter(c)); // True
Console.WriteLine(char.IsDigit('7')); // True
Console.WriteLine(char.ToUpper(c));  // A
Console.WriteLine('7' - '0');        // 7: цифра-символ в число
Console.WriteLine((char)('a' + 2));  // c: символы это числа (коды)
```

## Главные методы string

| Метод | Что делает | Пример |
|---|---|---|
| `Contains("ab")` | есть ли подстрока | `"cabin".Contains("ab")` → `true` |
| `IndexOf("b")` | позиция первого вхождения или -1 | `"abc".IndexOf('c')` → `2` |
| `Substring(start, len)` | кусок строки | `"Hello".Substring(1, 3)` → `"ell"` |
| `Replace("a", "b")` | заменить все вхождения | `"banana".Replace("a", "o")` |
| `Trim()` | убрать пробелы по краям | `"  hi ".Trim()` → `"hi"` |
| `Split(' ')` | разрезать в массив | `"a b c".Split(' ')` |
| `string.Join(", ", arr)` | склеить массив | `"a, b, c"` |
| `StartsWith`, `EndsWith` | начало/конец | |
| `ToUpper`, `ToLower` | регистр | |

Перебор символов:

```csharp
string text = "Programming";
int count = 0;
foreach (char ch in text)
    if (ch == 'm') count++;
Console.WriteLine(count); // 2
```

Развернуть строку: `new string(s.Reverse().ToArray())` или через массив символов:

```csharp
char[] arr = "abc".ToCharArray();
Array.Reverse(arr);
Console.WriteLine(new string(arr)); // cba
```

## StringBuilder: когда строишь строку в цикле

Так как строки неизменяемые, `s += x` в цикле каждый раз создает новую строку и копирует всё заново.
Для 100 000 повторов это очень медленно. `StringBuilder` это изменяемый "черновик":

```csharp
var sb = new System.Text.StringBuilder();
for (int i = 1; i <= 5; i++)
    sb.Append(i).Append(' ');
Console.WriteLine(sb.ToString().TrimEnd()); // 1 2 3 4 5
```

> **Частая ошибка новичка.** `s[0] = 'X';` не скомпилируется: строки нельзя менять по индексу.
> Сделай `char[] arr = s.ToCharArray();`, поменяй `arr[0]`, потом `new string(arr)`.
> Вторая ловушка: `Substring(start, length)` принимает **длину**, а не индекс конца.

## Проверь себя

Что выведет `"programming".Substring(3, 4)`?

<details><summary>Ответ</summary>

`gram`: начиная с индекса 3 (`p-r-o-g`, это `g`) берем 4 символа.

</details>
''', links=[
    ('Microsoft Learn: Строки', f'{ML}/programming-guide/strings/'),
    ('Metanit: Строки и класс System.String', f'{MT}/7.1.php'),
    ('Metanit: Операции со строками', f'{MT}/7.2.php'),
    ('Metanit: StringBuilder', f'{MT}/7.3.php'),
])

WORDS = 'apple banana cherry level radar kayak noon stats civic racecar data code sharp dotnet loop array string hello world'.split()

m.problem('palindrome', 'Палиндром', 1,
    'Палиндром читается одинаково слева направо и справа налево, например `level`. Проверь, палиндром ли слово.',
    'Одно слово из строчных латинских букв, длина от 1 до 10⁵.',
    '`YES` или `NO`.',
    '''string s = Console.ReadLine().Trim();
bool ok = true;
for (int i = 0, j = s.Length - 1; i < j; i++, j--)
{
    if (s[i] != s[j])
    {
        ok = false;
        break;
    }
}
Console.WriteLine(ok ? "YES" : "NO");''',
    lambda s: ('YES' if s.strip() == s.strip()[::-1] else 'NO') + '\n',
    ['level', 'hello', 'a', 'ab', 'aa', 'racecar', 'abca', 'x' * 100000, 'ab' * 50000],
    hints=['Сравнивай символы попарно с двух концов: `s[i]` и `s[s.Length - 1 - i]`.',
           'Другой путь: развернуть строку и сравнить с исходной.'])

def pal2_o(s):
    t = [c.lower() for c in s if c.isalnum()]; return ('YES' if t == t[::-1] else 'NO') + '\n'
m.problem('palindrome-phrase', 'Палиндром-фраза', 2,
    'Проверь, является ли фраза палиндромом, если **игнорировать** регистр букв, пробелы и знаки препинания '
    '(учитываются только латинские буквы и цифры). Например, `A man, a plan, a canal: Panama` это палиндром.',
    'Одна строка длиной до 10⁵ символов (латиница, цифры, пробелы, знаки препинания).',
    '`YES` или `NO`.',
    '''string s = Console.ReadLine();
var sb = new System.Text.StringBuilder();
foreach (char c in s)
    if (char.IsLetterOrDigit(c))
        sb.Append(char.ToLower(c));
string t = sb.ToString();
bool ok = true;
for (int i = 0; i < t.Length / 2; i++)
    if (t[i] != t[t.Length - 1 - i]) { ok = false; break; }
Console.WriteLine(ok ? "YES" : "NO");''',
    pal2_o, ['A man, a plan, a canal: Panama', 'race a car', 'No lemon, no melon', '!!!', 'Was it a car or a cat I saw?',
             '12321', '1a2', 'Step on no pets'],
    hints=['Сначала собери "чистую" строку: только `char.IsLetterOrDigit`, приведенные к нижнему регистру.',
           'Потом проверь ее, как в прошлой задаче.'])

def vow_o(s):
    return f"{sum(c in 'aeiouAEIOU' for c in s.rstrip(chr(10)))}\n"
m.problem('vowels', 'Гласные', 1,
    'Посчитай количество гласных латинских букв (`a e i o u` в любом регистре) в строке.',
    'Одна строка длиной до 10⁵ символов.',
    'Количество гласных.',
    '''string s = Console.ReadLine();
int count = 0;
foreach (char c in s)
{
    if ("aeiouAEIOU".Contains(c))
        count++;
}
Console.WriteLine(count);''',
    vow_o, ['Hello World', 'xyz', 'AEIOU aeiou', 'Programming in C# is fun', 'b', ''.join(R.choice('abcdefghijklmnopqrstuvwxyz ABCDE') for _ in range(100000))],
    hints=['Удобный прием: `"aeiouAEIOU".Contains(c)` проверяет, входит ли символ в набор.'])

def wc_o(s): return f"{len(s.split())}\n"
m.problem('word-count', 'Количество слов', 1,
    'Посчитай количество слов в строке. Слова разделены одним или несколькими пробелами, '
    'пробелы могут быть и в начале, и в конце строки.',
    'Одна строка длиной до 10⁵ символов.',
    'Количество слов.',
    '''string s = Console.ReadLine();
string[] words = s.Split(' ', StringSplitOptions.RemoveEmptyEntries);
Console.WriteLine(words.Length);''',
    wc_o, ['hello world', '   many    spaces   here ', 'one', '     ', 'a b c d e f', ' '.join(R.choice(WORDS) for _ in range(5000))],
    hints=['`Split(\' \')` при нескольких пробелах подряд дает пустые строки. Добавь `StringSplitOptions.RemoveEmptyEntries`.',
           'Строка из одних пробелов содержит 0 слов.'])

m.problem('reverse-words', 'Слова в обратном порядке', 1,
    'Выведи слова строки в обратном порядке, разделив их ровно одним пробелом.',
    'Одна строка длиной до 10⁵ символов, хотя бы одно слово. Слова разделены одним или несколькими пробелами.',
    'Слова в обратном порядке через один пробел.',
    '''string[] words = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
Array.Reverse(words);
Console.WriteLine(string.Join(" ", words));''',
    lambda s: line(s.split()[::-1]) + '\n',
    ['hello world', 'I love C#', 'single', '  a   b  c ', ' '.join(R.choice(WORDS) for _ in range(3000))],
    hints=['`Split` в массив, `Array.Reverse`, `string.Join(" ", ...)`.'])

def caesar_o(s):
    t = s.split('\n'); k = int(t[0]) % 26; out = []
    for c in t[1]:
        if 'a' <= c <= 'z': out.append(chr((ord(c) - 97 + k) % 26 + 97))
        elif 'A' <= c <= 'Z': out.append(chr((ord(c) - 65 + k) % 26 + 65))
        else: out.append(c)
    return ''.join(out) + '\n'
m.problem('caesar', 'Шифр Цезаря', 2,
    'Зашифруй строку шифром Цезаря: каждую латинскую букву сдвинь по алфавиту на `k` позиций вперед, по кругу '
    '(после `z` идет `a`). Регистр букв сохраняется, остальные символы не меняются. При k = 3: `Hello, World!` → `Khoor, Zruog!`.',
    'В первой строке `k` (0 ≤ k ≤ 10⁹), во второй строка длиной до 10⁵ символов.',
    'Зашифрованная строка.',
    '''int k = (int)(long.Parse(Console.ReadLine()) % 26);
string s = Console.ReadLine();
char[] res = s.ToCharArray();
for (int i = 0; i < res.Length; i++)
{
    char c = res[i];
    if (c >= 'a' && c <= 'z')
        res[i] = (char)('a' + (c - 'a' + k) % 26);
    else if (c >= 'A' && c <= 'Z')
        res[i] = (char)('A' + (c - 'A' + k) % 26);
}
Console.WriteLine(new string(res));''',
    caesar_o, ['3\nHello, World!\n', '0\nabc\n', '1\nxyz XYZ\n', '26\nSame Text\n', '1000000000\nThe quick brown fox jumps over the lazy dog.\n',
               '13\nC# 2026: Rot13!\n'],
    hints=['Номер буквы в алфавите: `c - \'a\'` (от 0 до 25). Новый номер: `(номер + k) % 26`. Обратно: `(char)(\'a\' + номер)`.',
           'Большие буквы обрабатывай отдельно, с `\'A\'`.', 'k до 10⁹: сначала `k % 26`.'])

def longest_o(s):
    w = s.split(); b = w[0]
    for x in w:
        if len(x) > len(b): b = x
    return b + '\n'
m.problem('longest-word', 'Самое длинное слово', 1,
    'Найди самое длинное слово в строке. Если таких несколько, выведи первое из них.',
    'Одна строка длиной до 10⁵ символов, хотя бы одно слово. Слова разделены пробелами.',
    'Самое длинное слово.',
    '''string[] words = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
string best = words[0];
foreach (string w in words)
    if (w.Length > best.Length)
        best = w;
Console.WriteLine(best);''',
    longest_o, ['I love programming in C sharp', 'aa bb cc', 'one', 'a abc ab abcd abce', ' '.join(R.choice(WORDS) for _ in range(5000))],
    hints=['Как поиск максимума в массиве, только сравниваешь `Length`. Строгое `>` оставит первое из равных.'])

def rle_o(s):
    t = s.strip(); out = []; i = 0
    while i < len(t):
        j = i
        while j < len(t) and t[j] == t[i]: j += 1
        out.append(t[i] + (str(j - i) if j - i > 1 else '')); i = j
    return ''.join(out) + '\n'
m.problem('rle', 'Сжатие строки', 2,
    'Сожми строку: каждую группу одинаковых символов подряд замени на символ и длину группы. '
    'Если группа из одного символа, число не пишется. Например, `aaabccdddd` → `a3bc2d4`.',
    'Одна строка из строчных латинских букв длиной от 1 до 10⁵.',
    'Сжатая строка.',
    '''string s = Console.ReadLine().Trim();
var sb = new System.Text.StringBuilder();
int i = 0;
while (i < s.Length)
{
    int j = i;
    while (j < s.Length && s[j] == s[i])
        j++;
    sb.Append(s[i]);
    if (j - i > 1) sb.Append(j - i);
    i = j;
}
Console.WriteLine(sb);''',
    rle_o, ['aaabccdddd', 'abc', 'a', 'zzzzzzzzzzzz', 'aabbaa', ''.join(R.choice('aab') for _ in range(100000))],
    hints=['Идем по строке: от позиции `i` ищем `j`, где группа заканчивается (`s[j] != s[i]`).',
           'Для длинной строки собирай ответ в `StringBuilder`, а не через `+=`.'])

def bigsum_o(s): return f"{sum(map(int, s.strip()))}\n"
m.problem('big-digits', 'Сумма цифр большого числа', 1,
    'Дано натуральное число, в котором может быть до 10⁵ цифр. Найди сумму его цифр.',
    'Одно число (до 10⁵ цифр).',
    'Сумма цифр.',
    '''string s = Console.ReadLine().Trim();
int sum = 0;
foreach (char c in s)
    sum += c - '0';
Console.WriteLine(sum);''',
    bigsum_o, ['12345', '9', '1' + '0' * 50, '9' * 100000, ''.join(R.choice('0123456789') for _ in range(99999)) + '7'],
    hints=['Такое число не влезет ни в один числовой тип. Читай как строку.',
           'Символ-цифру в число: `c - \'0\'`.'])

def anag_o(s):
    a, b = s.split(); return ('YES' if sorted(a) == sorted(b) else 'NO') + '\n'
m.problem('anagram', 'Анаграммы', 2,
    'Два слова называются анаграммами, если одно получается из другого перестановкой букв '
    '(например, `listen` и `silent`). Проверь, являются ли слова анаграммами.',
    'Два слова из строчных латинских букв через пробел, длина каждого до 10⁵.',
    '`YES` или `NO`.',
    '''var w = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int[] count = new int[26];
foreach (char c in w[0]) count[c - 'a']++;
foreach (char c in w[1]) count[c - 'a']--;
Console.WriteLine(count.All(x => x == 0) ? "YES" : "NO");''',
    anag_o, ['listen silent', 'abc abd', 'a a', 'aab abb', 'rat tar', 'ab abc', 'evil vile',
             ''.join(R.choice('abc') for _ in range(1000)) + ' ' + ''.join(R.choice('abc') for _ in range(1000))],
    hints=['Простой способ: отсортировать буквы обоих слов и сравнить.',
           'Быстрый способ: массив счетчиков `int[26]`: для первого слова прибавляй, для второго вычитай. В конце все нули?'])

# =====================================================================
m = Module(7, 'methods', 'Методы', 'Параметры, return, перегрузка, ref/out, рекурсия')

m.lesson('l1', 'Методы: свои команды', r'''
Метод похож на **кнопку на кофемашине**: внутри сложная последовательность действий, но снаружи ты просто
нажимаешь "Капучино" и получаешь результат. Метод это кусок кода с именем, который можно вызывать сколько угодно раз,
передавая ему **параметры** и получая **результат**.

```csharp
int Square(int x)
{
    return x * x;
}

Console.WriteLine(Square(5));        // 25
Console.WriteLine(Square(3) + 1);    // 10
```

Разбор заголовка `int Square(int x)`: `int` это тип результата, `Square` это имя, `(int x)` это параметр.
`return` возвращает значение и сразу завершает метод.

Метод, который ничего не возвращает, имеет тип `void`:

```csharp
void Greet(string name)
{
    Console.WriteLine($"Привет, {name}!");
}

Greet("Max");
Greet("Anna");
```

## Где писать методы

В программах с инструкциями верхнего уровня методы можно писать прямо в файле (это **локальные функции**),
обычно ниже основного кода. В классической форме это `static` методы внутри класса:

```csharp
class Program
{
    static bool IsEven(int n) => n % 2 == 0;   // короткая запись через =>

    static void Main()
    {
        Console.WriteLine(IsEven(4));
    }
}
```

## Несколько параметров, значения по умолчанию, перегрузка

```csharp
double Power(double a, int n = 2)    // n по умолчанию 2
{
    double r = 1;
    for (int i = 0; i < n; i++) r *= a;
    return r;
}

Console.WriteLine(Power(3));      // 9
Console.WriteLine(Power(2, 10));  // 1024

// Перегрузка: одно имя, разные параметры
int Max(int a, int b) => a > b ? a : b;
int Max3(int a, int b, int c) => Max(Max(a, b), c);
```

## ref и out

Обычно в метод передается **копия** значения. `ref` передает саму переменную, а `out` нужен,
чтобы вернуть несколько результатов:

```csharp
void MinMax(int[] a, out int min, out int max)
{
    min = a.Min();
    max = a.Max();
}

MinMax(new[] { 4, 1, 9 }, out int lo, out int hi);
Console.WriteLine($"{lo} {hi}");   // 1 9

// Часто вместо out используют кортеж:
(int, int) MinMax2(int[] a) => (a.Min(), a.Max());
var (x, y) = MinMax2(new[] { 4, 1, 9 });
```

## Рекурсия

Метод может вызывать сам себя. Обязательны **базовый случай** (когда остановиться) и шаг,
который приближает к нему. Как матрешка: открываем, пока не дойдем до самой маленькой.

```csharp
long Factorial(int n)
{
    if (n <= 1) return 1;          // базовый случай
    return n * Factorial(n - 1);   // шаг к базовому случаю
}
Console.WriteLine(Factorial(10));  // 3628800
```

> **Частая ошибка новичка.** Рекурсия без базового случая вызывает сама себя бесконечно, пока не
> закончится стек: `Stack overflow`. Вторая ошибка: метод объявлен, но нигде не **вызван**, и
> программа ничего не делает. Третья: не все ветки метода заканчиваются `return` (ошибка CS0161).

## Проверь себя

Что выведет программа?

```csharp
void AddOne(int x) { x = x + 1; }
int a = 5;
AddOne(a);
Console.WriteLine(a);
```

<details><summary>Ответ</summary>

`5`. В метод передается копия значения, исходная переменная не меняется. С `ref int x` и `AddOne(ref a)` было бы 6.

</details>
''', links=[
    ('Microsoft Learn: Методы', f'{ML}/programming-guide/classes-and-structs/methods'),
    ('Metanit: Методы', f'{MT}/2.8.php'),
    ('Metanit: Параметры методов', f'{MT}/2.9.php'),
    ('Metanit: ref и out', f'{MT}/2.27.php'),
    ('Metanit: Рекурсивные функции', f'{MT}/2.11.php'),
    ('Metanit: Локальные функции', f'{MT}/2.20.php'),
])

METHOD_STARTER = '''// Реши задачу с помощью своего метода

// ... основной код: чтение данных, вызов метода, вывод

// Методы пишутся ниже, например:
// static bool IsPrime(int n) { ... }
'''

def primes_o(s):
    a, b = map(int, s.split())
    def ip(n):
        if n < 2: return False
        i = 2
        while i * i <= n:
            if n % i == 0: return False
            i += 1
        return True
    r = [x for x in range(a, b+1) if ip(x)]
    return (line(r) if r else 'NONE') + '\n'
m.problem('primes-range', 'Простые на отрезке', 2,
    'Выведи все простые числа на отрезке `[a, b]`. Напиши для этого метод `bool IsPrime(int n)`.',
    'Два целых числа `a b` (1 ≤ a ≤ b ≤ 10⁵).',
    'Простые числа через пробел по возрастанию или `NONE`, если их нет.',
    '''var p = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int a = int.Parse(p[0]), b = int.Parse(p[1]);

var result = new List<int>();
for (int x = a; x <= b; x++)
    if (IsPrime(x))
        result.Add(x);

Console.WriteLine(result.Count > 0 ? string.Join(" ", result) : "NONE");

static bool IsPrime(int n)
{
    if (n < 2) return false;
    for (int d = 2; d * d <= n; d++)
        if (n % d == 0) return false;
    return true;
}''',
    primes_o, ['1 20', '24 28', '2 2', '1 1', '90000 100000', '1 100000'], starter=METHOD_STARTER,
    hints=['Метод `IsPrime` из задачи про простые числа, только с `return false` / `return true`.',
           'В основном коде: цикл от a до b, вызов `IsPrime(x)`.'])

def droot_o(s):
    n = int(s)
    while n >= 10: n = sum(map(int, str(n)))
    return f"{n}\n"
m.problem('digital-root', 'Цифровой корень', 1,
    'Цифровой корень: складываем цифры числа, пока не останется одна цифра. Например, 9875 → 29 → 11 → 2. '
    'Напиши метод `SumDigits` и используй его в цикле.',
    'Одно число `n` (0 ≤ n ≤ 10¹⁸).',
    'Цифровой корень.',
    '''long n = long.Parse(Console.ReadLine());
while (n >= 10)
    n = SumDigits(n);
Console.WriteLine(n);

static long SumDigits(long x)
{
    long s = 0;
    while (x > 0)
    {
        s += x % 10;
        x /= 10;
    }
    return s;
}''',
    droot_o, ['9875', '0', '7', '999999999999999999', '1000000000000000000', '38', str(R.randint(0, 10**18))], starter=METHOD_STARTER)

def powmod_o(s):
    a, n, mm = map(int, s.split()); return f"{pow(a, n, mm)}\n"
m.problem('pow-mod', 'Быстрое возведение в степень', 3,
    'Вычисли aⁿ mod m: остаток от деления aⁿ на m. Степень огромная (до 10¹⁸), поэтому перемножать `a` n раз нельзя. '
    'Используй рекурсию: aⁿ = (aⁿᐟ²)² для четного n и aⁿ = a · aⁿ⁻¹ для нечетного.',
    'Три целых числа `a n m` (0 ≤ a ≤ 10⁹, 0 ≤ n ≤ 10¹⁸, 1 ≤ m ≤ 10⁹).',
    'aⁿ mod m.',
    '''var p = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
long a = long.Parse(p[0]), n = long.Parse(p[1]), m = long.Parse(p[2]);
Console.WriteLine(PowMod(a % m, n, m));

static long PowMod(long a, long n, long m)
{
    if (n == 0) return 1 % m;               // базовый случай
    if (n % 2 == 0)
    {
        long half = PowMod(a, n / 2, m);
        return half * half % m;              // half < m <= 10^9, произведение < 10^18
    }
    return a * PowMod(a, n - 1, m) % m;
}''',
    powmod_o, ['2 10 1000', '3 0 7', '0 0 5', '0 5 7', '5 3 1', '2 1000000000000000000 1000000007', '1000000000 1000000000000000000 999999937',
               '123456789 987654321 1000000000', f"{R.randint(0, 10**9)} {R.randint(0, 10**18)} {R.randint(1, 10**9)}"],
    starter=METHOD_STARTER,
    hints=['Базовый случай: n = 0, ответ 1 (а точнее `1 % m`, ведь m может быть 1).',
           'Для четного n посчитай `half = PowMod(a, n / 2, m)` **один раз** и верни `half * half % m`. Если вызвать дважды, ускорения не будет.',
           'Бери остаток после каждого умножения, чтобы числа не переполнились: все значения меньше m ≤ 10⁹, их произведение меньше 10¹⁸ и влезает в `long`.'])

def hanoi_o(s):
    out = []
    def h(n, a, b, c):
        if n == 0: return
        h(n-1, a, c, b); out.append(f"{a} {c}"); h(n-1, b, a, c)
    n = int(s); h(n, 1, 2, 3)
    return f"{len(out)}\n" + '\n'.join(out) + '\n'
m.problem('hanoi', 'Ханойская башня', 3,
    'Есть три стержня и `n` дисков разного размера, все надеты на стержень 1 (большой снизу). Нужно перенести все '
    'на стержень 3. За ход переносится один верхний диск, класть больший диск на меньший нельзя.\n\n'
    'Выведи минимальное количество ходов, а затем сами ходы.',
    'Одно целое число `n` (1 ≤ n ≤ 15).',
    'В первой строке количество ходов, далее по одному ходу в строке: номер стержня, откуда, и номер, куда.',
    '''int n = int.Parse(Console.ReadLine());
var moves = new System.Text.StringBuilder();
int count = 0;
Move(n, 1, 3, 2);
Console.WriteLine(count);
Console.Write(moves);

// Перенести n дисков с from на to, используя via как запасной
void Move(int n, int from, int to, int via)
{
    if (n == 0) return;
    Move(n - 1, from, via, to);   // убрать n-1 верхних дисков на запасной
    moves.Append(from).Append(' ').Append(to).Append('\\n');  // перенести самый большой
    count++;
    Move(n - 1, via, to, from);   // вернуть n-1 дисков на него
}''',
    hanoi_o, ['2', '1', '3', '4', '10', '15'], starter=METHOD_STARTER,
    hints=['Подумай рекурсивно: чтобы перенести n дисков с 1 на 3, перенеси n-1 верхних на 2, потом самый большой на 3, потом n-1 с 2 на 3.',
           'Сигнатура: `void Move(int n, int from, int to, int via)`. Базовый случай: `n == 0`.',
           'Количество ходов равно 2ⁿ − 1, но проще считать их счетчиком.'])

def minmax_o(s):
    a = list(map(int, s.split()[1:])); return f"{min(a)} {max(a)}\n"
m.problem('min-max-out', 'Минимум и максимум (out)', 1,
    'Найди минимум и максимум массива. Напиши метод `void MinMax(int[] a, out int min, out int max)`, '
    'который находит оба значения за один проход.',
    ARR_FMT + ' 1 ≤ n ≤ 10⁵.',
    'Минимум и максимум через пробел.',
    '''int n = int.Parse(Console.ReadLine());
int[] a = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
MinMax(a, out int lo, out int hi);
Console.WriteLine($"{lo} {hi}");

static void MinMax(int[] a, out int min, out int max)
{
    min = a[0];
    max = a[0];
    foreach (int x in a)
    {
        if (x < min) min = x;
        if (x > max) max = x;
    }
}''',
    minmax_o, [arr_input([4, 1, 9, 7]), arr_input([5]), arr_input([-3, -3]), rnd_arr(100000, -10**9, 10**9)], starter=METHOD_STARTER,
    hints=['Параметрам `out` обязательно нужно присвоить значение внутри метода.', 'Вызов: `MinMax(a, out int lo, out int hi);`'])

def area_o(s):
    x1, y1, x2, y2, x3, y3 = map(int, s.split())
    v = abs((x2-x1)*(y3-y1) - (x3-x1)*(y2-y1))
    return f"{v//2}.{5 if v % 2 else 0}\n"
m.problem('triangle-area', 'Площадь треугольника', 2,
    'Даны координаты трех вершин треугольника. Найди его площадь. Напиши метод `double Area(...)`.\n\n'
    'Формула через координаты: S = |(x₂ − x₁)(y₃ − y₁) − (x₃ − x₁)(y₂ − y₁)| / 2.',
    'Шесть целых чисел `x1 y1 x2 y2 x3 y3` через пробел (по модулю до 10⁴).',
    'Площадь ровно с одним знаком после точки.',
    '''long[] c = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(long.Parse).ToArray();
double s = Area(c[0], c[1], c[2], c[3], c[4], c[5]);
Console.WriteLine(s.ToString("F1"));

static double Area(long x1, long y1, long x2, long y2, long x3, long y3)
{
    long cross = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1);
    return Math.Abs(cross) / 2.0;
}''',
    area_o, ['0 0 4 0 0 3', '0 0 1 0 0 1', '1 1 2 2 3 3', '-10000 -10000 10000 -10000 0 10000', '3 7 -2 5 6 -1', line(ints(6, -10**4, 10**4))],
    starter=METHOD_STARTER,
    hints=['Посчитай выражение под модулем в `long`, возьми `Math.Abs` и раздели на `2.0`.', 'Вывод с одним знаком: `ToString("F1")`.'])

def binom_o(s):
    import math
    n, k = map(int, s.split()); return f"{math.comb(n, k)}\n"
m.problem('binomial', 'Число сочетаний', 2,
    'Сколькими способами можно выбрать `k` предметов из `n`? Это биномиальный коэффициент C(n, k). '
    'Используй рекурсивную формулу C(n, k) = C(n−1, k−1) + C(n−1, k), где C(n, 0) = C(n, n) = 1, '
    'и **запоминай** уже посчитанные значения (мемоизация), иначе рекурсия будет работать очень долго.',
    'Два целых числа `n k` (0 ≤ k ≤ n ≤ 60).',
    'C(n, k).',
    '''var p = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
int n = int.Parse(p[0]), k = int.Parse(p[1]);
long[,] memo = new long[n + 1, n + 1];
Console.WriteLine(C(n, k));

long C(int n, int k)
{
    if (k == 0 || k == n) return 1;
    if (memo[n, k] != 0) return memo[n, k];    // уже считали
    return memo[n, k] = C(n - 1, k - 1) + C(n - 1, k);
}''',
    binom_o, ['5 2', '0 0', '10 0', '10 10', '60 30', '52 5', '40 20', '59 29'], starter=METHOD_STARTER,
    hints=['Без запоминания C(60, 30) вызовет метод примерно 10¹⁷ раз.',
           'Заведи таблицу `long[,] memo` и перед вычислением проверяй, нет ли там уже ответа.'])

# =====================================================================
m = Module(8, 'collections', 'Коллекции', 'List, Dictionary, HashSet, Stack, Queue')

m.lesson('l1', 'List, Dictionary и компания', r'''
Массив как парковка с фиксированным числом мест. А если заранее неизвестно, сколько будет машин?
Нужны **коллекции**: они растут и уменьшаются сами. Все они живут в `System.Collections.Generic`
(уже подключено).

## List&lt;T&gt;: резиновый массив

```csharp
var list = new List<int>();     // <int> значит "список целых чисел"
list.Add(5);
list.Add(3);
list.Add(8);
Console.WriteLine(list.Count);  // 3 (у массива было Length)
Console.WriteLine(list[0]);     // 5
list.Remove(3);                 // удалить значение 3
list.RemoveAt(0);               // удалить по индексу
list.Insert(0, 42);
list.Sort();
Console.WriteLine(list.Contains(8));
Console.WriteLine(string.Join(" ", list));
```

## Dictionary&lt;TKey, TValue&gt;: словарь

Как телефонная книга: по **ключу** (имени) мгновенно находим **значение** (номер).

```csharp
var phones = new Dictionary<string, string>();
phones["Max"] = "+380 50 111";
phones["Anna"] = "+380 67 222";

Console.WriteLine(phones["Max"]);
if (phones.TryGetValue("Bob", out string num))
    Console.WriteLine(num);
else
    Console.WriteLine("Нет такого");

foreach (var (name, phone) in phones)   // или foreach (var kv in phones) с kv.Key, kv.Value
    Console.WriteLine($"{name}: {phone}");
```

Самый частый прием: **подсчет частот**.

```csharp
string[] words = { "a", "b", "a", "c", "a" };
var freq = new Dictionary<string, int>();
foreach (var w in words)
    freq[w] = freq.GetValueOrDefault(w) + 1;
Console.WriteLine(freq["a"]); // 3
```

## HashSet&lt;T&gt;: множество без повторов

```csharp
var seen = new HashSet<int>();
Console.WriteLine(seen.Add(5));  // True: добавлено
Console.WriteLine(seen.Add(5));  // False: уже было
Console.WriteLine(seen.Contains(5));
Console.WriteLine(seen.Count);   // 1
```

`Contains` у `HashSet` и `ContainsKey` у `Dictionary` работают почти мгновенно,
а `List.Contains` перебирает весь список. Для 10⁵ проверок это разница между 0.01 с и минутами.

## Stack и Queue

* `Stack<T>` это стопка тарелок: последним положил, первым взял (`Push`, `Pop`, `Peek`).
* `Queue<T>` это очередь в кассу: первым пришел, первым ушел (`Enqueue`, `Dequeue`, `Peek`).

```csharp
var stack = new Stack<char>();
stack.Push('a'); stack.Push('b');
Console.WriteLine(stack.Pop());   // b

var queue = new Queue<string>();
queue.Enqueue("first"); queue.Enqueue("second");
Console.WriteLine(queue.Dequeue()); // first
```

| Нужно | Бери |
|---|---|
| список с порядком и индексами | `List<T>` |
| найти значение по ключу, считать частоты | `Dictionary<K, V>` |
| уникальные значения, быстрое "есть ли" | `HashSet<T>` |
| последний пришел, первый ушел | `Stack<T>` |
| первый пришел, первый ушел | `Queue<T>` |

> **Частая ошибка новичка.** `freq[w]++` для ключа, которого еще нет в словаре, бросит
> `KeyNotFoundException`. Используй `GetValueOrDefault` или проверку `ContainsKey`.
> Вторая ловушка: удалять элементы из списка внутри `foreach` по этому же списку нельзя
> (`InvalidOperationException`).

## Проверь себя

Какую коллекцию взять, чтобы проверить, встречалось ли уже слово, если слов миллион?

<details><summary>Ответ</summary>

`HashSet<string>`: проверка `Contains` почти мгновенная. У `List` она перебирает все элементы.

</details>
''', links=[
    ('Microsoft Learn: Коллекции и структуры данных', 'https://learn.microsoft.com/ru-ru/dotnet/standard/collections/'),
    ('Metanit: List', f'{MT}/4.5.php'),
    ('Metanit: Dictionary', f'{MT}/4.9.php'),
    ('Metanit: Stack', f'{MT}/4.8.php'),
    ('Metanit: Queue', f'{MT}/4.7.php'),
])

m.problem('distinct-count', 'Сколько разных чисел', 1,
    'Посчитай, сколько различных чисел в массиве.',
    ARR_FMT + ' 1 ≤ n ≤ 2·10⁵, числа по модулю до 10⁹.',
    'Количество различных чисел.',
    '''int n = int.Parse(Console.ReadLine());
var set = new HashSet<int>();
foreach (var part in Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries))
    set.Add(int.Parse(part));
Console.WriteLine(set.Count);''',
    lambda s: f"{len(set(s.split()[1:]))}\n",
    [arr_input([1, 2, 2, 3, 3, 3]), arr_input([7]), arr_input([5, 5, 5]), rnd_arr(200000, -10**9, 10**9), rnd_arr(200000, 1, 1000)],
    hints=['Добавь все числа в `HashSet<int>`: повторы он сам отбросит. Ответ: `Count`.'])

def uniq_o(s):
    seen = set(); out = []
    for x in s.split()[1:]:
        if x not in seen: seen.add(x); out.append(x)
    return line(out) + '\n'
m.problem('unique-order', 'Убрать повторы', 1,
    'Удали из массива повторяющиеся элементы, оставив **первое** вхождение каждого, и сохрани порядок.',
    ARR_FMT + ' 1 ≤ n ≤ 2·10⁵.',
    'Элементы без повторов через пробел.',
    '''int n = int.Parse(Console.ReadLine());
var seen = new HashSet<int>();
var result = new List<int>();
foreach (var part in Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries))
{
    int x = int.Parse(part);
    if (seen.Add(x))          // Add вернет false, если число уже было
        result.Add(x);
}
Console.WriteLine(string.Join(" ", result));''',
    uniq_o, [arr_input([3, 1, 3, 2, 1, 5]), arr_input([1]), arr_input([2, 2, 2]), rnd_arr(200000, -50, 50), rnd_arr(200000, -10**9, 10**9)],
    hints=['`HashSet` для проверки "уже было?" и `List` для ответа в нужном порядке.',
           'Проверка `list.Contains` на 2·10⁵ элементах слишком медленная, `HashSet.Contains` нет.'])

def freq_o(s):
    from collections import Counter
    c = Counter(s.split())
    return ''.join(f"{w} {k}\n" for w, k in sorted(c.items(), key=lambda t: (-t[1], t[0])))
m.problem('word-freq', 'Частота слов', 2,
    'Посчитай, сколько раз встречается каждое слово. Выведи слова по убыванию частоты, а при равной частоте '
    'по алфавиту.',
    'Одна строка из слов (строчные латинские буквы), разделенных пробелами. Всего слов до 10⁵.',
    'Для каждого различного слова строка вида `слово количество`.',
    '''var freq = new Dictionary<string, int>();
foreach (var w in Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries))
    freq[w] = freq.GetValueOrDefault(w) + 1;

var list = freq.ToList();
list.Sort((x, y) =>
{
    if (x.Value != y.Value) return y.Value.CompareTo(x.Value);    // по убыванию частоты
    return string.CompareOrdinal(x.Key, y.Key);                    // по алфавиту
});
foreach (var (word, count) in list)
    Console.WriteLine($"{word} {count}");''',
    freq_o, ['the cat and the dog and the bird', 'one', 'b a c a b', ' '.join(R.choice(WORDS) for _ in range(100000))],
    hints=['Посчитай частоты в `Dictionary<string, int>`.',
           'Для сортировки превратить словарь в список пар (`ToList()`) и вызвать `Sort` со своим сравнением: сначала по `Value` убыванием, потом по `Key`.',
           'Сравнивай строки через `string.CompareOrdinal`, это обычный порядок символов a < b < c.'])

def br_o(s):
    st = []; pairs = {')': '(', ']': '[', '}': '{'}
    for c in s.strip():
        if c in '([{': st.append(c)
        else:
            if not st or st[-1] != pairs[c]: return 'NO\n'
            st.pop()
    return ('YES' if not st else 'NO') + '\n'
def gen_br(n):
    s = []; st = []
    for _ in range(n):
        if st and R.random() < 0.5:
            s.append({'(': ')', '[': ']', '{': '}'}[st.pop()])
        else:
            c = R.choice('([{'); st.append(c); s.append(c)
    while st: s.append({'(': ')', '[': ']', '{': '}'}[st.pop()])
    return ''.join(s)
m.problem('brackets', 'Правильная скобочная последовательность', 2,
    'Дана строка из скобок `()[]{}`. Проверь, правильная ли она: каждая открывающая скобка закрыта скобкой того же типа '
    'и в правильном порядке. `([]{})` правильная, `([)]` и `((` нет.',
    'Одна строка из скобок длиной от 1 до 10⁵.',
    '`YES` или `NO`.',
    '''string s = Console.ReadLine().Trim();
var stack = new Stack<char>();
bool ok = true;
foreach (char c in s)
{
    if (c == '(' || c == '[' || c == '{')
    {
        stack.Push(c);
        continue;
    }
    char need = c == ')' ? '(' : c == ']' ? '[' : '{';
    if (stack.Count == 0 || stack.Pop() != need)
    {
        ok = false;
        break;
    }
}
if (stack.Count > 0) ok = false;
Console.WriteLine(ok ? "YES" : "NO");''',
    br_o, ['([]{})', '([)]', '((', ')', '()', '{[()()]}', '}{', gen_br(100000), gen_br(1000) + ')', '(' + gen_br(5000)],
    hints=['Открывающие скобки клади в `Stack<char>`.',
           'Закрывающая скобка должна совпасть с верхушкой стека. Если стек пуст или скобка не та, ответ NO.',
           'В конце стек должен быть пустым.'])

def qs_o(s):
    t = s.split('\n'); q = int(t[0]); dq = []; out = []; head = 0
    for i in range(q):
        c = t[1+i].split()
        if c[0] == 'push': dq.append(c[1]); out.append('ok')
        elif c[0] == 'pop':
            if head < len(dq): out.append(dq[head]); head += 1
            else: out.append('error')
        elif c[0] == 'front': out.append(dq[head] if head < len(dq) else 'error')
        else: out.append(str(len(dq) - head))
    return '\n'.join(out) + '\n'
def gen_q(n):
    lines = [str(n)]
    for _ in range(n):
        r = R.random()
        lines.append(f"push {R.randint(-10**9, 10**9)}" if r < 0.45 else 'pop' if r < 0.75 else 'front' if r < 0.9 else 'size')
    return '\n'.join(lines) + '\n'
m.problem('queue', 'Очередь', 2,
    'Реализуй работу очереди. Команды:\n\n'
    '* `push x` добавить число в конец очереди, вывести `ok`;\n'
    '* `pop` удалить первый элемент и вывести его;\n'
    '* `front` вывести первый элемент, не удаляя;\n'
    '* `size` вывести количество элементов.\n\n'
    'Если для `pop` или `front` очередь пуста, выведи `error`.',
    'В первой строке количество команд `q` (1 ≤ q ≤ 2·10⁵), далее по команде в строке.',
    'Результат каждой команды в отдельной строке.',
    '''int q = int.Parse(Console.ReadLine());
var queue = new Queue<string>();
var sb = new System.Text.StringBuilder();
for (int i = 0; i < q; i++)
{
    var cmd = Console.ReadLine().Split(' ');
    switch (cmd[0])
    {
        case "push":
            queue.Enqueue(cmd[1]);
            sb.AppendLine("ok");
            break;
        case "pop":
            sb.AppendLine(queue.Count > 0 ? queue.Dequeue() : "error");
            break;
        case "front":
            sb.AppendLine(queue.Count > 0 ? queue.Peek() : "error");
            break;
        case "size":
            sb.AppendLine(queue.Count.ToString());
            break;
    }
}
Console.Write(sb);''',
    qs_o, ['6\npush 5\npush 7\nfront\npop\nsize\npop\n', '3\npop\nfront\nsize\n', gen_q(50), gen_q(200000)],
    hints=['`Queue<string>` подходит идеально: `Enqueue`, `Dequeue`, `Peek`, `Count`.', 'Команды удобно разбирать через `switch` по первому слову.'])

def pb_o(s):
    t = s.split('\n'); n = int(t[0]); d = {}
    for i in range(n):
        name, num = t[1+i].split(); d[name] = num
    q = int(t[1+n]); return ''.join(d.get(t[2+n+i].strip(), 'Not found') + '\n' for i in range(q))
def gen_pb(n, q):
    names = [''.join(R.choice('abcdefghij') for _ in range(R.randint(3, 8))) for _ in range(n)]
    lines = [str(n)] + [f"{nm} {R.randint(1000000, 9999999)}" for nm in names] + [str(q)]
    lines += [R.choice(names) if R.random() < 0.7 else 'zz' + str(R.randint(1, 99)) for _ in range(q)]
    return '\n'.join(lines) + '\n'
m.problem('phonebook', 'Телефонная книга', 1,
    'В книге `n` записей "имя номер". Если имя встречается несколько раз, действует **последняя** запись. '
    'Ответь на `q` запросов: номер по имени или `Not found`.',
    'В первой строке `n`, далее `n` строк `имя номер`. Затем `q` и `q` строк с именами. 1 ≤ n, q ≤ 10⁵.',
    'Ответ на каждый запрос в отдельной строке.',
    '''int n = int.Parse(Console.ReadLine());
var book = new Dictionary<string, string>();
for (int i = 0; i < n; i++)
{
    var p = Console.ReadLine().Split(' ');
    book[p[0]] = p[1];          // индексатор перезапишет старую запись
}
int q = int.Parse(Console.ReadLine());
var sb = new System.Text.StringBuilder();
for (int i = 0; i < q; i++)
{
    string name = Console.ReadLine().Trim();
    sb.AppendLine(book.TryGetValue(name, out var number) ? number : "Not found");
}
Console.Write(sb);''',
    pb_o, ['3\nmax 111\nanna 222\nmax 333\n3\nmax\nbob\nanna\n', '1\na 1\n1\nb\n', gen_pb(100, 100), gen_pb(100000, 100000)],
    hints=['`Dictionary<string, string>`. Запись `book[name] = number` и добавляет, и перезаписывает.',
           '`book.Add` упадет на повторном имени, поэтому используй индексатор.', '`TryGetValue` для запроса.'])

def two_o(s):
    t = s.split('\n'); n, x = map(int, t[0].split()); a = list(map(int, t[1].split())); seen = set()
    for v in a:
        if x - v in seen: return 'YES\n'
        seen.add(v)
    return 'NO\n'
m.problem('two-sum', 'Пара с заданной суммой', 2,
    'Есть ли в массиве два элемента **с разными номерами**, сумма которых равна `x`?',
    'В первой строке `n` и `x` (2 ≤ n ≤ 2·10⁵, |x| ≤ 2·10⁹), во второй `n` целых чисел (по модулю до 10⁹).',
    '`YES` или `NO`.',
    '''var first = Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries);
long x = long.Parse(first[1]);
var seen = new HashSet<long>();
bool found = false;
foreach (var part in Console.ReadLine().Split(' ', StringSplitOptions.RemoveEmptyEntries))
{
    long v = long.Parse(part);
    if (seen.Contains(x - v)) { found = true; break; }
    seen.Add(v);
}
Console.WriteLine(found ? "YES" : "NO");''',
    two_o, ['5 9\n2 7 11 15 1\n', '3 10\n5 1 2\n', '2 10\n5 5\n', '2 4\n2 3\n', '3 -2\n-1 0 -1\n',
            f"200000 {R.randint(-10**9, 10**9)}\n{line(ints(200000, -10**9, 10**9))}\n",
            f"200000 1\n{line([2*R.randint(-10**8, 10**8) for _ in range(200000)])}\n"],
    hints=['Перебор всех пар это 2·10¹⁰ операций, слишком медленно.',
           'Иди по массиву и для каждого `v` спрашивай: встречалось ли раньше число `x - v`? Встреченные храни в `HashSet`.',
           'Сумма может выйти за `int`: используй `long`.'])
