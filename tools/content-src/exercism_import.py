"""Импорт задач Exercism (exercism/csharp, лицензия MIT).
Запуск: python3 exercism_import.py /путь/к/exercism-csharp
Условия переведены вручную (exercism_ru.py), тесты и заготовки берутся из репозитория как есть.
Проверка: пример решения из репозитория проходит все тесты, пустая заготовка нет.
"""
import json, os, re, sys, urllib.request
from exercism_ru import RU, ORDER, CONCEPT_ORDER, CONCEPT_DIFF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SERVER = os.environ.get('SL_SERVER', 'http://localhost:5080')

INTRO = '''
Задачи из открытого трека C# на [Exercism](https://exercism.org/tracks/csharp) (репозиторий
[exercism/csharp](https://github.com/exercism/csharp), лицензия MIT). Условия переведены на русский,
тесты оставлены оригинальными.

Как это устроено: в редакторе заготовка класса с методами, которые бросают `NotImplementedException`.
Замени их своей реализацией и нажми **Проверить тестами**: запустятся все юнит-тесты xUnit
(их код можно посмотреть под условием). Читать ввод и печатать ничего не нужно.

Задачи сгруппированы по модулям курса: после какого модуля их удобно решать.
'''

LICENSE_NOTE = 'Copyright (c) Exercism. Распространяется по лицензии MIT: https://github.com/exercism/csharp/blob/main/LICENSE'


def post(path, body):
    req = urllib.request.Request(SERVER + path, data=json.dumps(body).encode(), headers={'content-type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=120).read() or b'null')


def level(d):
    # трек Exercism: сложность 1-10, у нас 1-3
    return 1 if d <= 2 else 2 if d <= 5 else 3


def main(src):
    base = os.path.join(src, 'exercises', 'practice')
    track = json.load(open(os.path.join(src, 'config.json')))
    track_diff = {e['slug']: e.get('difficulty', 1) for e in track['exercises']['practice']}
    problems = []
    for module, slugs in ORDER:
        for slug in slugs:
            d = os.path.join(base, slug)
            cfg = json.load(open(os.path.join(d, '.meta', 'config.json')))
            sol = cfg['files']['solution'][0]
            test = cfg['files']['test'][0]
            stub = open(os.path.join(d, sol), encoding='utf-8').read()
            tests = open(os.path.join(d, test), encoding='utf-8').read()
            # у нас запускаются все тесты сразу, Skip только сбивает с толку
            tests = re.sub(r'\[Fact\(Skip\s*=\s*"[^"]*"\)\]', '[Fact]', tests)
            example = open(os.path.join(d, '.meta', 'Example.cs'), encoding='utf-8').read()
            names = re.findall(r'\[Fact[^\]]*\]\s*public\s+(?:async\s+)?\w+(?:<\w+>)?\s+(\w+)\s*\(', tests)
            ru = RU[slug]
            problems.append(dict(
                id='ex-' + slug, title=ru['title'], difficulty=level(track_diff.get(slug, 1)),
                kind='xunit', lessons=[module], statement=ru['md'].strip(), hints=ru.get('hints', []),
                starter=stub, testsSource=tests, solution=example,
                sourceUrl=f'https://exercism.org/tracks/csharp/exercises/{slug}', sourceName=slug,
                timeLimitMs=5000,
                tests=[dict(name=n.replace('_', ' '), sample=False) for n in names]))
    # концептуальные задачи: другая структура папки, атрибуты [Task(N)] и вспомогательные файлы
    cbase = os.path.join(src, 'exercises', 'concept')
    for module, slugs in CONCEPT_ORDER:
        for slug in slugs:
            d = os.path.join(cbase, slug)
            cfg = json.load(open(os.path.join(d, '.meta', 'config.json')))
            stub = open(os.path.join(d, cfg['files']['solution'][0]), encoding='utf-8').read()
            tests = open(os.path.join(d, cfg['files']['test'][0]), encoding='utf-8').read()
            tests = re.sub(r'\[Fact\(Skip\s*=\s*"[^"]*"\)\]', '[Fact]', tests)
            tests = re.sub(r'^\s*using Exercism\.Tests;\s*\n', '', tests, flags=re.M)
            tests = re.sub(r'^\s*\[Task\(\d+\)\]\s*\n', '', tests, flags=re.M)
            for extra in cfg['files'].get('invalidator', []):
                if extra.endswith('.cs'):
                    tests = tests.rstrip() + '\n\n' + open(os.path.join(d, extra), encoding='utf-8').read()
            example = open(os.path.join(d, cfg['files']['exemplar'][0]), encoding='utf-8').read()
            names = re.findall(r'\[Fact[^\]]*\]\s*public\s+(?:async\s+)?[\w<>]+\s+(\w+)\s*\(', tests)
            ru = RU[slug]
            problems.append(dict(
                id='ex-' + slug, title=ru['title'], difficulty=CONCEPT_DIFF.get(slug, 1),
                kind='xunit', lessons=[module], statement=ru['md'].strip(), hints=ru.get('hints', []),
                starter=stub, testsSource=tests, solution=example,
                sourceUrl=f'https://exercism.org/tracks/csharp/exercises/{slug}', sourceName=slug,
                timeLimitMs=5000,
                tests=[dict(name=n.replace('_', ' '), sample=False) for n in names]))
    problems.sort(key=lambda p: int(p['lessons'][0][1:]))   # устойчиво: внутри модуля порядок сохраняется

    out = dict(title='Exercism', intro=INTRO.strip() + '\n\n' + LICENSE_NOTE, topics=[], problems=problems)
    text = json.dumps(out, ensure_ascii=False, indent=1)
    for ch in ['\u2014', '\u2013']:
        assert ch not in text, 'тире в тексте'
    os.makedirs(os.path.join(ROOT, 'Exercism'), exist_ok=True)
    with open(os.path.join(ROOT, 'Exercism', 'exercism.json'), 'w', encoding='utf-8') as f:
        f.write(text)
    # лицензия рядом с контентом
    with open(os.path.join(ROOT, 'Exercism', 'LICENSE-exercism.txt'), 'w', encoding='utf-8') as f:
        f.write(open(os.path.join(src, 'LICENSE'), encoding='utf-8').read())
    print('записано задач:', len(problems))

    post('/api/reload', {})
    bad = 0
    for p in problems:
        r = post('/api/submit', {'problemId': p['id'], 'code': p['solution']})
        ok = r['verdict'] == 'AC' and r['total'] == len(p['tests'])
        r2 = post('/api/submit', {'problemId': p['id'], 'code': p['starter']})
        stub_fails = r2['verdict'] != 'AC'
        if not ok or not stub_fails:
            bad += 1
            print('!!', p['id'], r['verdict'], r['passed'], '/', r['total'], 'names', len(p['tests']), 'stub', r2['verdict'],
                  [d['message'] for d in r['diagnostics']][:3], [t for t in r['tests'] if t['verdict'] != 'AC'][:1])
        else:
            print('ok', p['id'], r['total'], 'тестов')
    print('ошибок:', bad)
    if bad:
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/ext/exercism-csharp')
