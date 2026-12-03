"""40 задач раздела "Задачи". Запуск: python3 tasks.py (сервер SharpLearn должен работать)."""
from taskfw import *

def ri(lo, hi): return R.randint(lo, hi)
def rl(n, lo, hi): return [R.randint(lo, hi) for _ in range(n)]
def rs(n, alpha='abcdefghijklmnopqrstuvwxyz'): return ''.join(R.choice(alpha) for _ in range(n))

# =====================================================================
topic('arrays', 'Массивы и хеширование', ['m05', 'm08'], '''
Половина задач на собеседованиях начинается с массива. Главный прием темы: **хеш-таблица**
(`HashSet`, `Dictionary`) превращает поиск "встречалось ли уже?" из прохода по всему массиву в одну операцию.
Так решение за O(n²) с двумя вложенными циклами становится решением за O(n).
''')

def two_sum_case(n, lo, hi):
    while True:
        a = R.sample(range(lo, hi), n)
        i, j = sorted(R.sample(range(n), 2))
        t = a[i] + a[j]
        pairs = [(x, y) for x in range(n) for y in range(x + 1, n) if a[x] + a[y] == t] if n <= 300 else None
        if pairs is None:
            s = {}; cnt = 0
            for k, v in enumerate(a):
                if t - v in s: cnt += 1
                s[v] = k
            if cnt == 1: return [a, t]
        elif len(pairs) == 1:
            return [a, t]

def two_sum_o(nums, target):
    seen = {}
    for i, v in enumerate(nums):
        if target - v in seen: return [seen[target - v], i]
        seen[v] = i

task('two-sum', 'Сумма двух', 1, 'arrays', (1, 'Two Sum', 'two-sum'),
    'TwoSum', [('nums', 'int[]'), ('target', 'int')], 'int[]',
    '''Дан массив целых чисел `nums` и число `target`. Найди **два разных индекса** `i` и `j`, такие что
`nums[i] + nums[j] == target`, и верни их в массиве. Гарантируется, что подходящая пара ровно одна.
Порядок индексов в ответе не важен.''',
    '* 2 ≤ nums.Length ≤ 10⁴\n* −10⁹ ≤ nums[i], target ≤ 10⁹\n* ответ существует и единственен',
    '''public class Solution {
    public int[] TwoSum(int[] nums, int target) {
        // число -> индекс, где оно встретилось
        var seen = new Dictionary<int, int>();
        for (int i = 0; i < nums.Length; i++) {
            int need = target - nums[i];
            if (seen.TryGetValue(need, out int j))
                return new[] { j, i };
            seen[nums[i]] = i;
        }
        return new int[0];
    }
}''',
    two_sum_o,
    [[[3, 8, 12, 5], 17], [[4, 4, 1], 8], [[-3, 10, 7], 4], [[0, 1, -1, 5], 0], two_sum_case(50, -100, 100),
     two_sum_case(300, -10**6, 10**6), two_sum_case(10000, -10**9, 10**9), [[10**9, -10**9, 1], 0]],
    samples=2, compare='unordered',
    hints=['Простой способ: два вложенных цикла по всем парам. Работает, но за O(n²).',
           'Для каждого `nums[i]` нужное второе число известно заранее: `target - nums[i]`. Встречалось ли оно раньше?',
           'Храни уже пройденные числа в `Dictionary<int, int>`: число и его индекс.'])

task('contains-duplicate', 'Есть ли повторы', 1, 'arrays', (217, 'Contains Duplicate', 'contains-duplicate'),
    'ContainsDuplicate', [('nums', 'int[]')], 'bool',
    'Верни `true`, если какое-то число встречается в массиве хотя бы дважды, и `false`, если все числа разные.',
    '* 1 ≤ nums.Length ≤ 10⁵\n* −10⁹ ≤ nums[i] ≤ 10⁹',
    '''public class Solution {
    public bool ContainsDuplicate(int[] nums) {
        var seen = new HashSet<int>();
        foreach (int x in nums) {
            if (!seen.Add(x))      // Add вернет false, если число уже было
                return true;
        }
        return false;
    }
}''',
    lambda nums: len(set(nums)) != len(nums),
    [[[5, 1, 9, 1]], [[2, 4, 6]], [[7]], [[0, 0]], [R.sample(range(-10**9, 10**9), 1000)], [rl(1000, 1, 600)],
     [R.sample(range(10**5), 10**4) + [77]]],
    hints=['Сравнивать каждую пару долго. Какая коллекция умеет быстро отвечать "это уже было?"',
           '`HashSet<int>.Add` возвращает `false`, если элемент уже есть.'])

task('valid-anagram', 'Анаграмма', 1, 'arrays', (242, 'Valid Anagram', 'valid-anagram'),
    'IsAnagram', [('s', 'string'), ('t', 'string')], 'bool',
    'Строки `s` и `t` состоят из строчных латинских букв. Верни `true`, если `t` получается из `s` перестановкой букв.',
    '* 1 ≤ s.Length, t.Length ≤ 5·10⁴\n* только буквы a-z',
    '''public class Solution {
    public bool IsAnagram(string s, string t) {
        if (s.Length != t.Length) return false;
        int[] count = new int[26];
        foreach (char c in s) count[c - 'a']++;
        foreach (char c in t) count[c - 'a']--;
        foreach (int x in count)
            if (x != 0) return false;
        return true;
    }
}''',
    lambda s, t: sorted(s) == sorted(t),
    [['listen', 'silent'], ['code', 'coda'], ['a', 'a'], ['ab', 'a'], ['aacc', 'ccac'], [rs(500, 'abc'), rs(500, 'abc')],
     (lambda x: [x, ''.join(R.sample(x, len(x)))])(rs(2000)), ['rat', 'car']],
    hints=['Отсортировать обе строки и сравнить: просто, O(n log n).',
           'Быстрее: массив счетчиков `int[26]`. Для `s` прибавляй, для `t` вычитай.'])

def missing_case(n):
    a = list(range(n + 1)); a.remove(ri(0, n)); R.shuffle(a); return [a]
