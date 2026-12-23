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
    'm13-l1': [(225, '## Проверь себя'), (155, '## Проверь себя')],
    'm13-l2': [(706, '> **Частая ошибка новичка.** Сравнивать `T`')],
    'm15-l3': [(284, '## Своя коллекция в foreach')],
}

# lesson id -> [(якорь, id, название, автор, длительность)]
BRO = 'Bro Code (англ.)'
VIDEOS = {
    'm01-l1': [('## Комментарии', 'b8BUFfgyjK4', 'C# output: вывод, комментарии, escape-последовательности', BRO, '')],
    'm02-l1': [('## Основные типы', 'IxBMVztdlr4', 'C# variables: переменные', BRO, ''),
               ('## Переполнение', 'k1ivOkhxxdw', 'C# arithmetic operators: арифметика и деление', BRO, '')],
    'm02-l2': [('## Несколько чисел в одной строке', '_SXJyA605bI', 'C# user input: чтение ввода', BRO, ''),
               ('## Интерполяция и формат чисел', 'uajWePMMs84', 'C# type casting: приведение типов', BRO, '')],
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
               ('## ref и out', 'LjRyW-W4uDs', 'C# method overloading: перегрузка методов', BRO, '')],
    'm08-l1': [('## Dictionary&lt;TKey, TValue&gt;: словарь', 'vQzREQUhGSA', 'C# Lists', BRO, '')],
    'm09-l1': [('## Из чего состоит класс', '9V5B3dNoVIA', 'C# classes: классы', BRO, ''),
               ('## Инкапсуляция', 'cAhh6pYkHPQ', 'C# constructors: конструкторы', BRO, ''),
               ('## ToString', '8xcIy9cV-6g', 'C# static', BRO, '')],
    'm09-l2': [('## Абстрактные классы', 'EvSyka9vJho', 'C# inheritance: наследование', BRO, ''),
               ('## Интерфейсы', 'nYCMW3kfTvs', 'C# polymorphism: полиморфизм', BRO, ''),
               ('## record: класс для данных', 'RuhGv81tpoU', 'C# interfaces: интерфейсы', BRO, '')],
    'm10-l1': [('## Основные операции LINQ', 'GSr7BpoMKBg', 'Understand C# lambda expressions', 'tutorialsEU (англ.)', ''),
               ('## Группировка', 'PHogstYNnew', 'C# Tutorial: LINQ', 'Ian Schoenrock (англ.)', '')],
    'm11-l1': [('## Частые исключения', 'QqWfw_CFR6Q', 'C# exception handling: try, catch, finally', BRO, '')],
    'm12-l1': [('## Стек и куча (упрощенно)', '95SkyJe3Fe0', 'C# Value vs Reference Types Explained', 'Mark Inman (англ.)', '')],
    'm12-l2': [('## Что выбрать', '5uWJ3YXW1BI', 'What is the Record Type in C#?', 'Bald. Bearded. Builder. (англ.)', ''),
               ('> **Частая ошибка новичка.** Сравнивать два обычных класса', 'j-fYT4MHNDk', 'Class vs. Struct vs. Record', 'tutorialsEU (англ.)', '')],
    'm12-l3': [('## Nullable reference types', 'KQqLnc1cKqM', 'C# Nullables: how to create and when to use them', 'tutorialsEU (англ.)', '')],
    'm13-l1': [('## default(T)', 'aNTDJ9bnRU4', 'C# generics', BRO, '')],
    'm14-l1': [('## Интерфейс', '06BrbJm7Sho', 'C# abstract classes', BRO, ''),
               ('## Проверка роли через is', '5p415gz2KBY', 'C# interfaces vs. abstract classes', 'tutorialsEU (англ.)', '')],
    'm14-l2': [('## S: Single Responsibility', 'kF7rQmSRlq0', 'SOLID Principles: Do You Really Understand Them?', 'Alex Hyett (англ.)', ''),
               ('## Шпаргалка', '4XLQPh3leg4', 'Understanding the SOLID Principles in 10 Minutes', 'The Serious CTO (англ.)', '')],
    'm15-l1': [('## Метод как значение', 'uAhVpw8zzm4', 'C# delegates in 8 minutes', 'tutorialsEU (англ.)', '')],
    'm15-l2': [('## Чем событие отличается', 'wbzQ8qnumdw', 'Delegates & Events in C#', 'LogicUnboxed (англ.)', '')],
    'm15-l3': [('## Ленивость (отложенное выполнение)', 'uv74SZ5MX5Q', 'C# yield: creating iterators for beginners', 'tutorialsEU (англ.)', '')],
    'm15-l4': [('## Свой IDisposable', 'SxP_ac0cu90', 'Using IDisposable in C#', 'Everything C# (англ.)', '')],
    'm16-l1': [('## Factory Method (фабричный метод)', 'jyTv-XCyAqA', 'Singleton: Design Patterns in 5 minutes', 'levonog (англ.)', ''),
               ('## Builder (строитель)', '-MHnvg7xZsI', 'Factory Method: Design Patterns in 5 minutes', 'levonog (англ.)', ''),
               ('## Проверь себя', 'xzzpH21LRnc', 'Builder: Design Patterns in 5 minutes', 'levonog (англ.)', '')],
    'm16-l2': [('## Observer (наблюдатель)', 'EdH-wm2QtJk', 'Strategy: Design Patterns in 5 minutes', 'levonog (англ.)', ''),
               ('## Decorator (декоратор)', '8nICu7ZSPtE', 'Observer Design Pattern (C#)', 'Raw Coding (англ.)', ''),
               ('## Как узнать паттерн в коде', 'iHqLN5QkqZk', 'Decorator: Design Patterns in 5 minutes', 'levonog (англ.)', '')],
    'm17-l1': [('## Ожидание без потока', 'CzRP0ZdWzRs', 'How the Async/Await keywords work in C#', 'Scott Steffes (англ.)', '')],
    'm13-l2': [('## Виды ограничений', 'u3a_7Ii3axE', 'C# Generic Constraints Explained', 'Developer Thing (англ.)', '')],
}


from video_meta import DUR
from lesson_starters import STARTERS


MEDIUM_OK = {155, 284}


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
                assert meta['difficulty'] == 'Easy' or num in MEDIUM_OK, num
                refs.append(dict(num=num, title=meta['title'], slug=meta['slug'], difficulty=meta['difficulty']))
                used.add(num)
            for anchor, vid, title, author, dur in VIDEOS.get(l['id'], []):
                dur = dur or DUR[vid]
                assert anchor in md, f"{l['id']}: нет якоря видео {anchor!r}"
                assert '|' not in title + author + dur
                md = md.replace(anchor, f'[[video:{vid}|{title}|{author}|{dur}]]\n\n{anchor}', 1)
            l['md'] = md
            if l['id'] in STARTERS:
                l['starter'] = STARTERS[l['id']]
            l['leetcode'] = refs
    assert len(used) >= 34, len(used)
    print('меток LeetCode:', len(used), 'видео:', sum(len(v) for v in VIDEOS.values()))
