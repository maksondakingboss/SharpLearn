"""Сборка контента курса: уроки + задачи.
Ожидаемые ответы считаются эталонным C#-решением через сервер SharpLearn
и сверяются с Python-оракулом, чтобы поймать ошибки в обоих.
"""
import json, os, random, re, sys, urllib.request, concurrent.futures as cf

SERVER = 'http://localhost:5080/api/run'
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Content')

MODULES = []


class Module:
    def __init__(self, num, slug, title, desc):
        self.num, self.slug, self.title, self.desc = num, slug, title, desc
        self.id = f'm{num:02d}'
        self.lessons, self.problems = [], []
        MODULES.append(self)

    def lesson(self, slug, title, md, links=(), starter=None):
        self.lessons.append(dict(id=f'{self.id}-{slug}', title=title, md=md.strip() + '\n',
                                 links=[dict(title=t, url=u) for t, u in links], starter=starter))

    def problem(self, slug, title, diff, statement, inp, out, solution, oracle, tests,
                samples=2, hints=(), starter=None, checker='lines', notes=None, tl=2000, eps=1e-6):
        self.problems.append(dict(
            id=f'{self.id}-{slug}', title=title, difficulty=diff, statement=statement.strip(),
            inputFormat=inp.strip() if inp else None, outputFormat=out.strip(), notes=notes.strip() if notes else None,
            starter=starter if starter is not None else DEFAULT_STARTER,
            hints=list(hints), solution=solution.strip() + '\n', checker=checker, eps=eps, timeLimitMs=tl,
            _oracle=oracle, _tests=[t if t.endswith('\n') or t == '' else t + '\n' for t in tests], _samples=samples))


    def xproblem(self, slug, title, diff, statement, tests, solution, starter, hints=(), notes=None, tl=5000):
        """Задача с юнит-тестами (мини-xUnit): решение - классы, тесты - код на C#."""
        names = re.findall(r'\[Fact[^\]]*\]\s*public\s+(?:async\s+)?[\w<>]+\s+(\w+)\s*\(', tests)
        assert names, slug
        self.problems.append(dict(
            id=f'{self.id}-{slug}', title=title, difficulty=diff, kind='xunit', statement=statement.strip(),
            inputFormat=None, outputFormat=None, notes=notes.strip() if notes else None,
            starter=starter.strip() + '\n', hints=list(hints), solution=solution.strip() + '\n',
            testsSource=tests.strip() + '\n', timeLimitMs=tl,
            tests=[dict(name=n.replace('_', ' '), sample=False) for n in names]))


XUNIT_NOTE = ('Эта задача проверяется **юнит-тестами**: читать ввод и печатать ничего не нужно, нужно написать классы. '
              'Код тестов открыт под условием, по нему видно, как будут вызываться твои методы.')


DEFAULT_STARTER = "// Прочитай входные данные, реши задачу и выведи ответ\n\n"


def run_cs(code, inp):
    req = urllib.request.Request(SERVER, data=json.dumps({'code': code, 'input': inp, 'timeLimitMs': 10000, 'full': True}).encode(),
                                 headers={'content-type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def norm(s):
    lines = [l.rstrip() for l in s.replace('\r\n', '\n').split('\n')]
    while lines and lines[-1] == '':
        lines.pop()
    return lines


def tokens_close(a, b, eps):
    ta, tb = a.split(), b.split()
    if len(ta) != len(tb):
        return False
    for x, y in zip(ta, tb):
        if x == y:
            continue
        try:
            if abs(float(x) - float(y)) <= eps * max(1, abs(float(x))) + 1e-12:
                continue
        except ValueError:
            pass
        return False
    return True


def build(only=None):
    bad_chars = ['—', '–']
    problems_total = 0
    for m in MODULES:
        if only and m.id not in only:
            continue
        for p in m.problems:
            if p.get('kind') == 'xunit':
                XUNIT.append(p)
                continue
            jobs = []
            with cf.ThreadPoolExecutor(6) as ex:
                futs = [ex.submit(run_cs, p['solution'], t) for t in p['_tests']]
                results = [f.result() for f in futs]
            tests = []
            for i, (t, r) in enumerate(zip(p['_tests'], results)):
                if r['status'] != 'ok':
                    print(f"!! {p['id']} test {i}: status {r['status']} {r.get('stderr','')[:300]} {r.get('diagnostics')}")
                    sys.exit(1)
                cs_out = r['stdout']
                py_out = p['_oracle'](t)
                if p['checker'] == 'float':
                    same = tokens_close(py_out, cs_out, max(p['eps'], 1e-9))
                elif p['checker'] == 'tokens':
                    same = py_out.split() == cs_out.split()
                else:
                    same = norm(py_out) == norm(cs_out)
                if not same:
                    print(f"!! {p['id']} test {i} mismatch\nINPUT:\n{t}\nC#:\n{cs_out}\nPY:\n{py_out}")
                    sys.exit(1)
                tests.append(dict(**{'in': t, 'out': cs_out, 'sample': i < p['_samples']}))
            p['tests'] = tests
            problems_total += 1
            print(f"ok {p['id']} ({len(tests)} тестов)")
        data = dict(id=m.id, title=m.title, description=m.desc, lessons=m.lessons,
                    problems=[{k: v for k, v in p.items() if not k.startswith('_')} for p in m.problems])
        text = json.dumps(data, ensure_ascii=False, indent=1)
        for ch in bad_chars:
            if ch in text:
                idx = text.index(ch)
                print(f"!! длинное тире в {m.id}: ...{text[max(0, idx-60):idx+20]}...")
                sys.exit(1)
        with open(os.path.join(OUT_DIR, f'{m.num:02d}-{m.slug}.json'), 'w', encoding='utf-8') as f:
            f.write(text)
    print('Готово, задач ввода-вывода:', problems_total)
    verify_xunit()


XUNIT = []


def post(path, body):
    req = urllib.request.Request(SERVER.replace('/api/run', '') + path, data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=180).read() or b'null')


def verify_xunit():
    if not XUNIT:
        return
    post('/api/reload', {})
    bad = 0
    for p in XUNIT:
        r = post('/api/submit', {'problemId': p['id'], 'code': p['solution']})
        ok = r['verdict'] == 'AC' and r['total'] == len(p['tests'])
        r2 = post('/api/submit', {'problemId': p['id'], 'code': p['starter']})
        if not ok or r2['verdict'] == 'AC':
            bad += 1
            print('!!', p['id'], r['verdict'], r['passed'], '/', r['total'], 'имен', len(p['tests']), 'заготовка', r2['verdict'],
                  [d['message'] for d in r.get('diagnostics') or []][:3],
                  [t for t in r['tests'] if t['verdict'] != 'AC'][:2])
        else:
            print(f"ok {p['id']} ({r['total']} юнит-тестов, заготовка: {r2['verdict']})")
    print('xunit-задач:', len(XUNIT), 'ошибок:', bad)
    if bad:
        sys.exit(1)


# ---------- генераторы тестов
R = random.Random(2026)


def ints(n, lo, hi):
    return [R.randint(lo, hi) for _ in range(n)]


def line(xs):
    return ' '.join(map(str, xs))
