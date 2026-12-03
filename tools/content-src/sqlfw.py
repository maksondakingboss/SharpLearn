"""Мини-фреймворк для раздела SQL: модули с уроками и задачами пишутся в Sql/NN-slug.json.

Ожидаемые ответы не хранятся: их считает сам SharpLearn, выполняя эталонное решение на SQL Server
ученика (результат кэшируется). Для самопроверки у задач есть второе решение `alt`, написанное другим
способом: на компьютере ученика эталон, alt и заготовка прогоняются через /api/sql/selfcheck.
"""
import json, os, re, sys

OUT_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'Sql')
MODULES = []
ML = 'https://learn.microsoft.com/ru-ru/sql/t-sql'
MT = 'https://metanit.com/sql/sqlserver'

BASE = 'Учебные данные'


class SqlModule:
    def __init__(self, num, slug, title, description):
        self.num, self.slug, self.id = num, slug, f's{num:02d}'
        self.title, self.description = title, description
        self.lessons, self.problems = [], []
        MODULES.append(self)

    def lesson(self, lid, title, md, links=(), starter=None, lang=None):
        """lang='csharp': заготовка урока на C# и запуск со свежей копией базы (строка подключения в SL_DB)."""
        self.lessons.append(dict(id=f'{self.id}-{lid}', title=title, md=md.strip(), starter=starter, lang=lang,
                                 links=[dict(title=t, url=u) for t, u in links]))

    def csproblem(self, slug, title, diff, statement, tests, solution, starter, alt=None, hints=(), setup=None, tl=15000):
        """Задача на C# с базой (ADO.NET, EF Core): решение это классы, тесты xUnit получают строку
        подключения к свежей копии базы из переменной окружения SL_DB. setup: SQL перед запуском тестов."""
        names = re.findall(r'\[Fact[^\]]*\]\s*public\s+(?:async\s+)?[\w<>]+\s+(\w+)\s*\(', tests)
        assert names, slug
        for text in (statement, solution, starter, tests, alt or ''):
            assert re.search(r'[—–]', text) is None, slug
        self.problems.append(dict(
            id=f'{self.id}-{slug}', title=title, difficulty=diff, kind='xunit', data=True, statement=statement.strip(),
            starter=starter.strip() + '\n', solution=solution.strip() + '\n', alt=(alt.strip() + '\n') if alt else None,
            hints=list(hints), timeLimitMs=tl, testsSource=tests.strip() + '\n',
            tests=[dict(name=n.replace('_', ' '), setup=(setup.strip() if (setup and i == 0) else None), sample=False)
                   for i, n in enumerate(names)]))

    def problem(self, slug, title, diff, statement, solution, starter, alt=None, ordered=False,
                tests=((BASE, None, None),), hints=(), forbid=()):
        """tests: (название, setup SQL или None, проверочный запрос или None)."""
        assert re.search(r'[—–]', statement + solution) is None, slug
        self.problems.append(dict(
            id=f'{self.id}-{slug}', title=title, difficulty=diff, kind='sql', statement=statement.strip(),
            starter=starter.strip() + '\n', solution=solution.strip() + '\n', alt=(alt.strip() + '\n') if alt else None,
            ordered=ordered, hints=list(hints), timeLimitMs=10000,
            forbid=[dict(pattern=pat, message=msg) for pat, msg in forbid],
            tests=[dict(name=n, setup=(s.strip() if s else None), check=(c.strip() if c else None), sample=False) for n, s, c in tests]))

    def to_json(self):
        return dict(id=self.id, title=self.title, description=self.description,
                    lessons=self.lessons, problems=self.problems)


def apply_videos():
    from sql_videos import VIDEOS
    for m in MODULES:
        for l in m.lessons:
            for anchor, vid, title, author, dur in VIDEOS.get(l['id'], []):
                assert anchor in l['md'], f"{l['id']}: нет якоря видео {anchor!r}"
                assert '|' not in title + author + dur
                l['md'] = l['md'].replace(anchor, f'[[video:{vid}|{title}|{author}|{dur}]]\n\n{anchor}', 1)


def write_all():
    apply_videos()
    os.makedirs(OUT_DIR, exist_ok=True)
    for f in os.listdir(OUT_DIR):
        if re.match(r'\d\d-.*\.json$', f): os.remove(os.path.join(OUT_DIR, f))
    for m in MODULES:
        text = json.dumps(m.to_json(), ensure_ascii=False, indent=1)
        assert '—' not in text and '–' not in text, m.id
        with open(os.path.join(OUT_DIR, f'{m.num:02d}-{m.slug}.json'), 'w', encoding='utf-8') as f:
            f.write(text)
    print('SQL-модулей:', len(MODULES), 'уроков:', sum(len(m.lessons) for m in MODULES),
          'задач:', sum(len(m.problems) for m in MODULES))
