"""Мини-фреймворк для раздела "Проект": шаги гайда пишутся в Project/guide.json.

Решение шага задается файлами (путь -> код). Файл из следующего шага заменяет файл из предыдущего,
поэтому решения можно собрать в рабочий проект на любом шаге и проверить кнопкой "Проверить шаг".
"""
import json, os, re

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'Project', 'guide.json')
STEPS = []
LANG = {'.cs': 'csharp', '.json': 'json', '.md': 'markdown', '.csproj': 'xml'}


def step(title, summary, md, criteria, hints, files, why, ask, commands=None, links=(), manual=False, after_hints=False, videos=()):
    """files: {путь: код}; why: почему сделано так; ask: вопросы с собеседования (вопрос, ответ)."""
    STEPS.append(dict(num=len(STEPS) + 1, title=title, summary=summary, md=md.strip(), criteria=list(criteria), hints=list(hints),
                      files={p: c.strip('\n') + '\n' for p, c in files.items()}, why=why.strip(), ask=ask, commands=commands,
                      links=links, manual=manual, after_hints=after_hints, videos=videos))


def solution_md(s):
    parts = []
    if s['commands']:
        parts.append('**Команды** (в папке решения):\n\n```powershell\n' + s['commands'].strip() + '\n```')
    for path, code in s['files'].items():
        fence = '````' if '```' in code else '```'
        parts.append(f'**`{path}`**\n\n{fence}{LANG.get(os.path.splitext(path)[1], "")}\n{code}{fence}')
    parts.append('### Почему так\n\n' + s['why'])
    parts.append('### Что спросят на собеседовании\n\n' + '\n\n'.join(f'**{q}**\n{a}' for q, a in s['ask']))
    return '\n\n'.join(parts)


def write(title, intro):
    out = dict(title=title, intro=intro.strip(), steps=[])
    for s in STEPS:
        md = s['md']
        if s['videos']:
            md += '\n\n## Видео\n\n' + '\n\n'.join(f'[[video:{v}|{t}|{a}|{d}]]' for v, t, a, d in s['videos'])
        out['steps'].append(dict(
            id=f'prj-{s["num"]:02d}', num=s['num'], title=s['title'], summary=s['summary'], md=md, criteria=s['criteria'],
            hints=s['hints'], solution=solution_md(s), links=[dict(title=t, url=u) for t, u in s['links']],
            manual=s['manual'], solutionAfterHints=s['after_hints']))
    text = json.dumps(out, ensure_ascii=False, indent=1)
    assert not re.search('[\u2013\u2014]', text), 'длинное тире в тексте'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text + '\n')
    print('Шагов проекта:', len(STEPS))