task('missing-number', 'Пропавшее число', 1, 'arrays', (268, 'Missing Number', 'missing-number'),
    'MissingNumber', [('nums', 'int[]')], 'int',
    'В массиве `n` различных чисел из диапазона от 0 до n, одно из чисел этого диапазона пропало. Найди его.',
    '* 1 ≤ n ≤ 10⁴\n* все числа различны',
    '''public class Solution {
    public int MissingNumber(int[] nums) {
        int n = nums.Length;
        long expected = (long)n * (n + 1) / 2;   // сумма 0 + 1 + ... + n
        long actual = 0;
        foreach (int x in nums) actual += x;
        return (int)(expected - actual);
    }
}''',
    lambda nums: (len(nums) * (len(nums) + 1) // 2) - sum(nums),
    [[[3, 0, 1]], [[1]], [[0]], [[1, 2]], missing_case(10), missing_case(1000), missing_case(10000)],
    hints=['Сумма всех чисел от 0 до n известна по формуле n(n+1)/2.', 'Ответ: формула минус сумма массива.'])

def single_case(n):
    vals = R.sample(range(-3 * 10**4, 3 * 10**4), n + 1)
    a = vals[:n] * 2 + [vals[n]]; R.shuffle(a); return [a]
task('single-number', 'Единственный без пары', 1, 'arrays', (136, 'Single Number', 'single-number'),
    'SingleNumber', [('nums', 'int[]')], 'int',
    '''Каждое число в массиве встречается ровно два раза, и только одно встречается один раз. Найди его.

Попробуй решить без дополнительной памяти: подойдет операция `^` (исключающее ИЛИ).''',
    '* 1 ≤ nums.Length ≤ 3·10⁴ (длина нечетная)\n* −3·10⁴ ≤ nums[i] ≤ 3·10⁴',
    '''public class Solution {
    public int SingleNumber(int[] nums) {
        // x ^ x = 0 и x ^ 0 = x, поэтому пары взаимно уничтожаются
        int result = 0;
        foreach (int x in nums) result ^= x;
        return result;
    }
}''',
    lambda nums: [x for x in set(nums) if nums.count(x) == 1][0] if len(nums) < 2000 else __import__('functools').reduce(lambda a, b: a ^ b, nums),
    [[[4, 7, 4]], [[9]], [[1, -2, 1]], single_case(10), single_case(500), single_case(10000)],
    hints=['Можно посчитать количество каждого числа в `Dictionary`.',
           'Без памяти: `a ^ a = 0`, `a ^ 0 = a`, порядок не важен. Что даст XOR всех чисел?'])

def major_case(n):
    m = ri(-10**9, 10**9); k = n // 2 + 1 + ri(0, n // 4)
    a = [m] * k + rl(n - k, -10**9, 10**9); R.shuffle(a); return [a]
task('majority-element', 'Элемент большинства', 1, 'arrays', (169, 'Majority Element', 'majority-element'),
    'MajorityElement', [('nums', 'int[]')], 'int',
    'Одно из чисел встречается в массиве **больше половины раз**. Найди его.',
    '* 1 ≤ nums.Length ≤ 5·10⁴\n* такой элемент всегда существует',
    '''public class Solution {
    public int MajorityElement(int[] nums) {
        // Алгоритм голосования Бойера-Мура
        int candidate = 0, count = 0;
        foreach (int x in nums) {
            if (count == 0) candidate = x;
            count += x == candidate ? 1 : -1;
        }
        return candidate;
    }
}''',
    lambda nums: max(set(nums), key=nums.count) if len(nums) < 3000 else __import__('collections').Counter(nums).most_common(1)[0][0],
    [[[2, 5, 2]], [[7, 7, 1, 7, 3, 7]], [[1]], major_case(11), major_case(1000), major_case(50000)],
    hints=['Подсчитай частоты в `Dictionary` и найди максимум.',
           'Есть хитрый способ без памяти: алгоритм голосования. Счетчик +1 за своего кандидата, −1 за чужого.'])

task('move-zeroes', 'Нули в конец', 1, 'arrays', (283, 'Move Zeroes', 'move-zeroes'),
    'MoveZeroes', [('nums', 'int[]')], 'void',
    '''Перемести все нули в конец массива, сохранив порядок остальных чисел.
Измени массив **на месте**: метод ничего не возвращает, проверяется сам массив `nums` после вызова.''',
    '* 1 ≤ nums.Length ≤ 10⁴',
    '''public class Solution {
    public void MoveZeroes(int[] nums) {
        int write = 0;                      // куда ставить следующий ненулевой
        for (int i = 0; i < nums.Length; i++)
            if (nums[i] != 0)
                nums[write++] = nums[i];
        while (write < nums.Length)
            nums[write++] = 0;
    }
}''',
    lambda nums: [x for x in nums if x != 0] + [0] * nums.count(0),
    [[[0, 3, 0, 5, 9]], [[0]], [[1, 2]], [[0, 0, 1]], [[R.choice([0, 0, ri(-9, 9)]) for _ in range(100)]], [[R.choice([0, ri(-10**9, 10**9)]) for _ in range(10000)]]],
    output_param=0,
    hints=['Заведи индекс `write`: куда класть очередное ненулевое число.',
           'После прохода заполни остаток массива нулями.'])

def dis_case(n):
    return [[ri(1, n) for _ in range(n)]]
task('disappeared-numbers', 'Пропавшие числа', 1, 'arrays', (448, 'Find All Numbers Disappeared in an Array', 'find-all-numbers-disappeared-in-an-array'),
    'FindDisappearedNumbers', [('nums', 'int[]')], 'IList<int>',
    'В массиве длины n все числа от 1 до n, но некоторые повторяются, а некоторые пропали. Верни все пропавшие числа (в любом порядке).',
    '* 1 ≤ n ≤ 10⁵\n* 1 ≤ nums[i] ≤ n',
    '''public class Solution {
    public IList<int> FindDisappearedNumbers(int[] nums) {
        int n = nums.Length;
        bool[] present = new bool[n + 1];
        foreach (int x in nums) present[x] = true;
        var result = new List<int>();
        for (int v = 1; v <= n; v++)
            if (!present[v]) result.Add(v);
        return result;
    }
}''',
    lambda nums: sorted(set(range(1, len(nums) + 1)) - set(nums)),
    [[[4, 3, 2, 7, 7, 2, 3, 1]], [[1, 1]], [[1]], [[2, 2, 2]], dis_case(50), dis_case(10000)],
    compare='unordered',
    hints=['Отметь в массиве `bool[n + 1]`, какие числа встретились.',
           'Метод возвращает `IList<int>`: подойдет `List<int>`.'])

# =====================================================================
topic('two-pointers', 'Два указателя', ['m05', 'm06'], '''
Два индекса идут по массиву или строке: навстречу друг другу с двух концов или оба слева направо
с разной скоростью. Так многие задачи решаются за один проход без вложенных циклов.
''')

def pal_o(s):
    t = [c.lower() for c in s if c.isalnum()]; return t == t[::-1]
task('valid-palindrome', 'Палиндром из букв и цифр', 1, 'two-pointers', (125, 'Valid Palindrome', 'valid-palindrome'),
    'IsPalindrome', [('s', 'string')], 'bool',
    '''Проверь, читается ли строка одинаково в обе стороны, если оставить только латинские буквы и цифры
и не различать большие и маленькие буквы. Например, `"Never odd or even!"` это палиндром.''',
    '* 1 ≤ s.Length ≤ 2·10⁵\n* печатаемые ASCII-символы',
    '''public class Solution {
    public bool IsPalindrome(string s) {
        int i = 0, j = s.Length - 1;
        while (i < j) {
            if (!char.IsLetterOrDigit(s[i])) { i++; continue; }
            if (!char.IsLetterOrDigit(s[j])) { j--; continue; }
            if (char.ToLower(s[i]) != char.ToLower(s[j])) return false;
            i++;
            j--;
        }
        return true;
    }
}''',
    pal_o,
    [['Never odd or even!'], ['Not a palindrome'], [' '], ['0P'], ['Aba'], ['.,'], ['Step on no pets'], ['1a2'], ['x' * 1000 + 'y' + 'x' * 1000],
     ['ab' * 1000 + 'a']],
    hints=['Два указателя: `i` слева, `j` справа. Пропускай символы, которые не `char.IsLetterOrDigit`.',
           'Сравнивай `char.ToLower(s[i])` и `char.ToLower(s[j])`.'])

task('reverse-string', 'Развернуть массив символов', 1, 'two-pointers', (344, 'Reverse String', 'reverse-string'),
    'ReverseString', [('s', 'char[]')], 'void',
    'Разверни массив символов **на месте**, без второго массива. Проверяется сам массив `s` после вызова.',
    '* 1 ≤ s.Length ≤ 10⁵',
    '''public class Solution {
    public void ReverseString(char[] s) {
        for (int i = 0, j = s.Length - 1; i < j; i++, j--)
            (s[i], s[j]) = (s[j], s[i]);
    }
}''',
    lambda s: s[::-1],
    [[list('sharp')], [list('ab')], [list('x')], [list('racecar')], [list(rs(1000))]],
    output_param=0,
    hints=['Меняй местами первый и последний, второй и предпоследний и так далее.', 'Обмен: `(s[i], s[j]) = (s[j], s[i]);`'])

def merge_case(m, n, lo=-100, hi=100):
    a = sorted(rl(m, lo, hi)); b = sorted(rl(n, lo, hi)); return [a + [0] * n, m, b, n]
task('merge-sorted', 'Слияние отсортированных массивов', 1, 'two-pointers', (88, 'Merge Sorted Array', 'merge-sorted-array'),
    'Merge', [('nums1', 'int[]'), ('m', 'int'), ('nums2', 'int[]'), ('n', 'int')], 'void',
    '''Массивы `nums1` и `nums2` отсортированы по неубыванию. В `nums1` значимы первые `m` элементов,
а в конце есть `n` свободных мест (там нули). В `nums2` ровно `n` элементов.

Слей `nums2` в `nums1` так, чтобы `nums1` стал отсортированным массивом из `m + n` элементов. Проверяется `nums1`.''',
    '* 0 ≤ m, n ≤ 200\n* nums1.Length == m + n',
    '''public class Solution {
    public void Merge(int[] nums1, int m, int[] nums2, int n) {
        // Заполняем с конца: так не затираем непросмотренные элементы nums1
        int i = m - 1, j = n - 1, k = m + n - 1;
        while (j >= 0) {
            if (i >= 0 && nums1[i] > nums2[j])
                nums1[k--] = nums1[i--];
            else
                nums1[k--] = nums2[j--];
        }
    }
}''',
    lambda a, m, b, n: sorted(a[:m] + b),
    [[[1, 4, 9, 0, 0], 3, [2, 5], 2], [[1], 1, [], 0], [[0], 0, [3], 1], [[2, 2, 0, 0], 2, [1, 2], 2], merge_case(5, 7), merge_case(200, 200), merge_case(0, 50)],
    output_param=0,
    hints=['Если заполнять с начала, придется сдвигать элементы `nums1`. А если с конца?',
           'Три указателя: последний значимый в `nums1`, последний в `nums2` и последняя свободная позиция.'])

task('sorted-squares', 'Квадраты отсортированного массива', 1, 'two-pointers', (977, 'Squares of a Sorted Array', 'squares-of-a-sorted-array'),
    'SortedSquares', [('nums', 'int[]')], 'int[]',
    'Массив отсортирован по неубыванию, в нем могут быть отрицательные числа. Верни массив квадратов этих чисел, тоже отсортированный. Попробуй за O(n).',
    '* 1 ≤ nums.Length ≤ 10⁴\n* −10⁴ ≤ nums[i] ≤ 10⁴',
    '''public class Solution {
    public int[] SortedSquares(int[] nums) {
        int n = nums.Length;
        int[] result = new int[n];
        int i = 0, j = n - 1;
        // Самый большой квадрат всегда на одном из краев
        for (int k = n - 1; k >= 0; k--) {
            if (Math.Abs(nums[i]) > Math.Abs(nums[j]))
                result[k] = nums[i] * nums[i++];
            else
                result[k] = nums[j] * nums[j--];
        }
        return result;
    }
}''',
    lambda nums: sorted(x * x for x in nums),
    [[[-5, -2, 0, 3, 4]], [[-3, -1]], [[2]], [[-10000, 10000]], [sorted(rl(100, -50, 50))], [sorted(rl(10000, -10**4, 10**4))]],
    hints=['Самый простой способ: возвести в квадрат и `Array.Sort`. Это O(n log n).',
           'Наибольший квадрат дают крайние элементы. Заполняй ответ с конца, двигая указатель на том краю, где модуль больше.'])

def ts2_case(n):
    while True:
        a = sorted(R.sample(range(-1000, 1000), n))
        i, j = sorted(R.sample(range(n), 2)); t = a[i] + a[j]
        if sum(1 for x in range(n) for y in range(x + 1, n) if a[x] + a[y] == t) == 1: return [a, t]
def ts2_o(a, t):
    i, j = 0, len(a) - 1
    while a[i] + a[j] != t:
        if a[i] + a[j] < t: i += 1
        else: j -= 1
    return [i + 1, j + 1]
task('two-sum-sorted', 'Сумма двух в отсортированном массиве', 2, 'two-pointers', (167, 'Two Sum II - Input Array Is Sorted', 'two-sum-ii-input-array-is-sorted'),
    'TwoSum', [('numbers', 'int[]'), ('target', 'int')], 'int[]',
    '''Массив `numbers` отсортирован по неубыванию. Найди два элемента с суммой `target` и верни их
**номера, считая с 1**, в порядке возрастания. Решение одно. Используй O(1) дополнительной памяти.''',
    '* 2 ≤ numbers.Length ≤ 3·10⁴\n* ответ существует и единственен',
    '''public class Solution {
    public int[] TwoSum(int[] numbers, int target) {
        int i = 0, j = numbers.Length - 1;
        while (i < j) {
            int sum = numbers[i] + numbers[j];
            if (sum == target) return new[] { i + 1, j + 1 };
            if (sum < target) i++;   // нужна сумма больше: сдвигаем левый
            else j--;                // нужна меньше: сдвигаем правый
        }
        return new int[0];
    }
}''',
    ts2_o,
    [[[1, 3, 6, 10], 9], [[-4, 0, 2], -2], [[5, 5], 10], ts2_case(20), ts2_case(200), [list(range(1, 30001)), 59999]],
    hints=['Поставь указатели на начало и конец. Сумма меньше нужной: какой указатель сдвинуть?',
           'Не забудь, что ответ нумеруется с 1.'])

# =====================================================================
topic('sliding-window', 'Скользящее окно', ['m05', 'm08'], '''
Окно это отрезок массива или строки, который сдвигается вправо. Вместо того чтобы считать каждый
отрезок заново, мы обновляем ответ: добавляем элемент, вошедший в окно, и убираем вышедший.
''')

def mp_o(p):
    best, lo = 0, 10**9
    for x in p:
        lo = min(lo, x); best = max(best, x - lo)
    return best
task('best-time-stock', 'Купить дешевле, продать дороже', 1, 'sliding-window', (121, 'Best Time to Buy and Sell Stock', 'best-time-to-buy-and-sell-stock'),
    'MaxProfit', [('prices', 'int[]')], 'int',
    '`prices[i]` это цена акции в день `i`. Можно купить один раз и позже продать один раз. Какую наибольшую прибыль можно получить? Если заработать нельзя, верни 0.',
    '* 1 ≤ prices.Length ≤ 10⁵\n* 0 ≤ prices[i] ≤ 10⁴',
    '''public class Solution {
    public int MaxProfit(int[] prices) {
        int minPrice = int.MaxValue, best = 0;
        foreach (int p in prices) {
            minPrice = Math.Min(minPrice, p);          // самый дешевый день до сегодня
            best = Math.Max(best, p - minPrice);       // если продать сегодня
        }
        return best;
    }
}''',
    mp_o,
    [[[8, 2, 6, 1, 4]], [[9, 7, 4, 1]], [[5]], [[1, 2]], [rl(100, 0, 100)], [rl(10**5, 0, 10**4)]],
    hints=['Перебор всех пар "купить-продать" это O(n²).',
           'Иди по дням и помни минимальную цену до текущего дня. Прибыль сегодня: цена минус этот минимум.'])

def avg_o(nums, k):
    s = sum(nums[:k]); b = s
    for i in range(k, len(nums)):
        s += nums[i] - nums[i - k]; b = max(b, s)
    return b / k
task('max-average', 'Отрезок с наибольшим средним', 1, 'sliding-window', (643, 'Maximum Average Subarray I', 'maximum-average-subarray-i'),
    'FindMaxAverage', [('nums', 'int[]'), ('k', 'int')], 'double',
    'Найди среди всех отрезков массива длины ровно `k` отрезок с наибольшим средним арифметическим и верни это среднее. Ответ проверяется с точностью 10⁻⁵.',
    '* 1 ≤ k ≤ nums.Length ≤ 10⁵\n* −10⁴ ≤ nums[i] ≤ 10⁴',
    '''public class Solution {
    public double FindMaxAverage(int[] nums, int k) {
        long sum = 0;
        for (int i = 0; i < k; i++) sum += nums[i];
        long best = sum;
        for (int i = k; i < nums.Length; i++) {
            sum += nums[i] - nums[i - k];     // окно сдвинулось на 1 вправо
            best = Math.Max(best, sum);
        }
        return (double)best / k;
    }
}''',
    avg_o,
    [[[1, 12, -5, -6, 50, 3], 4], [[5], 1], [[-1, -2, -3], 2], [[4, 0, 4, 3, 3], 5], [rl(100, -100, 100), 7], [rl(10**5, -10**4, 10**4), 1000]],
    compare='float',
    hints=['Сумма каждого окна заново: O(n·k), долго при больших k.',
           'При сдвиге окна вправо прибавь новый элемент и вычти ушедший.', 'Дели в конце: `(double)sum / k`.'])

def lsub_o(s):
    last, start, best = {}, 0, 0
    for i, c in enumerate(s):
        if c in last and last[c] >= start: start = last[c] + 1
        last[c] = i; best = max(best, i - start + 1)
    return best
task('longest-unique-substring', 'Самая длинная подстрока без повторов', 2, 'sliding-window', (3, 'Longest Substring Without Repeating Characters', 'longest-substring-without-repeating-characters'),
    'LengthOfLongestSubstring', [('s', 'string')], 'int',
    'Найди длину самой длинной подстроки (подряд идущие символы), в которой все символы различны.',
    '* 0 ≤ s.Length ≤ 5·10⁴\n* латинские буквы, цифры, пробелы и знаки',
    '''public class Solution {
    public int LengthOfLongestSubstring(string s) {
        var last = new Dictionary<char, int>();   // где символ встречался последний раз
        int start = 0, best = 0;
        for (int i = 0; i < s.Length; i++) {
            if (last.TryGetValue(s[i], out int j) && j >= start)
                start = j + 1;                    // сужаем окно за повтор
            last[s[i]] = i;
            best = Math.Max(best, i - start + 1);
        }
        return best;
    }
}''',
    lsub_o,
    [['abcabcd'], ['zzzz'], [''], ['dvdf'], [' '], ['abba'], [rs(200, 'abcdef')], [rs(50000, 'abcdefghijklmnopqrstuvwxyz0123456789 ')]],
    hints=['Окно `[start, i]` без повторов. Когда встречаешь повтор, сдвигай `start`.',
           'Чтобы знать, куда сдвигать, храни в `Dictionary<char, int>` последнюю позицию каждого символа.'])

# =====================================================================
topic('stack', 'Стек и очередь', ['m08', 'm09'], '''
Стек (`Stack<T>`) нужен, когда важен **последний** добавленный элемент: скобки, отмена действий, "схлопывание" соседей.
Очередь (`Queue<T>`) обрабатывает элементы в порядке поступления.
''')

def par_o(s):
    st = []; m = {')': '(', ']': '[', '}': '{'}
    for c in s:
        if c in '([{': st.append(c)
        elif not st or st.pop() != m[c]: return False
    return not st
def gen_par(n, ok=True):
    s = []; st = []
    for _ in range(n):
        if st and R.random() < .5: s.append({'(': ')', '[': ']', '{': '}'}[st.pop()])
        else:
            c = R.choice('([{'); st.append(c); s.append(c)
    while st: s.append({'(': ')', '[': ']', '{': '}'}[st.pop()])
    s = ''.join(s)
    if not ok:
        i = ri(0, len(s) - 1); s = s[:i] + R.choice('()[]{}') + s[i + 1:]
    return s
task('valid-parentheses', 'Правильные скобки', 1, 'stack', (20, 'Valid Parentheses', 'valid-parentheses'),
    'IsValid', [('s', 'string')], 'bool',
    'Строка состоит из скобок `()[]{}`. Верни `true`, если каждая открывающая скобка закрыта скобкой того же типа и в правильном порядке.',
    '* 1 ≤ s.Length ≤ 10⁴',
    '''public class Solution {
    public bool IsValid(string s) {
        var stack = new Stack<char>();
        foreach (char c in s) {
            if (c == '(' || c == '[' || c == '{') {
                stack.Push(c);
                continue;
            }
            char need = c == ')' ? '(' : c == ']' ? '[' : '{';
            if (stack.Count == 0 || stack.Pop() != need) return false;
        }
        return stack.Count == 0;
    }
}''',
    par_o,
    [['{[()]}'], ['(]'], ['(('], [')'], ['()[]{}'], ['([)]'], [gen_par(500)], [gen_par(500, False)], [gen_par(5000)]],
    hints=['Открывающую скобку клади в стек. Закрывающая должна совпасть с верхушкой.',
           'В конце стек обязан быть пустым: `"(("` неправильная.'])

def queue_o(ops, args):
    q = []; out = []
    for op, a in zip(ops, args):
        if op == 'MyQueue': out.append(None)
        elif op == 'push': q.append(a[0]); out.append(None)
        elif op == 'pop': out.append(q.pop(0))
        elif op == 'peek': out.append(q[0])
        else: out.append(len(q) == 0)
    return out
def queue_case(n):
    ops, args, size = ['MyQueue'], [[]], 0
    for _ in range(n):
        r = R.random()
        if size == 0 or r < .45: ops.append('push'); args.append([ri(1, 9)]); size += 1
        elif r < .7: ops.append('pop'); args.append([]); size -= 1
        elif r < .9: ops.append('peek'); args.append([])
        else: ops.append('empty'); args.append([])
    return [ops, args]
task('queue-via-stacks', 'Очередь на двух стеках', 1, 'stack', (232, 'Implement Queue using Stacks', 'implement-queue-using-stacks'),
    None, [], None,
    '''Реализуй очередь (первым пришел, первым ушел), используя внутри только два `Stack<int>`. Класс `MyQueue`:

* `Push(int x)` добавляет в конец;
* `Pop()` удаляет первый элемент и возвращает его;
* `Peek()` возвращает первый элемент без удаления;
* `Empty()` возвращает `true`, если очередь пуста.

Тест задается как на LeetCode: список операций и список аргументов к ним. Ответ: результаты операций
(`null` для конструктора и `void`-методов).''',
    '* не больше 100 операций\n* `Pop` и `Peek` вызываются только у непустой очереди',
    '''public class MyQueue {
    private readonly Stack<int> _in = new();
    private readonly Stack<int> _out = new();

    public MyQueue() { }

    public void Push(int x) => _in.Push(x);

    public int Pop() {
        Move();
        return _out.Pop();
    }

    public int Peek() {
        Move();
        return _out.Peek();
    }

    public bool Empty() => _in.Count == 0 && _out.Count == 0;

    // Перекладываем, только когда выходной стек пуст: порядок разворачивается как раз в очередь
    private void Move() {
        if (_out.Count == 0)
            while (_in.Count > 0) _out.Push(_in.Pop());
    }
}''',
    queue_o,
    [[['MyQueue', 'push', 'push', 'peek', 'pop', 'empty'], [[], [3], [8], [], [], []]],
     [['MyQueue', 'push', 'pop', 'empty'], [[], [1], [], []]], queue_case(20), queue_case(100), queue_case(100)],
    kind='design', class_name='MyQueue',
    starter='''public class MyQueue {

    public MyQueue() {

    }

    public void Push(int x) {

    }

    public int Pop() {

    }

    public int Peek() {

    }

    public bool Empty() {

    }
}
''',
    hints=['Один стек для добавления (`_in`), второй для извлечения (`_out`).',
           'Если `_out` пуст, переложи в него все из `_in`: порядок развернется, и сверху окажется самый старый элемент.'])

def bb_o(ops):
    st = []
    for o in ops:
        if o == '+': st.append(st[-1] + st[-2])
        elif o == 'D': st.append(2 * st[-1])
        elif o == 'C': st.pop()
        else: st.append(int(o))
    return sum(st)
def bb_case(n):
    ops, size = [], 0
    for _ in range(n):
        choices = ['num'] + (['C', 'D'] if size >= 1 else []) + (['+'] if size >= 2 else [])
        c = R.choice(choices)
        if c == 'num': ops.append(str(ri(-100, 100))); size += 1
        elif c == 'C': ops.append('C'); size -= 1
        else: ops.append(c); size += 1
    return [ops]
task('baseball-game', 'Подсчет очков', 1, 'stack', (682, 'Baseball Game', 'baseball-game'),
    'CalPoints', [('operations', 'string[]')], 'int',
    '''Ведется список очков. Операции по порядку:

* целое число `x`: добавить `x`;
* `"+"`: добавить сумму двух последних очков;
* `"D"`: добавить удвоенное последнее очко;
* `"C"`: удалить последнее очко.

Верни сумму очков после всех операций.''',
    '* 1 ≤ operations.Length ≤ 1000\n* операции всегда корректны',
    '''public class Solution {
    public int CalPoints(string[] operations) {
        var stack = new Stack<int>();
        foreach (var op in operations) {
            switch (op) {
                case "+":
                    int last = stack.Pop();
                    int sum = last + stack.Peek();
                    stack.Push(last);
                    stack.Push(sum);
                    break;
                case "D":
                    stack.Push(2 * stack.Peek());
                    break;
                case "C":
                    stack.Pop();
                    break;
                default:
                    stack.Push(int.Parse(op));
                    break;
            }
        }
        return stack.Sum();
    }
}''',
    bb_o,
    [[['4', '1', 'C', 'D', '+']], [['-3', 'D', '7', '+']], [['1', 'C']], bb_case(20), bb_case(200), bb_case(1000)],
    hints=['Храни очки в `Stack<int>`.', 'Для `"+"` нужны два верхних: достань верхний, посмотри следующий через `Peek`, верни верхний обратно.'])

def rad_o(s):
    st = []
    for c in s:
        if st and st[-1] == c: st.pop()
        else: st.append(c)
    return ''.join(st)
task('remove-adjacent-duplicates', 'Схлопнуть соседние пары', 1, 'stack', (1047, 'Remove All Adjacent Duplicates In String', 'remove-all-adjacent-duplicates-in-string'),
    'RemoveDuplicates', [('s', 'string')], 'string',
    'Пока в строке есть две одинаковые соседние буквы, удаляй их обе. Верни итоговую строку. Например, `"abbacd"` → `"aacd"` → `"cd"`.',
    '* 1 ≤ s.Length ≤ 10⁵\n* строчные латинские буквы',
    '''public class Solution {
    public string RemoveDuplicates(string s) {
        var sb = new StringBuilder();     // работает как стек символов
        foreach (char c in s) {
            if (sb.Length > 0 && sb[sb.Length - 1] == c)
                sb.Length--;              // схлопнули пару
            else
                sb.Append(c);
        }
        return sb.ToString();
    }
}''',
    rad_o,
    [['abbacd'], ['aa'], ['xyz'], ['aabbcc'], ['abccba'], [rs(500, 'ab')], [rs(100000, 'abc')]],
    hints=['Подойдет стек: если новая буква совпадает с верхушкой, убери верхушку.',
           'Вместо `Stack<char>` удобно взять `StringBuilder`: он сразу дает строку-ответ.'])

# =====================================================================
topic('binary-search', 'Бинарный поиск', ['m05', 'm07'], '''
Если данные отсортированы, искомое можно найти, каждый раз отбрасывая половину: 10⁹ элементов за 30 шагов.
Главная сложность в деталях: границы `lo` и `hi`, `<` или `<=`, `mid + 1` или `mid`. Проверяй цикл на массиве из 1-2 элементов.
''')

def bs_case(n):
    a = sorted(R.sample(range(-10**4, 10**4), n))
    t = R.choice(a) if R.random() < .6 else ri(-10**4, 10**4)
    return [a, t]
task('binary-search', 'Бинарный поиск', 1, 'binary-search', (704, 'Binary Search', 'binary-search'),
    'Search', [('nums', 'int[]'), ('target', 'int')], 'int',
    'Массив отсортирован по возрастанию, все числа различны. Верни индекс `target` или `-1`, если его нет. Нужна сложность O(log n).',
    '* 1 ≤ nums.Length ≤ 10⁴\n* все числа различны',
    '''public class Solution {
    public int Search(int[] nums, int target) {
        int lo = 0, hi = nums.Length - 1;
        while (lo <= hi) {
            int mid = lo + (hi - lo) / 2;      // без переполнения
            if (nums[mid] == target) return mid;
            if (nums[mid] < target) lo = mid + 1;
            else hi = mid - 1;
        }
        return -1;
    }
}''',
    lambda a, t: a.index(t) if t in a else -1,
    [[[-3, 0, 4, 8, 15], 8], [[-3, 0, 4, 8, 15], 5], [[7], 7], [[7], 2], [[1, 3], 3], bs_case(100), bs_case(10000), bs_case(10000)],
    hints=['Держи границы `lo` и `hi`. Посмотри на середину и отбрось половину, где ответа быть не может.',
           'Цикл `while (lo <= hi)`, сдвиги `lo = mid + 1` и `hi = mid - 1`.'])

import bisect
task('search-insert', 'Куда вставить', 1, 'binary-search', (35, 'Search Insert Position', 'search-insert-position'),
    'SearchInsert', [('nums', 'int[]'), ('target', 'int')], 'int',
    'Массив отсортирован, числа различны. Если `target` есть в массиве, верни его индекс, иначе индекс, куда его надо вставить, чтобы массив остался отсортированным. O(log n).',
    '* 1 ≤ nums.Length ≤ 10⁴',
    '''public class Solution {
    public int SearchInsert(int[] nums, int target) {
        // Ищем первую позицию, где nums[i] >= target
        int lo = 0, hi = nums.Length;
        while (lo < hi) {
            int mid = lo + (hi - lo) / 2;
            if (nums[mid] < target) lo = mid + 1;
            else hi = mid;
        }
        return lo;
    }
}''',
    lambda a, t: bisect.bisect_left(a, t),
    [[[2, 4, 7, 9], 7], [[2, 4, 7, 9], 5], [[2, 4, 7, 9], 10], [[2, 4, 7, 9], 1], [[5], 5], bs_case(100), bs_case(10000)],
    hints=['Это поиск первой позиции, где элемент `>= target`.',
           'Удобно искать на полуинтервале: `hi = nums.Length`, цикл `while (lo < hi)`, сдвиг `hi = mid`.'])

import math
task('sqrt', 'Целая часть корня', 1, 'binary-search', (69, 'Sqrt(x)', 'sqrtx'),
    'MySqrt', [('x', 'int')], 'int',
    'Верни целую часть квадратного корня из `x` (округление вниз). **Не используй** `Math.Sqrt` и `Math.Pow`.',
    '* 0 ≤ x ≤ 2³¹ − 1',
    '''public class Solution {
    public int MySqrt(int x) {
        long lo = 0, hi = x;
        while (lo < hi) {
            long mid = (lo + hi + 1) / 2;   // округляем вверх, иначе зациклимся
            if (mid * mid <= x) lo = mid;
            else hi = mid - 1;
        }
        return (int)lo;
    }
}''',
    lambda x: math.isqrt(x),
    [[17], [0], [1], [4], [8], [2147483647], [2147395599], [ri(0, 2**31 - 1)], [ri(0, 10**6)]],
    hints=['Ответ это самое большое `m`, такое что `m * m <= x`. Ищи его бинарным поиском от 0 до x.',
           'Квадрат `m` для больших чисел не влезет в `int`: считай в `long`.'])

task('perfect-square', 'Точный квадрат', 1, 'binary-search', (367, 'Valid Perfect Square', 'valid-perfect-square'),
    'IsPerfectSquare', [('num', 'int')], 'bool',
    'Верни `true`, если `num` является квадратом целого числа. Без `Math.Sqrt`.',
    '* 1 ≤ num ≤ 2³¹ − 1',
    '''public class Solution {
    public bool IsPerfectSquare(int num) {
        long lo = 1, hi = num;
        while (lo <= hi) {
            long mid = lo + (hi - lo) / 2;
            long sq = mid * mid;
            if (sq == num) return true;
            if (sq < num) lo = mid + 1;
            else hi = mid - 1;
        }
        return false;
    }
}''',
    lambda n: math.isqrt(n) ** 2 == n,
    [[49], [50], [1], [2], [2147395600], [2147483647], [46340 * 46340 - 1], [ri(1, 2**31 - 1)]],
    hints=['Бинарный поиск `m` на отрезке от 1 до num: сравнивай `m * m` с num.', 'Не забудь `long` для `m * m`.'])

# =====================================================================
LIST_INTRO = '''
На LeetCode связный список передается первым узлом `head`. Каждый узел знает только свое значение
и ссылку на следующий:

```csharp
public class ListNode {
    public int val;
    public ListNode next;
    public ListNode(int val = 0, ListNode next = null) { this.val = val; this.next = next; }
}
```

Класс уже объявлен, писать его не нужно. В тестах список записывается массивом: `[1,2,3]` значит
`1 → 2 → 3 → null`, а `[]` это пустой список (`head == null`).

Обход списка:

```csharp
for (var node = head; node != null; node = node.next)
    Console.WriteLine(node.val);
```

Частая ошибка: обратиться к `node.next.val`, не проверив, что `node.next != null` (будет `NullReferenceException`).
'''
topic('linked-list', 'Связные списки', ['m09'], LIST_INTRO)

def rev_list(a): return a[::-1]
task('reverse-list', 'Развернуть список', 1, 'linked-list', (206, 'Reverse Linked List', 'reverse-linked-list'),
    'ReverseList', [('head', 'ListNode')], 'ListNode',
    'Разверни односвязный список и верни новую голову.',
    '* 0 ≤ число узлов ≤ 5000\n* −5000 ≤ val ≤ 5000',
    '''public class Solution {
    public ListNode ReverseList(ListNode head) {
        ListNode prev = null;
        while (head != null) {
            var next = head.next;   // запомнили, куда идти дальше
            head.next = prev;       // развернули стрелку
            prev = head;
            head = next;
        }
        return prev;
    }
}''',
    rev_list,
    [[[4, 8, 15]], [[1, 2]], [[]], [[7]], [rl(100, -5000, 5000)], [rl(5000, -5000, 5000)]],
    hints=['Нужно развернуть каждую стрелку `next`. Держи три ссылки: предыдущий, текущий, следующий.',
           'Сначала запомни `next`, потом `head.next = prev`, потом сдвинь `prev` и `head`.'])

def merge_lists_case(n, m):
    return [sorted(rl(n, -100, 100)), sorted(rl(m, -100, 100))]
task('merge-two-lists', 'Слить два списка', 1, 'linked-list', (21, 'Merge Two Sorted Lists', 'merge-two-sorted-lists'),
    'MergeTwoLists', [('list1', 'ListNode'), ('list2', 'ListNode')], 'ListNode',
    'Даны два отсортированных по неубыванию списка. Слей их в один отсортированный список из тех же узлов и верни его голову.',
    '* 0 ≤ длина каждого ≤ 50\n* −100 ≤ val ≤ 100',
    '''public class Solution {
    public ListNode MergeTwoLists(ListNode list1, ListNode list2) {
        var dummy = new ListNode();     // фиктивная голова упрощает код
        var tail = dummy;
        while (list1 != null && list2 != null) {
            if (list1.val <= list2.val) {
                tail.next = list1;
                list1 = list1.next;
            } else {
                tail.next = list2;
                list2 = list2.next;
            }
            tail = tail.next;
        }
        tail.next = list1 ?? list2;     // хвост одного из списков
        return dummy.next;
    }
}''',
    lambda a, b: sorted(a + b),
    [[[1, 3, 8], [2, 3, 9]], [[], []], [[], [0]], [[5], [1, 2, 3]], merge_lists_case(10, 7), merge_lists_case(50, 50), merge_lists_case(0, 50)],
    hints=['Создай фиктивный узел `dummy` и хвост `tail`, к которому цепляешь меньший из двух текущих узлов.',
           'Когда один список кончился, прицепи остаток другого целиком.'])

def cycle_case(n, has):
    return [rl(n, -10**5, 10**5), ri(0, n - 1) if has else -1]
task('linked-list-cycle', 'Есть ли цикл', 1, 'linked-list', (141, 'Linked List Cycle', 'linked-list-cycle'),
    'HasCycle', [('head', 'ListNode')], 'bool',
    '''Определи, есть ли в списке цикл: можно ли, идя по `next`, вернуться в уже пройденный узел.

В тестах цикл задается вторым числом `pos`: хвост списка указывает на узел с индексом `pos`
(`-1` значит "цикла нет"). В метод `pos` не передается, только `head`.''',
    '* 0 ≤ число узлов ≤ 10⁴\n* попробуй решить с O(1) памяти',
    '''public class Solution {
    public bool HasCycle(ListNode head) {
        // Черепаха и заяц: если есть цикл, быстрый догонит медленного
        var slow = head;
        var fast = head;
        while (fast != null && fast.next != null) {
            slow = slow.next;
            fast = fast.next.next;
            if (slow == fast) return true;
        }
        return false;
    }
}''',
    lambda a, pos: pos >= 0 and len(a) > 0,
    [[[3, 2, 0, -4], 1], [[1, 2], 0], [[1], -1], [[], -1], [[5], 0], cycle_case(100, True), cycle_case(100, False), cycle_case(10000, True), cycle_case(10000, False)],
    transform='listCycle',
    hints=['Можно запоминать пройденные узлы в `HashSet<ListNode>`.',
           'Без памяти: два указателя, один ходит на 1 шаг, другой на 2. Если они встретились, цикл есть.'])

task('middle-of-list', 'Середина списка', 1, 'linked-list', (876, 'Middle of the Linked List', 'middle-of-the-linked-list'),
    'MiddleNode', [('head', 'ListNode')], 'ListNode',
    'Верни средний узел списка. Если узлов четное число, середины две: верни **вторую**. Ответ проверяется как список, начиная с возвращенного узла.',
    '* 1 ≤ число узлов ≤ 100',
    '''public class Solution {
    public ListNode MiddleNode(ListNode head) {
        var slow = head;
        var fast = head;
        while (fast != null && fast.next != null) {
            slow = slow.next;          // 1 шаг
            fast = fast.next.next;     // 2 шага
        }
        return slow;
    }
}''',
    lambda a: a[len(a) // 2:],
    [[[1, 2, 3, 4, 5]], [[1, 2, 3, 4]], [[9]], [[1, 2]], [rl(37, 1, 100)], [rl(100, 1, 100)]],
    hints=['Можно посчитать длину, а потом пройти половину.',
           'В один проход: медленный указатель на 1 шаг, быстрый на 2. Когда быстрый дошел до конца, медленный в середине.'])

# =====================================================================
TREE_INTRO = '''
Двоичное дерево задается корнем `root`. У каждого узла значение и до двух детей:

```csharp
public class TreeNode {
    public int val;
    public TreeNode left;
    public TreeNode right;
    public TreeNode(int val = 0, TreeNode left = null, TreeNode right = null) { ... }
}
```

Класс уже объявлен. В тестах дерево записано **по уровням** слева направо, `null` значит "здесь узла нет":
`[3,9,20,null,null,15,7]` это корень 3, его дети 9 и 20, у 9 детей нет, у 20 дети 15 и 7.

Почти все задачи на деревья решаются **рекурсией**: ответ для дерева собирается из ответов для левого и правого поддеревьев.

```csharp
int CountNodes(TreeNode root) {
    if (root == null) return 0;                         // базовый случай: пустое дерево
    return 1 + CountNodes(root.left) + CountNodes(root.right);
}
```
'''
topic('trees', 'Деревья', ['m07', 'm09'], TREE_INTRO)

def depth(n): return 0 if n is None else 1 + max(depth(n.left), depth(n.right))
task('max-depth', 'Глубина дерева', 1, 'trees', (104, 'Maximum Depth of Binary Tree', 'maximum-depth-of-binary-tree'),
    'MaxDepth', [('root', 'TreeNode')], 'int',
    'Верни глубину дерева: число узлов на самом длинном пути от корня до листа. У пустого дерева глубина 0.',
    '* 0 ≤ число узлов ≤ 10⁴',
    '''public class Solution {
    public int MaxDepth(TreeNode root) {
        if (root == null) return 0;
        return 1 + Math.Max(MaxDepth(root.left), MaxDepth(root.right));
    }
}''',
    lambda t: depth(tree_from(t)),
    [[[3, 9, 20, None, None, 15, 7]], [[1, None, 2]], [[]], [[0]], [rand_tree(30)], [rand_tree(1000)]],
    hints=['Глубина дерева = 1 + большая из глубин левого и правого поддеревьев.', 'Базовый случай: `root == null`, глубина 0.'])

task('invert-tree', 'Зеркальное отражение', 1, 'trees', (226, 'Invert Binary Tree', 'invert-binary-tree'),
    'InvertTree', [('root', 'TreeNode')], 'TreeNode',
    'Отрази дерево зеркально: у каждого узла поменяй местами левого и правого ребенка. Верни корень.',
    '* 0 ≤ число узлов ≤ 100',
    '''public class Solution {
    public TreeNode InvertTree(TreeNode root) {
        if (root == null) return null;
        (root.left, root.right) = (InvertTree(root.right), InvertTree(root.left));
        return root;
    }
}''',
    lambda t: tree_to(mirror(tree_from(t))),
    [[[4, 2, 7, 1, 3, 6, 9]], [[2, 1, 3]], [[]], [[1, 2]], [rand_tree(20)], [rand_tree(100)]],
    hints=['Отрази левое и правое поддеревья рекурсивно, а потом поменяй их местами.'])

def same(a, b):
    if a is None or b is None: return a is b
    return a.val == b.val and same(a.left, b.left) and same(a.right, b.right)
def same_case(n, eq):
    t = rand_tree(n, 0, 3)
    if eq: return [t, t]
    u = list(t)
    if u:
        idxs = [i for i, v in enumerate(u) if v is not None]
        u[R.choice(idxs)] += 1
    return [t, u]
task('same-tree', 'Одинаковые деревья', 1, 'trees', (100, 'Same Tree', 'same-tree'),
    'IsSameTree', [('p', 'TreeNode'), ('q', 'TreeNode')], 'bool',
    'Верни `true`, если деревья `p` и `q` совпадают: одинаковая форма и одинаковые значения в соответствующих узлах.',
    '* 0 ≤ число узлов ≤ 100',
    '''public class Solution {
    public bool IsSameTree(TreeNode p, TreeNode q) {
        if (p == null || q == null) return p == q;   // оба пустые, или только одно пустое
        return p.val == q.val
            && IsSameTree(p.left, q.left)
            && IsSameTree(p.right, q.right);
    }
}''',
    lambda a, b: same(tree_from(a), tree_from(b)),
    [[[1, 2, 3], [1, 2, 3]], [[1, 2], [1, None, 2]], [[], []], [[1], []], same_case(20, True), same_case(20, False), same_case(100, True), same_case(100, False)],
    hints=['Два пустых дерева одинаковы. Пустое и непустое нет.', 'Иначе сравни значения корней и рекурсивно оба поддерева.'])

def sym_case(n, ok):
    t = tree_from(rand_tree(n, 1, 5))
    root = TN(R.randint(1, 5), t, mirror(t) if ok else copy_tree(t))
    return [tree_to(root)]
def is_sym(t):
    r = tree_from(t)
    return r is None or same(r.left, mirror(r.right))
task('symmetric-tree', 'Симметричное дерево', 1, 'trees', (101, 'Symmetric Tree', 'symmetric-tree'),
    'IsSymmetric', [('root', 'TreeNode')], 'bool',
    'Верни `true`, если дерево симметрично относительно вертикальной оси через корень (левое поддерево зеркально правому).',
    '* 1 ≤ число узлов ≤ 1000',
    '''public class Solution {
    public bool IsSymmetric(TreeNode root) {
        return Mirror(root.left, root.right);
    }

    private bool Mirror(TreeNode a, TreeNode b) {
        if (a == null || b == null) return a == b;
        return a.val == b.val
            && Mirror(a.left, b.right)     // внешние пары
            && Mirror(a.right, b.left);    // внутренние пары
    }
}''',
    is_sym,
    [[[1, 2, 2, 3, 4, 4, 3]], [[1, 2, 2, None, 3, None, 3]], [[1]], [[1, 2, 3]], sym_case(10, True), sym_case(10, False), sym_case(300, True), sym_case(300, False)],
    hints=['Нужна вспомогательная функция, сравнивающая два поддерева как зеркальные.',
           'Зеркальность: значения равны, левый ребенок первого зеркален правому второго, и наоборот.'])

def path_sum(n, t):
    if n is None: return False
    if n.left is None and n.right is None: return n.val == t
    return path_sum(n.left, t - n.val) or path_sum(n.right, t - n.val)
def leaf_sums(n, acc=0):
    if n is None: return []
    acc += n.val
    if n.left is None and n.right is None: return [acc]
    return leaf_sums(n.left, acc) + leaf_sums(n.right, acc)
def ps_case(n, hit):
    t = rand_tree(n, -10, 10); sums = leaf_sums(tree_from(t))
    return [t, R.choice(sums) if hit else max(sums) + ri(1, 5)]
task('path-sum', 'Путь с суммой', 1, 'trees', (112, 'Path Sum', 'path-sum'),
    'HasPathSum', [('root', 'TreeNode'), ('targetSum', 'int')], 'bool',
    'Есть ли путь **от корня до листа** (узла без детей), сумма значений на котором равна `targetSum`?',
    '* 0 ≤ число узлов ≤ 5000\n* −1000 ≤ val ≤ 1000',
    '''public class Solution {
    public bool HasPathSum(TreeNode root, int targetSum) {
        if (root == null) return false;
        if (root.left == null && root.right == null)
            return root.val == targetSum;              // дошли до листа
        int rest = targetSum - root.val;
        return HasPathSum(root.left, rest) || HasPathSum(root.right, rest);
    }
}''',
    lambda t, s: path_sum(tree_from(t), s),
    [[[5, 4, 8, 11, None, 13, 4, 7, 2, None, None, None, 1], 22], [[1, 2, 3], 5], [[], 0], [[1, 2], 1], [[-2, None, -3], -5],
     ps_case(30, True), ps_case(30, False), ps_case(2000, True), ps_case(2000, False)],
    hints=['Спускаясь в ребенка, уменьшай нужную сумму на значение текущего узла.',
           'Проверять сумму можно только в листе. Пустое дерево: `false` даже при `targetSum == 0`.'])

# =====================================================================
topic('dp', 'Динамическое программирование', ['m05', 'm07'], '''
Динамическое программирование: ответ для большой задачи собирается из ответов для меньших,
и каждый такой ответ считается **один раз** (в массив или в переменные). Начинай с вопроса:
"если я знаю ответ для шагов до i, как получить ответ для шага i?"
''')

def climb(n):
    a, b = 1, 1
    for _ in range(n): a, b = b, a + b
    return a
task('climbing-stairs', 'Лестница', 1, 'dp', (70, 'Climbing Stairs', 'climbing-stairs'),
    'ClimbStairs', [('n', 'int')], 'int',
    'До вершины лестницы `n` ступенек. За один шаг можно подняться на 1 или 2 ступеньки. Сколькими способами можно добраться до вершины?',
    '* 1 ≤ n ≤ 45',
    '''public class Solution {
    public int ClimbStairs(int n) {
        // ways(i) = ways(i - 1) + ways(i - 2): последний шаг был на 1 или на 2
        int a = 1, b = 1;   // ways(0), ways(1)
        for (int i = 2; i <= n; i++)
            (a, b) = (b, a + b);
        return b;
    }
}''',
    climb,
    [[4], [1], [2], [3], [10], [45], [30]],
    hints=['На ступеньку i можно прийти с i−1 или с i−2. Значит, способов: ways(i−1) + ways(i−2).',
           'Это числа Фибоначчи. Рекурсия без запоминания будет очень медленной при n = 45.'])

def mcc(c):
    a, b = 0, 0
    for i in range(2, len(c) + 1):
        a, b = b, min(b + c[i - 1], a + c[i - 2])
    return b
task('min-cost-stairs', 'Самый дешевый подъем', 1, 'dp', (746, 'Min Cost Climbing Stairs', 'min-cost-climbing-stairs'),
    'MinCostClimbingStairs', [('cost', 'int[]')], 'int',
    '''`cost[i]` это плата за ступеньку `i`: заплатив, с нее можно подняться на 1 или 2 ступеньки.
Начать можно со ступеньки 0 или 1. Вершина находится сразу за последней ступенькой. Найди минимальную плату.''',
    '* 2 ≤ cost.Length ≤ 1000\n* 0 ≤ cost[i] ≤ 999',
    '''public class Solution {
    public int MinCostClimbingStairs(int[] cost) {
        // a, b = минимальная плата, чтобы оказаться на ступеньке i-2 и i-1
        int a = 0, b = 0;
        for (int i = 2; i <= cost.Length; i++)
            (a, b) = (b, Math.Min(b + cost[i - 1], a + cost[i - 2]));
        return b;
    }
}''',
    mcc,
    [[[5, 20, 10]], [[1, 50, 1, 1, 50, 1, 50, 1]], [[0, 0]], [[7, 3]], [rl(20, 0, 999)], [rl(1000, 0, 999)]],
    hints=['Пусть dp[i] = минимальная плата, чтобы встать на ступеньку i. Тогда dp[i] = min(dp[i−1] + cost[i−1], dp[i−2] + cost[i−2]).',
           'dp[0] = dp[1] = 0, ответ dp[n], где n = cost.Length.'])

def rob(a):
    x, y = 0, 0
    for v in a: x, y = y, max(y, x + v)
    return y
task('house-robber', 'Грабитель', 2, 'dp', (198, 'House Robber', 'house-robber'),
    'Rob', [('nums', 'int[]')], 'int',
    'Вдоль улицы стоят дома, в доме `i` лежит `nums[i]` денег. Нельзя грабить два **соседних** дома. Какую наибольшую сумму можно унести?',
    '* 1 ≤ nums.Length ≤ 100\n* 0 ≤ nums[i] ≤ 400',
    '''public class Solution {
    public int Rob(int[] nums) {
        // prev2, prev1 = лучший результат для домов до i-2 и до i-1
        int prev2 = 0, prev1 = 0;
        foreach (int x in nums)
            (prev2, prev1) = (prev1, Math.Max(prev1, prev2 + x));   // пропустить дом или ограбить
        return prev1;
    }
}''',
    rob,
    [[[2, 9, 3, 1]], [[5, 1, 1, 5]], [[7]], [[1, 2]], [rl(20, 0, 400)], [rl(100, 0, 400)]],
    hints=['Для дома i два варианта: пропустить его (лучшее до i−1) или ограбить (лучшее до i−2 плюс nums[i]).',
           'Хватит двух переменных вместо массива.'])

# =====================================================================
topic('greedy', 'Жадные алгоритмы', ['m05'], '''
Жадный алгоритм на каждом шаге делает лучший сейчас выбор и не пересматривает его.
Работает не всегда, поэтому полезно понимать, **почему** в задаче жадность приводит к оптимуму. Часто первым шагом идет сортировка.
''')

def cookies(g, s):
    g, s = sorted(g), sorted(s); i = 0
    for x in s:
        if i < len(g) and x >= g[i]: i += 1
    return i
task('assign-cookies', 'Раздать печенье', 1, 'greedy', (455, 'Assign Cookies', 'assign-cookies'),
    'FindContentChildren', [('g', 'int[]'), ('s', 'int[]')], 'int',
    '''`g[i]` это насколько голоден ребенок `i`: его устроит печенье размера не меньше `g[i]`. `s[j]` это размеры печенья.
Каждому ребенку можно дать не больше одного печенья. Сколько детей максимум можно накормить?''',
    '* 1 ≤ g.Length ≤ 3·10⁴, 0 ≤ s.Length ≤ 3·10⁴',
    '''public class Solution {
    public int FindContentChildren(int[] g, int[] s) {
        Array.Sort(g);
        Array.Sort(s);
        int child = 0;
        foreach (int cookie in s) {
            // самое маленькое печенье отдаем самому неголодному, кому оно подходит
            if (child < g.Length && cookie >= g[child])
                child++;
        }
        return child;
    }
}''',
    cookies,
    [[[1, 2, 3], [1, 1]], [[1, 2], [1, 2, 3]], [[5], []], [[2, 2], [1, 3]], [rl(50, 1, 20), rl(40, 1, 20)], [rl(30000, 1, 10**4), rl(30000, 1, 10**4)]],
    hints=['Отсортируй оба массива.', 'Иди по печенью от маленького к большому и корми самого неголодного из оставшихся, если хватает.'])

def lem(b):
    f = t = 0
    for x in b:
        if x == 5: f += 1
        elif x == 10:
            if f == 0: return False
            f -= 1; t += 1
        else:
            if t and f: t -= 1; f -= 1
            elif f >= 3: f -= 3
            else: return False
    return True
task('lemonade-change', 'Сдача в лимонадной', 1, 'greedy', (860, 'Lemonade Change', 'lemonade-change'),
    'LemonadeChange', [('bills', 'int[]')], 'bool',
    '''Лимонад стоит 5. Покупатели по очереди платят купюрами 5, 10 или 20 (массив `bills`). Сначала в кассе пусто.
Сможешь ли ты дать сдачу каждому покупателю?''',
    '* 1 ≤ bills.Length ≤ 10⁵\n* bills[i] это 5, 10 или 20',
    '''public class Solution {
    public bool LemonadeChange(int[] bills) {
        int fives = 0, tens = 0;
        foreach (int b in bills) {
            if (b == 5) {
                fives++;
            } else if (b == 10) {
                if (fives == 0) return false;
                fives--;
                tens++;
            } else {
                // сдача 15: выгоднее отдать десятку, пятерки нужнее
                if (tens > 0 && fives > 0) { tens--; fives--; }
                else if (fives >= 3) fives -= 3;
                else return false;
            }
        }
        return true;
    }
}''',
    lem,
    [[[5, 5, 10, 20]], [[5, 10, 10]], [[10]], [[5, 5, 5, 20]], [[5, 5, 10, 10, 20]], [[R.choice([5, 5, 10, 20]) for _ in range(30)]], [[5] * 10 + [R.choice([5, 10, 20]) for _ in range(10**5 - 10)]]],
    hints=['Храни, сколько у тебя пятерок и десяток.', 'Для 20 сначала пробуй сдачу 10 + 5, и только потом 5 + 5 + 5. Почему так выгоднее?'])

# =====================================================================
topic('bits', 'Битовые операции', ['m04'], '''
Число в компьютере хранится как набор битов. Операции `&` (и), `|` (или), `^` (исключающее или),
`>>` и `<<` (сдвиги) работают с битами напрямую. `n & 1` дает последний бит числа, `n >> 1` отбрасывает его.
''')

task('hamming-weight', 'Количество единичных битов', 1, 'bits', (191, 'Number of 1 Bits', 'number-of-1-bits'),
    'HammingWeight', [('n', 'int')], 'int',
    'Верни количество единиц в двоичной записи положительного числа `n`. Например, 11 = 1011₂, ответ 3.',
    '* 1 ≤ n ≤ 2³¹ − 1',
    '''public class Solution {
    public int HammingWeight(int n) {
        int count = 0;
        while (n != 0) {
            count += n & 1;   // последний бит
            n >>= 1;          // отбросили его
        }
        return count;
    }
}''',
    lambda n: bin(n).count('1'),
    [[11], [128], [2147483645], [1], [2147483647], [ri(1, 2**31 - 1)], [ri(1, 1000)]],
    hints=['`n & 1` дает последний бит, `n >> 1` убирает его.', 'Есть трюк: `n & (n - 1)` убирает самую правую единицу.'])

task('counting-bits', 'Единицы для всех чисел', 1, 'bits', (338, 'Counting Bits', 'counting-bits'),
    'CountBits', [('n', 'int')], 'int[]',
    'Верни массив `ans` длины `n + 1`, где `ans[i]` это количество единиц в двоичной записи `i`. Попробуй за O(n).',
    '* 0 ≤ n ≤ 10⁵',
    '''public class Solution {
    public int[] CountBits(int n) {
        int[] ans = new int[n + 1];
        for (int i = 1; i <= n; i++)
            ans[i] = ans[i >> 1] + (i & 1);   // i без последнего бита + сам последний бит
        return ans;
    }
}''',
    lambda n: [bin(i).count('1') for i in range(n + 1)],
    [[5], [0], [1], [16], [1000], [100000]],
    hints=['Можно для каждого числа посчитать биты отдельно: O(n log n).',
           'Быстрее: у числа i столько же единиц, сколько у i >> 1, плюс его последний бит.'])

if __name__ == '__main__':
    build()
