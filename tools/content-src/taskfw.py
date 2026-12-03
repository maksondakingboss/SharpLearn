"""Фреймворк для задач раздела "Задачи" (формат LeetCode: реализуй метод).
Ожидаемые ответы считает Python-оракул; затем эталонное C#-решение сдается
через сервер и обязано пройти все тесты (так сверяются обе реализации).
"""
import json, os, random, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SERVER = os.environ.get('SL_SERVER', 'http://localhost:5080')

R = random.Random(42)
TOPICS = []
PROBLEMS = []


def topic(id, title, lessons, intro=None):
    TOPICS.append(dict(id=id, title=title, lessons=lessons, intro=intro.strip() if intro else None))


CS_TYPES = {}


def starter_for(kind, method, params, ret, class_name):
    if kind == 'design':
        return None
    ps = ', '.join(f'{t} {n}' for n, t in params)
    return f"public class {class_name} {{\n    public {ret} {method}({ps}) {{\n        \n    }}\n}}\n"


def task(id, title, diff, topic, lc, method, params, ret, statement, constraints, solution, oracle, tests,
         samples=2, hints=(), compare='exact', kind='function', transform=None, output_param=None,
         class_name='Solution', starter=None, tl=2000):
    num, lc_title, slug = lc
    PROBLEMS.append(dict(
        id=f't-{id}', title=title, difficulty=diff, topic=topic, kind=kind,
        leetcode=dict(num=num, title=lc_title, slug=slug, difficulty={1: 'Easy', 2: 'Medium'}[diff]),
        className=class_name, method=method, params=[dict(name=n, type=t) for n, t in params], returnType=ret,
        compare=compare, transform=transform, outputParam=output_param,
        statement=statement.strip(), constraints=constraints.strip(),
        starter=starter if starter is not None else starter_for(kind, method, params, ret, class_name),
        hints=list(hints), solution=solution.strip() + '\n', timeLimitMs=tl,
        _oracle=oracle, _tests=tests, _samples=samples))


# ------------------------------------------------------------------ деревья и списки (как на LeetCode)

class TN:
    def __init__(self, v, l=None, r=None):
        self.val, self.left, self.right = v, l, r


def tree_from(lst):
    if not lst or lst[0] is None:
        return None
    root = TN(lst[0]); q = [root]; i = 1
    while q and i < len(lst):
        n = q.pop(0)
        if i < len(lst) and lst[i] is not None:
            n.left = TN(lst[i]); q.append(n.left)
        i += 1
        if i < len(lst) and lst[i] is not None:
            n.right = TN(lst[i]); q.append(n.right)
        i += 1
    return root


def tree_to(root):
    out, q = [], [root]
    while q:
        n = q.pop(0)
        if n is None:
            out.append(None); continue
        out.append(n.val); q.append(n.left); q.append(n.right)
    while out and out[-1] is None:
        out.pop()
    return out


def rand_tree(n, lo=-50, hi=50, vals=None):
    """Случайное дерево из n узлов -> список в формате LeetCode."""
    if n == 0:
        return []
    nodes = [TN(vals[i] if vals else R.randint(lo, hi)) for i in range(n)]
    root = nodes[0]
    for node in nodes[1:]:
        cur = root
        while True:
            side = R.choice(['left', 'right'])
            nxt = getattr(cur, side)
            if nxt is None:
                setattr(cur, side, node); break
            cur = nxt
    return tree_to(root)


def mirror(root):
    if root is None:
        return None
    return TN(root.val, mirror(root.right), mirror(root.left))


def copy_tree(root):
    if root is None:
        return None
    return TN(root.val, copy_tree(root.left), copy_tree(root.right))


# ------------------------------------------------------------------ сборка

def post(path, body):
    req = urllib.request.Request(SERVER + path, data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=120).read() or b'null')


TASKS_TITLE = 'Задачи в формате LeetCode'
TASKS_INTRO = '''
Здесь задачи устроены как на LeetCode: в редакторе уже есть `class Solution` с методом, нужно написать
его тело. Проверка вызывает метод напрямую с разными входными данными. Читать ввод и печатать ответ не нужно.

* **Запустить примеры** прогоняет тесткейсы из поля внизу. Формат как на LeetCode: каждое значение на своей строке,
  параметры по порядку. Можно дописать свои, ожидаемый ответ посчитает эталонное решение.
* **Отправить** проверяет на всех тестах, включая скрытые.
* У каждой задачи есть ссылка на похожую задачу LeetCode. Решил здесь, сдай и там: LeetCode проверит еще и скорость.

Условия написаны заново, на русском. Темы можно проходить в любом порядке, но рядом с темой указано, какой урок стоит пройти до нее.
'''


def build():
    out = dict(title=TASKS_TITLE, intro=TASKS_INTRO.strip(), topics=TOPICS, problems=[])
    for p in PROBLEMS:
        tests = []
        for i, args in enumerate(p['_tests']):
            exp = p['_oracle'](*json.loads(json.dumps(args)))
            tests.append({'args': args, 'expected': exp, 'sample': i < p['_samples']})
        q = {k: v for k, v in p.items() if not k.startswith('_')}
        q['tests'] = tests
        out['problems'].append(q)
    text = json.dumps(out, ensure_ascii=False, indent=1)
    for ch in ['—', '–']:
        if ch in text:
            i = text.index(ch); print('!! длинное тире:', text[max(0, i - 60):i + 20]); sys.exit(1)
    os.makedirs(os.path.join(ROOT, 'Tasks'), exist_ok=True)
    path = os.path.join(ROOT, 'Tasks', 'tasks.json')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print('записано', path, len(out['problems']), 'задач')

    # Проверка: эталон проходит все тесты, заготовка не проходит
    post('/api/reload', {})
    bad = 0
    for p in out['problems']:
        r = post('/api/submit', {'problemId': p['id'], 'code': p['solution']})
        if r['verdict'] != 'AC':
            bad += 1
            fail = next((t for t in r['tests'] if t['verdict'] != 'AC'), None)
            print('!!', p['id'], r['verdict'], r['message'], json.dumps(fail, ensure_ascii=False)[:600] if fail else r.get('diagnostics'))
        else:
            print('ok', p['id'], len(p['tests']), 'тестов')
        if p['starter']:
            r2 = post('/api/submit', {'problemId': p['id'], 'code': p['starter']})
            if r2['verdict'] == 'AC':
                print('!! заготовка проходит тесты:', p['id']); bad += 1
    print('ошибок:', bad)
    if bad:
        sys.exit(1)
