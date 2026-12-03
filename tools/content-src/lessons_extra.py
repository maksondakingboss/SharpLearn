"""Метки LeetCode и видео в уроках.
Каждая вставка ставится ПЕРЕД якорем (точный фрагмент текста урока), чтобы
метка стояла сразу после раздела, которого достаточно для задачи.
Данные о задачах (номер, название, slug, сложность) сверены с doocs/leetcode: leetcode_meta.json.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
META = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'leetcode_meta.json'), encoding='utf-8')).items()}

# lesson id -> [(номер LeetCode, якорь)]
LEETCODE = {
    'm02-l1': [(2235, '## Переполнение'), (2469, '> **Частая ошибка новичка.** `double avg')],
    'm03-l1': [(2413, '## Тернарный оператор'), (1523, '## switch')],
    'm04-l1': [(9, '## Накопление'), (326, '## Накопление'), (1281, '## break и continue'), (509, '## break и continue'),
               (412, '## Вложенные циклы')],
    'm05-l1': [(1480, '## Чтение массива из входных данных'), (1929, '## Чтение массива из входных данных'),
               (485, '## Полезные методы'), (26, '## Полезные методы'), (1672, '> **Частая ошибка новичка.** Массив это **ссылка**')],
    'm06-l1': [(344, '## StringBuilder'), (709, '## StringBuilder'), (58, '## StringBuilder'),
               (125, '> **Частая ошибка новичка.** `s[0]'), (14, '> **Частая ошибка новичка.** `s[0]')],
    'm07-l1': [(231, '## ref и out'), (70, '> **Частая ошибка новичка.** Рекурсия')],
    'm08-l1': [(1, '## HashSet'), (13, '## HashSet'), (387, '## HashSet'),
               (217, '## Stack и Queue'), (349, '## Stack и Queue'), (242, '## Stack и Queue'),
               (20, '| Нужно | Бери |')],
    'm09-l1': [(1603, '## static'), (705, '## static'), (232, '> **Частая ошибка новичка.** Объявить')],
    'm10-l1': [(1365, '## Группировка'), (1491, '## Группировка'), (1636, '## Синтаксис запросов')],
}

# lesson id -> [(якорь, id, название, автор, длительность)]
BRO = 'Bro Code (англ.)'
TRUPJA = 'Ervis Trupja, 100 C# Concepts (англ.)'
VIDEOS = {
    'm01-l1': [('## Комментарии', 'b8BUFfgyjK4', 'C# output: вывод, комментарии, escape-последовательности', BRO, '')],
    'm02-l1': [('## Основные типы', 'IxBMVztdlr4', 'C# variables: переменные', BRO, ''),
               ('## Арифметика', 'tEWx36fQuiM', 'C# Data Types Explained in 60 Seconds', TRUPJA, '~1 мин'),
               ('## Переполнение', 'k1ivOkhxxdw', 'C# arithmetic operators: арифметика и деление', BRO, '')],
    'm02-l2': [('## Несколько чисел в одной строке', '_SXJyA605bI', 'C# user input: чтение ввода', BRO, ''),
               ('## Интерполяция и формат чисел', 'dEsSoY3M1aQ', 'Type Conversion: Casting, Parse & Convert', TRUPJA, '~1 мин')],
    'm03-l1': [('## Операторы сравнения и логики', 'pSPQnXleaS8', 'C# if statements', BRO, ''),
               ('## Тернарный оператор', 'uxS_0S0dNs8', 'C# logical operators: И, ИЛИ (&&, OR)', BRO, ''),
               ('> **Частая ошибка новичка.** `if (x = 5)`', 'Qu93CRt-FGc', 'C# switches', BRO, '')],
    'm04-l1': [('## while: пока условие истинно', 'h4hY2hho73Q', 'C# for loops', BRO, ''),
               ('## Накопление', 'EyghyKO4BlA', 'C# while loops', BRO, '')],
    'm05-l1': [('## Перебор', 'IHMmPVEOT64', 'C# arrays: массивы', BRO, ''),
               ('## Чтение массива из входных данных', 'WhACXlObR8s', 'C# foreach loop', BRO, '')],
    'm06-l1': [('## Главные методы string', 'BKYBiUAWZKM', 'C# string methods: методы строк', BRO, '')],
    'm07-l1': [('## Где писать методы', 'IPpEefuFiVM', 'C# methods: методы', BRO, ''),
               ('## Несколько параметров, значения по умолчанию, перегрузка', 'FaK5Nh20gVA', 'C# return keyword', BRO, ''),
               ('## ref и out', 'geQyR7vJiCo', 'Method Overloading in C#', TRUPJA, '~1 мин')],
    'm08-l1': [('## Dictionary&lt;TKey, TValue&gt;: словарь', 'vQzREQUhGSA', 'C# Lists', BRO, '3:29'),
               ('## HashSet&lt;T&gt;: множество без повторов', 'q8QQuXK-8Xs', 'Arrays vs Lists in C#', TRUPJA, '~1 мин'),
               ('| Нужно | Бери |', 'UWjgoDYLSw8', 'Queue vs Stack in C# (FIFO vs LIFO)', TRUPJA, '~1 мин')],
    'm09-l1': [('## Из чего состоит класс', '9V5B3dNoVIA', 'C# classes: классы', BRO, ''),
               ('## Инкапсуляция', 'cAhh6pYkHPQ', 'C# constructors: конструкторы', BRO, ''),
               ('## ToString', 'lC7OEkr2U_M', 'Static vs Instance Members in C#', TRUPJA, '~1 мин')],
    'm09-l2': [('## Абстрактные классы', 'EvSyka9vJho', 'C# inheritance: наследование', BRO, ''),
               ('## Интерфейсы', 'nYCMW3kfTvs', 'C# polymorphism: полиморфизм', BRO, ''),
               ('## record: класс для данных', 'RuhGv81tpoU', 'C# interfaces: интерфейсы', BRO, '')],
    'm10-l1': [('## Основные операции LINQ', '2tygLm2OB_g', 'C# Lambda Expressions & Closures', TRUPJA, '~1 мин'),
               ('## Группировка', 'MYbqt1-Ze18', 'C# LINQ Basics: Where, Select', TRUPJA, '~1 мин'),
               ('## Проверь себя', 'l7q_SW3RuP4', 'C# LINQ Data Finding: First или FirstOrDefault', TRUPJA, '~1 мин')],
    'm11-l1': [('## Частые исключения', 'QqWfw_CFR6Q', 'C# exception handling: try, catch, finally', BRO, '')],
}


def apply(modules):
    used = set()
    for m in modules:
        for l in m.lessons:
            md = l['md']
            refs = []
            for num, anchor in LEETCODE.get(l['id'], []):
                assert anchor in md, f"{l['id']}: нет якоря {anchor!r}"
                md = md.replace(anchor, f'[[lc:{num}]]\n\n{anchor}', 1)
                meta = META[num]
                assert meta['difficulty'] == 'Easy', num
                refs.append(dict(num=num, title=meta['title'], slug=meta['slug'], difficulty=meta['difficulty']))
                used.add(num)
            for anchor, vid, title, author, dur in VIDEOS.get(l['id'], []):
                assert anchor in md, f"{l['id']}: нет якоря видео {anchor!r}"
                assert '|' not in title + author + dur
                md = md.replace(anchor, f'[[video:{vid}|{title}|{author}|{dur}]]\n\n{anchor}', 1)
            l['md'] = md
            l['leetcode'] = refs
    assert len(used) == 34, len(used)
    print('меток LeetCode:', len(used), 'видео:', sum(len(v) for v in VIDEOS.values()))
