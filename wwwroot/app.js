'use strict';
// SharpLearn: фронтенд. Monaco + свой C#-сервер подсказок на Roslyn.
// Разделы: Обучение (уроки + задачи с вводом/выводом), Задачи (формат LeetCode), Exercism, SQL, Проект.

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => (s ?? '').toString().replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

async function api(path, body) {
  const opt = body === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) };
  const r = await fetch('/api' + path, opt);
  if (!r.ok) throw new Error(r.status + ' ' + path);
  const t = await r.text();
  return t ? JSON.parse(t) : null;
}

const state = {
  course: null,
  tasks: null,        // каталог раздела "Задачи"
  exercism: null,     // каталог Exercism
  mode: 'learn',      // learn | tasks | exercism | sql | project
  order: [],          // плоский список курса: {type, id, title, moduleId}
  view: null,         // {type: 'lesson'|'problem'|'task'|'ex'|'sandbox'|'home'|'tasks'|'exercism'|'leetcode', id, data, codeMode}
  models: new Map(),  // key -> monaco model
  starters: new Map(),
  settings: {},
  filter: { q: '', topic: '', diff: '', status: '' },
};
let editor;

const DIFF = { 1: 'Easy', 2: 'Medium', 3: 'Hard' };
const DIFF_RU = { 1: 'Легкая', 2: 'Средняя', 3: 'Сложная' };

// ===================================================================== Старт

require.config({ paths: { vs: 'lib/monaco/vs' } });
require(['vs/editor/editor.main'], async () => {
  await loadAll();
  applySettings();
  createEditor();
  registerLanguageFeatures();
  registerSqlCompletion();
  bindUi();
  window.addEventListener('hashchange', route);
  route();
});

async function loadAll() {
  const [course, tasks, ex, sql, project] = await Promise.all([api('/course'), api('/tasks'), api('/exercism'), api('/sql'), api('/project')]);
  state.course = course;
  state.tasks = tasks;
  state.exercism = ex;
  state.sql = sql;
  state.project = project;
  course.leetcodeSolvedSet = new Set(course.leetcodeSolved || []);
  state.settings = course.settings || {};
  state.sqlOrder = [];
  for (const m of sql.modules) {
    for (const l of m.lessons) state.sqlOrder.push({ type: 'sql-lesson', id: l.id, title: l.title, moduleId: m.id });
    for (const p of m.problems) state.sqlOrder.push({ type: 'sql-problem', id: p.id, title: p.title, moduleId: m.id });
  }
  state.order = [];
  for (const m of course.modules) {
    for (const l of m.lessons) state.order.push({ type: 'lesson', id: l.id, title: l.title, moduleId: m.id });
    for (const p of m.problems) state.order.push({ type: 'problem', id: p.id, title: p.title, moduleId: m.id });
  }
  renderSidebar();
}

async function refreshSummaries() {
  const [course, tasks, ex, sql, project] = await Promise.all([api('/course'), api('/tasks'), api('/exercism'), api('/sql'), api('/project')]);
  state.course = course;
  state.tasks = tasks;
  state.exercism = ex;
  state.sql = sql;
  state.project = project;
  course.leetcodeSolvedSet = new Set(course.leetcodeSolved || []);
  renderSidebar();
  renderProgress();
}

function setSection(mode) {
  if (state.mode !== mode) {
    state.mode = mode;
    renderSidebar();
  }
  $$('#modeSwitch button').forEach(b => b.classList.toggle('active', b.dataset.mode === mode));
  renderProgress();
}

function renderProgress() {
  let solved, total, title;
  if (state.mode === 'tasks') ({ solved, total } = state.course.tasks), title = 'Решено задач раздела';
  else if (state.mode === 'exercism') ({ solved, total } = state.course.exercism), title = 'Решено задач Exercism';
  else if (state.mode === 'sql') ({ solved, total } = state.sql), title = 'Решено задач SQL';
  else if (state.mode === 'project') ({ solved, total } = state.project), title = 'Пройдено шагов проекта';
  else solved = state.course.solved, total = state.course.totalProblems, title = 'Решено задач курса';
  $('#ptext').textContent = `${solved} / ${total}`;
  $('#pfill').style.width = total ? (100 * solved / total) + '%' : '0';
  $('#progressBox').title = title;
}

// ===================================================================== Боковая панель

function renderSidebar() {
  if (state.mode === 'tasks') renderSetSidebar(state.tasks, 'task');
  else if (state.mode === 'exercism') renderSetSidebar(state.exercism, 'ex');
  else if (state.mode === 'sql') renderCourseSidebar(true);
  else if (state.mode === 'project') renderProjectSidebar();
  else renderCourseSidebar();
  markActiveItem();
}

function statusMark(p) {
  return p.status === 'solved' ? '&#10003;' : p.status === 'attempted' ? (p.score + '%') : '';
}

function renderCourseSidebar(sql = false) {
  const openIds = new Set($$('.module.open').map(e => e.dataset.id));
  const cur = state.view;
  const lc = state.course.leetcode;
  const order = sql ? state.sqlOrder : state.order;
  const pre = sql ? 'sql-' : '';
  const modules = (sql ? state.sql.modules : state.course.modules).map((m, i) => {
    const solved = m.problems.filter(p => p.status === 'solved').length;
    const done = m.problems.length > 0 && solved === m.problems.length;
    const isOpen = openIds.has(m.id) || (cur && order.find(o => o.id === cur.id)?.moduleId === m.id);
    const lessons = m.lessons.map(l => `
      <a class="item ${l.read ? 'read' : ''}" href="#/${pre}lesson/${l.id}" data-id="${l.id}">
        <span class="ic">${l.read ? '&#10003;' : '&#128214;'}</span><span class="t">${esc(l.title)}</span>
        ${l.leetcode ? `<span class="lc-count" title="Задач LeetCode после урока: ${l.leetcode}">LC ${l.leetcode}</span>` : ''}</a>`).join('');
    const problems = m.problems.map(p => `
      <a class="item" href="#/${pre}problem/${p.id}" data-id="${p.id}">
        <span class="ic">&#9998;</span><span class="t">${esc(p.title)}</span>
        <span class="diff">${'&#9733;'.repeat(p.difficulty || 1)}</span>
        <span class="st ${p.status ? 'st-' + p.status : ''}">${statusMark(p)}</span></a>`).join('');
    return `<div class="module ${isOpen ? 'open' : ''} ${done ? 'done' : ''}" data-id="${m.id}">
      <div class="module-head"><span class="module-num">${done ? '&#10003;' : i + 1}</span>
        <span class="module-title">${esc(m.title)}</span>
        <span class="module-count">${solved}/${m.problems.length}</span></div>
      <div class="module-items">${lessons}${problems}</div></div>`;
  }).join('');
  $('#course').innerHTML = sql
    ? `<a class="side-link" href="#/sql" data-id="sql"><span>&#128452; Учебная база и песочница</span><span class="muted">${state.sql.solved}/${state.sql.total}</span></a>
    ${modules || '<div class="placeholder" style="padding:12px">Модулей SQL пока нет</div>'}`
    : `<a class="side-link" href="#/leetcode" data-id="leetcode"><span>&#128506; Карта LeetCode</span><span class="muted">${lc.solved}/${lc.total}</span></a>
    ${modules}`;
  $$('.module-head').forEach(h => h.onclick = () => h.parentElement.classList.toggle('open'));
}

function filteredProblems(set) {
  const f = state.filter;
  const q = f.q.trim().toLowerCase();
  return set.problems.filter(p =>
    (!q || p.title.toLowerCase().includes(q) || (p.leetcode && (String(p.leetcode.num) === q.replace('#', '') || p.leetcode.title.toLowerCase().includes(q)))) &&
    (!f.topic || p.topic === f.topic) &&
    (!f.diff || String(p.difficulty) === f.diff) &&
    (!f.status || (f.status === 'none' ? !p.status : p.status === f.status)));
}

function renderSetSidebar(set, kind) {
  const isTasks = kind === 'task';
  const list = isTasks ? filteredProblems(set) : set.problems;
  const groups = isTasks
    ? set.topics.map(t => ({ id: t.id, title: t.title, items: list.filter(p => p.topic === t.id) }))
    : groupByModule(set, list);
  const total = set.problems.length;
  const solved = set.problems.filter(p => p.status === 'solved').length;
  $('#course').innerHTML = `
    <a class="side-link" href="#/${isTasks ? 'tasks' : 'exercism'}" data-id="${isTasks ? 'tasks' : 'exercism'}">
      <span>${isTasks ? '&#128203; Каталог задач' : '&#128218; О разделе Exercism'}</span><span class="muted">${solved}/${total}</span></a>
    ${isTasks ? `<div class="side-search"><input id="sideSearch" type="search" placeholder="Поиск: название или номер LeetCode" value="${esc(state.filter.q)}"></div>` : ''}
    ${groups.filter(g => g.items.length).map(g => `
      <div class="module open" data-id="${g.id}">
        <div class="module-head"><span class="module-title">${esc(g.title)}</span>
          <span class="module-count">${g.items.filter(p => p.status === 'solved').length}/${g.items.length}</span></div>
        <div class="module-items">${g.items.map(p => `
          <a class="item" href="#/${kind}/${p.id}" data-id="${p.id}">
            <span class="dot d${p.difficulty}" title="${DIFF[p.difficulty]}"></span>
            <span class="t">${esc(p.title)}</span>
            ${p.leetcode ? `<span class="lc-num">#${p.leetcode.num}</span>` : ''}
            <span class="st ${p.status ? 'st-' + p.status : ''}">${statusMark(p)}</span></a>`).join('')}</div></div>`).join('')
    || '<div class="placeholder" style="padding:12px">Ничего не найдено</div>'}`;
  $$('.module-head').forEach(h => h.onclick = () => h.parentElement.classList.toggle('open'));
  const s = $('#sideSearch');
  if (s) s.oninput = () => {
    state.filter.q = s.value;
    renderSetSidebar(set, kind);
    const s2 = $('#sideSearch');
    s2.focus();
    s2.setSelectionRange(s2.value.length, s2.value.length);
    if (state.view?.type === 'tasks') renderTaskTable();
  };
}

function groupByModule(set, list) {
  const mods = set.modules || [];
  const groups = mods.map(m => ({ id: m.id, title: m.title, items: list.filter(p => (p.lessons || [])[0] === m.id) }));
  const rest = list.filter(p => !mods.some(m => m.id === (p.lessons || [])[0]));
  if (rest.length) groups.push({ id: 'other', title: 'Другое', items: rest });
  return groups;
}

function markActiveItem() {
  const id = state.view?.id ?? state.view?.type;
  $$('#course [data-id]').forEach(a => {
    if (a.classList.contains('module')) return;
    a.classList.toggle('active', a.dataset.id === id);
  });
  const act = $('.item.active, .side-link.active');
  if (act) {
    act.closest('.module')?.classList.add('open');
    act.scrollIntoView({ block: 'nearest' });
  }
}

// ===================================================================== Редактор

function createEditor() {
  editor = monaco.editor.create($('#editor'), {
    language: 'csharp',
    theme: state.settings.theme === 'light' ? 'vs' : 'vs-dark',
    fontSize: +(state.settings.fontSize || 15),
    fontFamily: "'Cascadia Code', 'JetBrains Mono', Consolas, monospace",
    fontLigatures: true,
    minimap: { enabled: state.settings.minimap === 'on' },
    automaticLayout: true,
    tabCompletion: 'on',            // сниппет: префикс + Tab
    suggestOnTriggerCharacters: true,
    quickSuggestions: { other: true, comments: false, strings: false },
    quickSuggestionsDelay: 80,
    acceptSuggestionOnEnter: 'on',
    wordBasedSuggestions: 'off',
    snippetSuggestions: 'top',
    suggest: { showWords: false, preview: true, showStatusBar: true, localityBonus: true },
    parameterHints: { enabled: true, cycle: true },
    autoClosingBrackets: 'always',
    autoClosingQuotes: 'always',
    autoIndent: 'full',
    formatOnType: true,
    bracketPairColorization: { enabled: true },
    guides: { bracketPairs: 'active', indentation: true },
    renderWhitespace: 'selection',
    scrollBeyondLastLine: false,
    smoothScrolling: true,
    cursorSmoothCaretAnimation: 'on',
    stickyScroll: { enabled: false },
    tabSize: 4,
    insertSpaces: true,
    fixedOverflowWidgets: true,
    padding: { top: 8 },
  });

  editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => runCode());
  editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => submitCode());
  editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => { saveDraftNow(); toast('Сохранено'); });

  editor.onDidChangeModelContent(() => {
    scheduleDiagnostics();
    scheduleSave();
  });
}

function codeMode() {
  return state.view?.codeMode || 'program';
}

function getModel(key, initial, lang = 'csharp') {
  let m = state.models.get(key);
  if (!m) {
    m = monaco.editor.createModel(initial ?? '', lang, monaco.Uri.parse(`file:///${encodeURIComponent(key)}/${lang === 'sql' ? 'query.sql' : 'Program.cs'}`));
    m.updateOptions({ tabSize: 4, insertSpaces: true });
    state.models.set(key, m);
  }
  return m;
}

function setEditorModel(key, code, starter, fileName = 'Program.cs', lang = 'csharp') {
  state.starters.set(key, starter ?? '');
  const existed = state.models.has(key);
  const m = getModel(key, code, lang);
  if (m.getLanguageId() !== lang) monaco.editor.setModelLanguage(m, lang);
  if (!existed) m.setValue(code ?? '');
  editor.setModel(m);
  $('#fileName').textContent = fileName;
  scheduleDiagnostics(0);
}

function replaceEditorText(text) {
  const m = editor.getModel();
  editor.pushUndoStop();
  editor.executeEdits('sharplearn', [{ range: m.getFullModelRange(), text }]);
  editor.pushUndoStop();
  editor.setPosition({ lineNumber: 1, column: 1 });
  editor.focus();
}

function currentKey() {
  const v = state.view;
  if (!v) return 'sandbox';
  if (['problem', 'task', 'ex', 'sql'].includes(v.type)) return 'p:' + v.id;
  if (v.type === 'lesson') return 'l:' + v.id;
  if (v.type === 'sqlhome') return 'sqlsandbox';
  if (v.type.startsWith('project')) return null;   // редактора на экране нет, сохранять нечего
  return 'sandbox';
}

// --- автосохранение
let saveTimer;
function scheduleSave() {
  clearTimeout(saveTimer);
  $('#saveState').textContent = '';
  saveTimer = setTimeout(saveDraftNow, 900);
}
function saveDraftNow() {
  clearTimeout(saveTimer);
  const key = currentKey();
  if (!key) return;
  const code = editor.getValue();
  api('/draft', { key, code }).then(() => { $('#saveState').textContent = 'сохранено'; }).catch(() => { $('#saveState').textContent = 'не сохранено!'; });
}

// --- диагностика (красные подчеркивания)
let diagTimer, diagSeq = 0;
function scheduleDiagnostics(delay = 450) {
  clearTimeout(diagTimer);
  diagTimer = setTimeout(async () => {
    const model = editor.getModel();
    const seq = ++diagSeq;
    if (codeMode() === 'sql') { monaco.editor.setModelMarkers(model, 'roslyn', []); return; }
    try {
      const diags = await api('/diagnostics', { code: model.getValue(), mode: codeMode() });
      if (seq !== diagSeq || model !== editor.getModel()) return;
      showDiagnostics(diags, model);
    } catch { /* сервер выключен */ }
  }, delay);
}

function showDiagnostics(diags, model = editor.getModel()) {
  const list = diags || [];
  monaco.editor.setModelMarkers(model, 'roslyn', list.map(d => ({
    severity: d.severity === 'error' ? monaco.MarkerSeverity.Error : monaco.MarkerSeverity.Warning,
    message: d.message, code: d.code,
    startLineNumber: d.line, startColumn: d.column, endLineNumber: d.endLine, endColumn: d.endColumn,
  })));
  const errs = list.filter(d => d.severity === 'error').length;
  const badge = $('#errCount');
  badge.hidden = errs === 0;
  badge.textContent = errs;
  $('#tab-problems').innerHTML = list.length ? diagListHtml(list) : '<div class="placeholder">Ошибок нет</div>';
  bindDiagClicks($('#tab-problems'));
}

function diagListHtml(diags) {
  return diags.map(d => `<div class="diag ${d.severity}" data-line="${d.line}" data-col="${d.column}">
    <span class="sev">${d.severity === 'error' ? '&#10006;' : '&#9888;'}</span>
    <span class="loc">${d.line}:${d.column}</span>
    <span>${esc(d.message)} <span class="code">${d.code}</span></span></div>`).join('');
}

function bindDiagClicks(root) {
  $$('.diag', root).forEach(el => el.onclick = () => {
    const pos = { lineNumber: +el.dataset.line, column: +el.dataset.col };
    editor.setPosition(pos);
    editor.revealPositionInCenter(pos);
    editor.focus();
  });
}

// ===================================================================== IntelliSense

function registerLanguageFeatures() {
  const K = monaco.languages.CompletionItemKind;
  const kinds = {
    method: K.Method, extension: K.Method, property: K.Property, field: K.Field, event: K.Event,
    class: K.Class, struct: K.Struct, interface: K.Interface, enum: K.Enum, enumMember: K.EnumMember,
    namespace: K.Module, local: K.Variable, parameter: K.Variable, keyword: K.Keyword, constant: K.Constant,
    delegate: K.Function, typeParameter: K.TypeParameter, text: K.Text,
  };
  const snippetPrefixes = new Set(window.SNIPPETS.map(s => s.prefix));

  // 1) Сниппеты: мгновенно, без сервера (работают по Tab)
  monaco.languages.registerCompletionItemProvider('csharp', {
    provideCompletionItems(model, position) {
      const word = model.getWordUntilPosition(position);
      const lineBefore = model.getLineContent(position.lineNumber).slice(0, word.startColumn - 1);
      if (/\.\s*$/.test(lineBefore)) return { suggestions: [] };
      if (inStringOrComment(lineBefore)) return { suggestions: [] };
      const range = new monaco.Range(position.lineNumber, word.startColumn, position.lineNumber, word.endColumn);
      return {
        suggestions: window.SNIPPETS.map(s => ({
          label: { label: s.prefix, description: s.desc },
          kind: K.Snippet,
          insertText: s.body,
          insertTextRules: monaco.languages.CompletionItemInsertTextRule.InsertAsSnippet,
          documentation: { value: '```csharp\n' + s.body.replace(/\$\{\d+:([^}]*)\}/g, '$1').replace(/\$\d/g, '') + '\n```' },
          detail: 'сниппет (Tab)',
          sortText: '!' + s.prefix,
          range,
        })),
      };
    },
  });

  // 2) Roslyn: переменные, методы, типы, члены после точки
  monaco.languages.registerCompletionItemProvider('csharp', {
    triggerCharacters: ['.'],
    async provideCompletionItems(model, position, ctx, token) {
      const code = model.getValue();
      const offset = model.getOffsetAt(position);
      let res;
      try { res = await api('/complete', { code, position: offset, mode: codeMode() }); } catch { return { suggestions: [] }; }
      if (token.isCancellationRequested || !res) return { suggestions: [] };
      const s = model.getPositionAt(res.replaceStart), e = model.getPositionAt(res.replaceEnd);
      const range = new monaco.Range(s.lineNumber, s.column, e.lineNumber, e.column);
      const suggestions = [];
      for (const it of res.items) {
        if (it.kind === 'keyword' && snippetPrefixes.has(it.label)) continue;
        suggestions.push({
          label: it.label,
          kind: kinds[it.kind] ?? kinds.text,
          detail: it.detail || undefined,
          documentation: it.doc ? { value: it.doc } : undefined,
          sortText: it.sortText,
          insertText: it.insertText,
          range,
        });
      }
      return { suggestions };
    },
  });

  // 3) Описание при наведении
  monaco.languages.registerHoverProvider('csharp', {
    async provideHover(model, position) {
      const offset = model.getOffsetAt(position);
      let r;
      try { r = await api('/hover', { code: model.getValue(), position: offset, mode: codeMode() }); } catch { return null; }
      if (!r) return null;
      const s = model.getPositionAt(r.start), e = model.getPositionAt(r.end);
      return { range: new monaco.Range(s.lineNumber, s.column, e.lineNumber, e.column), contents: [{ value: r.markdown }] };
    },
  });

  // 4) Подсказка параметров при вводе "(" и ","
  monaco.languages.registerSignatureHelpProvider('csharp', {
    signatureHelpTriggerCharacters: ['(', ','],
    signatureHelpRetriggerCharacters: [')'],
    async provideSignatureHelp(model, position) {
      let r;
      try { r = await api('/signature', { code: model.getValue(), position: model.getOffsetAt(position), mode: codeMode() }); } catch { return null; }
      if (!r || !r.signatures?.length) return null;
      return {
        value: {
          signatures: r.signatures.map(s => ({
            label: s.label,
            documentation: s.doc ? { value: s.doc } : undefined,
            parameters: s.parameters.map(p => ({ label: [p.start, p.end], documentation: p.doc ? { value: p.doc } : undefined })),
          })),
          activeSignature: r.activeSignature,
          activeParameter: r.activeParameter,
        },
        dispose() { },
      };
    },
  });
}

function inStringOrComment(lineBefore) {
  if (lineBefore.includes('//')) {
    const q = (lineBefore.split('//')[0].match(/"/g) || []).length;
    if (q % 2 === 0) return true;
  }
  return ((lineBefore.match(/(?<!\\)"/g) || []).length % 2) === 1;
}

// ===================================================================== Маршруты

async function route() {
  const h = location.hash.replace(/^#\/?/, '');
  const [type, id] = h.split('/');
  try {
    switch (type) {
      case 'lesson': setSection('learn'); await openLesson(id); break;
      case 'problem': setSection('learn'); await openProblem(id, 'problem'); break;
      case 'leetcode': setSection('learn'); await openLeetcodeMap(); break;
      case 'tasks': setSection('tasks'); await openTaskCatalog(); break;
      case 'task': setSection('tasks'); await openProblem(id, 'task'); break;
      case 'exercism': setSection('exercism'); await openExercismHome(); break;
      case 'ex': setSection('exercism'); await openProblem(id, 'ex'); break;
      case 'sql': setSection('sql'); await openSqlHome(); break;
      case 'sql-lesson': setSection('sql'); await openLesson(id, true); break;
      case 'sql-problem': setSection('sql'); await openProblem(id, 'sql'); break;
      case 'project': setSection('project'); await openProjectHome(); break;
      case 'project-step': setSection('project'); await openProjectStep(id); break;
      case 'sandbox': await openSandbox(); break;
      default: setSection('learn'); await openHome();
    }
  } catch (e) {
    $('#content').innerHTML = `<h1>Не найдено</h1><p>${esc(e.message)}</p>`;
  }
  markActiveItem();
  if (!['tasks', 'exercism', 'leetcode', 'sql', 'project'].includes(type)) localStorage.setItem('sl:last', location.hash);
  $('#left').scrollTop = 0;
}

/** Настраивает правую панель под тип открытого экрана. */
function setPanel(kind) {
  $('#main').classList.toggle('project', kind === 'project');
  if (kind === 'project') return;
  const run = $('#btnRun'), submit = $('#btnSubmit'), reset = $('#btnReset');
  const stdin = $('#stdin');
  submit.style.display = ['problem', 'task', 'ex', 'sql'].includes(kind) ? '' : 'none';
  run.style.display = kind === 'ex' ? 'none' : '';
  reset.style.display = kind === 'sandbox' ? 'none' : '';
  submit.dataset.label = kind === 'ex' ? '&#10003; Проверить тестами' : '&#10003; Отправить';
  run.dataset.label = kind === 'task' ? '&#9654; Запустить примеры' : ['sql', 'sqllesson', 'sqlhome'].includes(kind) ? '&#9654; Выполнить' : '&#9654; Запустить';
  submit.innerHTML = submit.dataset.label;
  run.innerHTML = run.dataset.label;
  stdin.disabled = ['ex', 'sql', 'sqllesson', 'sqlhome'].includes(kind);
  reset.style.display = ['sandbox', 'sqlhome'].includes(kind) ? 'none' : '';
  if (kind === 'task') {
    $('#inputTitle').innerHTML = 'Тесткейсы <span class="muted">(по строке на параметр, как на LeetCode)</span>';
    stdin.placeholder = 'Например:\n[2,7,11,15]\n9';
  } else if (['sql', 'sqllesson', 'sqlhome'].includes(kind)) {
    $('#inputTitle').innerHTML = 'Ввод <span class="muted">не нужен</span>';
    stdin.value = '';
    stdin.placeholder = 'Запрос выполняется на свежей копии учебной базы склада. Схема: раздел SQL, ссылка «Учебная база».';
  } else if (kind === 'ex') {
    $('#inputTitle').innerHTML = 'Ввод <span class="muted">не нужен</span>';
    stdin.value = '';
    stdin.placeholder = 'Эта задача проверяется юнит-тестами: нажми "Проверить тестами".';
  } else {
    $('#inputTitle').innerHTML = 'Ввод <span class="muted">(stdin)</span>';
    stdin.placeholder = 'Входные данные для запуска (то, что прочитает Console.ReadLine)';
  }
  $('#tab-output').innerHTML = `<div class="placeholder">${kind === 'ex' ? 'Нажми &laquo;Проверить тестами&raquo; (Ctrl+Shift+Enter)'
    : ['sql', 'sqllesson', 'sqlhome'].includes(kind) ? 'Нажми &laquo;Выполнить&raquo; (Ctrl+Enter): результат запроса появится здесь' : 'Нажми &laquo;Запустить&raquo; (Ctrl+Enter)'}</div>`;
  $('#tab-judge').innerHTML = `<div class="placeholder">Нажми &laquo;${kind === 'ex' ? 'Проверить тестами' : 'Отправить'}&raquo;, чтобы проверить решение на всех тестах</div>`;
}

// ---------------------------------------------------------------- Главная

async function openHome() {
  state.view = { type: 'home', id: null, codeMode: 'program' };
  setPanel('sandbox');
  $('#crumb').textContent = '';
  const draft = (await api('/draft/sandbox')).code;
  setEditorModel('sandbox', draft ?? DEFAULT_SANDBOX, DEFAULT_SANDBOX);
  const last = localStorage.getItem('sl:last');
  const firstUnsolved = state.order.find(o => o.type === 'problem' && !findCourseProblem(o.id)?.status);
  const cards = state.course.modules.map((m, i) => {
    const solved = m.problems.filter(p => p.status === 'solved').length;
    const pct = m.problems.length ? Math.round(100 * solved / m.problems.length) : 0;
    const first = m.lessons[0] ? '#/lesson/' + m.lessons[0].id : m.problems[0] ? '#/problem/' + m.problems[0].id : '#/';
    return `<div class="welcome-card" data-href="${first}">
      <div class="n">Модуль ${i + 1}</div><div class="tt">${esc(m.title)}</div>
      <div class="muted" style="font-size:13px;margin-bottom:8px">${esc(m.description || '')}</div>
      <div class="mini-bar"><div style="width:${pct}%"></div></div>
      <div class="muted" style="font-size:12px;margin-top:4px">${m.lessons.length} уроков, ${solved}/${m.problems.length} задач</div></div>`;
  }).join('');
  const c = state.course;
  $('#content').innerHTML = `
    <h1>Привет! Это твой тренажер по C#</h1>
    <p>Пять разделов (переключатель вверху):</p>
    <ul>
      <li><b>Обучение</b>: уроки с теорией, видео и задачами на ввод и вывод, как на e-olymp. В уроках отмечено, какие задачи LeetCode тебе уже по силам.</li>
      <li><b>Задачи</b>: ${c.tasks.total} задач в формате LeetCode (пишешь метод в <code>class Solution</code>), у каждой ссылка на оригинал.</li>
      <li><b>Exercism</b>: ${c.exercism.total} задач из Exercism с юнит-тестами.</li>
      <li><b>SQL</b>: уроки и ${state.sql.total} задач на учебной базе склада, в конце ADO.NET и EF Core.</li>
      <li><b>Проект</b>: свой Web API для склада, ${state.project.total} шагов с проверкой.</li>
    </ul>
    <p><kbd>Ctrl</kbd>+<kbd>Enter</kbd> запустить &nbsp; <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Enter</kbd> отправить &nbsp; <kbd>Tab</kbd> сниппеты &nbsp; <kbd>Ctrl</kbd>+<kbd>Space</kbd> подсказки</p>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      ${last && last !== '#/' && last !== '' ? `<button class="submit" onclick="location.hash='${esc(last)}'">Продолжить с места, где остановился</button>` : ''}
      ${state.order[0] ? `<button class="run" onclick="location.hash='#/${state.order[0].type}/${state.order[0].id}'">Начать с первого урока</button>` : ''}
      ${firstUnsolved ? `<button onclick="location.hash='#/problem/${firstUnsolved.id}'">Первая нерешенная задача</button>` : ''}
      <button onclick="location.hash='#/leetcode'">&#128506; Карта LeetCode (${c.leetcode.solved}/${c.leetcode.total})</button>
    </div>
    <div class="welcome-grid">${cards}</div>
    <p class="muted" style="margin-top:24px">Справа сейчас песочница: пиши любой код и запускай.</p>`;
  $$('.welcome-card').forEach(card => card.onclick = () => location.hash = card.dataset.href);
}

const DEFAULT_SANDBOX = `// Песочница: пиши любой код и жми Ctrl+Enter
Console.WriteLine("Привет, C#!");
`;

async function openSandbox() {
  state.view = { type: 'sandbox', id: 'sandbox', codeMode: 'program' };
  setPanel('sandbox');
  $('#crumb').textContent = 'Песочница';
  const draft = (await api('/draft/sandbox')).code;
  setEditorModel('sandbox', draft ?? DEFAULT_SANDBOX, DEFAULT_SANDBOX);
  $('#content').innerHTML = `<h1>Песочница</h1>
    <p>Свободный режим: проверяй идеи, экспериментируй с примерами из уроков. Код сохраняется автоматически.</p>
    <p>Входные данные пиши в поле <b>Ввод</b> внизу: каждая строка будет прочитана очередным <code>Console.ReadLine()</code>.</p>
    <h2>Полезно попробовать</h2>
    <ul>
      <li>Наведи мышь на любое слово в коде: увидишь тип и описание.</li>
      <li>Напиши <code>Math.</code> и посмотри, что есть в классе.</li>
      <li>Набери <code>for</code> и нажми <kbd>Tab</kbd>: <kbd>Tab</kbd> дальше переключает поля сниппета.</li>
      <li><kbd>F2</kbd> переименовать везде, <kbd>Alt</kbd>+<kbd>&uarr;/&darr;</kbd> двигать строку, <kbd>Ctrl</kbd>+<kbd>/</kbd> закомментировать.</li>
    </ul>`;
}

function findCourseProblem(id) {
  for (const m of state.course.modules) for (const p of m.problems) if (p.id === id) return p;
  return null;
}

function findLessonMeta(id) {
  for (const m of [...state.course.modules, ...(state.sql?.modules || [])]) for (const l of m.lessons) if (l.id === id) return l;
  return null;
}

function moduleTitle(mid) {
  const i = state.course.modules.findIndex(m => m.id === mid);
  return i < 0 ? mid : `Модуль ${i + 1} «${state.course.modules[i].title}»`;
}

function navRowHtml(id) {
  const list = state.order.some(o => o.id === id) ? state.order : (state.sqlOrder || []);
  const i = list.findIndex(o => o.id === id);
  const prev = list[i - 1], next = list[i + 1];
  const a = (o, label) => o ? `<button onclick="location.hash='#/${o.type}/${o.id}'">${label}</button>` : '<span></span>';
  return `<div class="nav-row">${a(prev, '&larr; ' + esc(prev?.title ?? ''))}${a(next, esc(next?.title ?? '') + ' &rarr;')}</div>`;
}

function setNavRowHtml(list, id, kind) {
  const i = list.findIndex(p => p.id === id);
  const prev = list[i - 1], next = list[i + 1];
  const a = (o, label) => o ? `<button onclick="location.hash='#/${kind}/${o.id}'">${label}</button>` : '<span></span>';
  return `<div class="nav-row">${a(prev, '&larr; ' + esc(prev?.title ?? ''))}${a(next, esc(next?.title ?? '') + ' &rarr;')}</div>`;
}

// ---------------------------------------------------------------- Урок

async function openLesson(id, sql = false) {
  const l = await api('/lesson/' + id);
  // уроки ADO.NET и EF Core: код на C#, который работает со свежей копией учебной базы
  const cs = sql && l.lang === 'csharp';
  state.view = { type: 'lesson', id, data: l, codeMode: cs ? 'dataprogram' : sql ? 'sql' : 'program', sql };
  setPanel(cs ? 'lesson' : sql ? 'sqllesson' : 'lesson');
  const mod = (sql ? state.sql.modules : state.course.modules).find(m => m.id === l.module);
  $('#crumb').textContent = (sql ? 'SQL / ' : '') + (mod ? mod.title + ' / ' : '') + l.title;
  const sqlEditor = sql && !cs;
  const starter = l.starter || firstCodeBlock(l.md, sqlEditor ? 'sql' : 'csharp') || (sqlEditor ? DEFAULT_SQL : DEFAULT_SANDBOX);
  setEditorModel('l:' + id, l.draft ?? starter, starter, sqlEditor ? 'query.sql' : 'Program.cs', sqlEditor ? 'sql' : 'csharp');
  if (cs) $('#stdin').placeholder = 'Программа работает со свежей копией учебной базы: строка подключения в переменной окружения SL_DB';

  const links = (l.links || []).length ? `<div class="box"><h3>Почитать подробнее</h3><ul class="links">${l.links.map(x => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a></li>`).join('')}</ul></div>` : '';
  const lcBlock = (l.leetcode || []).length ? `<div class="box lc-box"><h3>&#128275; Теперь тебе по силам на LeetCode</h3>
      <p class="muted">Эти задачи решаются тем, что ты узнал в уроке. Решай на LeetCode и отмечай галочкой.</p>
      ${LC_HOWTO}
      ${l.leetcode.map(lcRowHtml).join('')}</div>` : '';
  $('#content').innerHTML = `<h1>${esc(l.title)}</h1>
    <div class="meta"><span>&#128214; Урок</span><span>Код из примеров открывается в редакторе кнопкой &laquo;В редактор&raquo;</span></div>
    <div class="md">${renderLessonMd(l.md, l.leetcode || [])}</div>
    ${lcBlock}
    ${links}
    ${navRowHtml(id)}`;
  decorateCode($('#content'));
  bindLcChecks($('#content'));
  checkVideos($('#content'));
  if (!findLessonMeta(id)?.read) {
    api(`/lesson/${id}/read`, {}).then(async () => { await refreshSummaries(); markActiveItem(); });
  }
}

const LC_HOWTO = `<details class="lc-howto"><summary>Как сдавать на LeetCode, если методы еще не проходили?</summary>
  <p>На LeetCode пишешь не всю программу, а только <b>тело метода</b> в готовом классе <code>Solution</code>.
  Входные данные приходят в параметры метода, а ответ нужно вернуть через <code>return</code> вместо <code>Console.WriteLine</code>:</p>
  <pre><code class="language-csharp">public class Solution {
    public int Sum(int num1, int num2) {
        return num1 + num2;   // вместо чтения ввода и вывода
    }
}</code></pre>
  <p>Подробно методы разбираются в модуле 7, а потренироваться в таком формате можно в разделе <a href="#/tasks">Задачи</a>.</p></details>`;

function lcRowHtml(x) {
  return `<div class="lc-row">
    <a href="${esc(x.url)}" target="_blank" rel="noopener"><b>#${x.num}</b> ${esc(x.title)} &#8599;</a>
    <span class="lc-diff ${esc(x.difficulty)}">${esc(x.difficulty)}</span>
    <label class="lc-check"><input type="checkbox" data-lc="${x.num}" ${x.solved ? 'checked' : ''}> решил на LeetCode</label></div>`;
}

function bindLcChecks(root) {
  $$('input[data-lc]', root).forEach(cb => cb.onchange = async () => {
    const num = +cb.dataset.lc;
    await api(`/leetcode/${num}`, { solved: cb.checked });
    $$(`input[data-lc="${num}"]`).forEach(x => x.checked = cb.checked);
    await refreshSummaries();
    markActiveItem();
    if (cb.checked) toast('Отмечено на карте LeetCode');
  });
}

function firstCodeBlock(md, lang = 'csharp') {
  const m = new RegExp('```' + lang + '\\n([\\s\\S]*?)```').exec(md || '');
  return m ? m[1] : null;
}

function renderMd(md) {
  return marked.parse(md || '', { gfm: true, breaks: false });
}

/**
 * Урок: [[lc:217]] становится меткой задачи LeetCode,
 * [[video:ID|Название|Автор|4:32]] становится встроенным плеером YouTube.
 */
function renderLessonMd(md, leetcode) {
  const byNum = new Map(leetcode.map(x => [x.num, x]));
  const prepared = (md || '')
    // подряд идущие метки собираем в один блок
    .replace(/^\[\[lc:\d+\]\](?:\s*\n\s*\[\[lc:\d+\]\])*\s*$/gm, block => {
      const items = [...block.matchAll(/\[\[lc:(\d+)\]\]/g)].map(m => byNum.get(+m[1])).filter(Boolean);
      if (!items.length) return '';
      return `\n<div class="lc-marker"><div class="lc-marker-title">&#128275; Теперь по силам на LeetCode:</div>${items.map(lcRowHtml).join('')}</div>\n`;
    })
    .replace(/^\[\[video:([\w-]{6,20})\|([^|\]]*)\|([^|\]]*)\|([^|\]]*)\]\]\s*$/gm, (_, id, title, author, dur) => videoHtml(id, title, author, dur));
  return renderMd(prepared);
}

function videoHtml(id, title, author, dur) {
  const params = 'cc_load_policy=1&cc_lang_pref=ru&hl=ru&rel=0&modestbranding=1';
  return `\n<div class="video" data-video="${id}">
  <div class="video-head">&#9654; <b>${esc(title)}</b> <span class="muted">${esc(author)}${dur ? ' &middot; ' + esc(dur) : ''}</span>
    <a href="https://www.youtube.com/watch?v=${id}" target="_blank" rel="noopener">открыть на YouTube &#8599;</a></div>
  ${navigator.onLine
    ? `<div class="video-frame"><iframe src="https://www.youtube-nocookie.com/embed/${id}?${params}" title="${esc(title)}" loading="lazy"
        referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
        allowfullscreen></iframe></div>`
    : `<div class="placeholder">Нет интернета: видео откроется, когда появится связь.</div>`}
</div>\n`;
}

/** Если ролик удален или автор запретил встраивание, вместо пустого плеера показываем ссылку. */
async function checkVideos(root) {
  const boxes = $$('.video[data-video]', root);
  if (!boxes.length || !navigator.onLine) return;
  let st;
  try { st = await api('/videos/status?ids=' + boxes.map(b => b.dataset.video).join(',')); } catch { return; }
  for (const b of boxes) {
    const s = st[b.dataset.video];
    if (s !== 'noembed' && s !== 'missing') continue;
    const frame = $('.video-frame', b);
    if (frame) frame.outerHTML = `<div class="placeholder" style="padding:10px 12px">${s === 'missing'
      ? 'Ролик больше недоступен на YouTube.'
      : 'Автор запретил показ этого ролика на других сайтах: открой его на YouTube по ссылке выше.'}</div>`;
  }
}

// Подсветка кода в теории тем же движком, что и редактор + кнопка "В редактор"
function decorateCode(root, withButton = true) {
  $$('pre > code', root).forEach(code => {
    const lang = (code.className.match(/language-(\w+)/) || [])[1];
    const pre = code.parentElement;
    const text = code.textContent.replace(/\n$/, '');
    if (lang === 'csharp' || lang === 'cs' || lang === 'sql') {
      monaco.editor.colorize(text, lang === 'sql' ? 'sql' : 'csharp', { tabSize: 4 }).then(html => { code.innerHTML = html; });
      if (withButton && !pre.classList.contains('no-btn')) {
        const b = document.createElement('button');
        b.className = 'to-editor';
        b.textContent = 'В редактор';
        b.onclick = () => { replaceEditorText(text); toast('Пример в редакторе. Ctrl+Z вернет прошлый код'); };
        pre.appendChild(b);
      }
    }
  });
}

// ---------------------------------------------------------------- Карта LeetCode

async function openLeetcodeMap() {
  const data = await api('/leetcode');
  state.view = { type: 'leetcode', id: 'leetcode', codeMode: 'program' };
  setPanel('sandbox');
  $('#crumb').textContent = 'Карта LeetCode';
  const draft = (await api('/draft/sandbox')).code;
  setEditorModel('sandbox', draft ?? DEFAULT_SANDBOX, DEFAULT_SANDBOX);
  let total = 0, open = 0, solved = 0;
  const html = data.modules.map(m => `
    <h2>${esc(m.title)}</h2>
    ${m.lessons.map(l => {
      return l.items.map(x => {
        total++;
        if (x.solved) solved++;
        if (l.read) open++;
        const st = x.solved ? 'solved' : l.read ? 'open' : 'locked';
        const label = { solved: '&#10003; решено', open: '&#128275; открыто', locked: '&#128274; после урока' }[st];
        return `<div class="lc-map-row ${st}">
          <span class="lc-state">${label}</span>
          <div class="lc-main"><a href="${esc(x.url)}" target="_blank" rel="noopener"><b>#${x.num}</b> ${esc(x.title)} &#8599;</a>
            <div class="lc-lesson">урок: <a href="#/lesson/${l.id}">${esc(l.title)}</a></div></div>
          <span class="lc-diff ${esc(x.difficulty)}">${esc(x.difficulty)}</span>
          <label class="lc-check"><input type="checkbox" data-lc="${x.num}" ${x.solved ? 'checked' : ''}> решил</label></div>`;
      }).join('');
    }).join('')}`).join('');
  $('#content').innerHTML = `<h1>&#128506; Карта LeetCode</h1>
    <p>Задачи LeetCode уровня Easy, которые решаются тем, что есть в уроках. Задача <b>открывается</b>, когда ты прочитал урок,
    а <b>решенной</b> становится, когда ты сдал ее на LeetCode и поставил галочку (синхронизации с аккаунтом нет: правила LeetCode ее запрещают).</p>
    ${LC_HOWTO}
    <div class="lc-stats"><span>&#10003; Решено: <b>${solved}</b></span><span>&#128275; Открыто: <b>${open}</b></span><span>Всего: <b>${total}</b></span></div>
    <div class="mini-bar" style="margin:6px 0 10px"><div style="width:${total ? 100 * solved / total : 0}%"></div></div>
    ${html}`;
  decorateCode($('#content'), false);
  bindLcChecks($('#content'));
}

// ---------------------------------------------------------------- Каталог задач

async function openTaskCatalog() {
  state.view = { type: 'tasks', id: 'tasks', codeMode: 'program' };
  setPanel('sandbox');
  $('#crumb').textContent = 'Задачи';
  const draft = (await api('/draft/sandbox')).code;
  setEditorModel('sandbox', draft ?? DEFAULT_SANDBOX, DEFAULT_SANDBOX);
  const t = state.tasks;
  const f = state.filter;
  $('#content').innerHTML = `<h1>${esc(t.title || 'Задачи')}</h1>
    <div class="md">${renderMd(t.intro || '')}</div>
    <div class="filters">
      <input id="fQ" type="search" placeholder="Поиск: название или номер" value="${esc(f.q)}">
      <select id="fTopic"><option value="">Все темы</option>${t.topics.map(x => `<option value="${x.id}">${esc(x.title)}</option>`).join('')}</select>
      <select id="fDiff"><option value="">Любая сложность</option><option value="1">Easy</option><option value="2">Medium</option></select>
      <select id="fStatus"><option value="">Любой статус</option><option value="none">Не начато</option><option value="attempted">Есть попытки</option><option value="solved">Решено</option></select>
    </div>
    <div id="taskTable"></div>`;
  $('#fTopic').value = f.topic; $('#fDiff').value = f.diff; $('#fStatus').value = f.status;
  const upd = () => {
    Object.assign(state.filter, { q: $('#fQ').value, topic: $('#fTopic').value, diff: $('#fDiff').value, status: $('#fStatus').value });
    renderTaskTable();
    renderSidebar();
  };
  ['#fQ', '#fTopic', '#fDiff', '#fStatus'].forEach(id => $(id).addEventListener(id === '#fQ' ? 'input' : 'change', upd));
  renderTaskTable();
}

function renderTaskTable() {
  const box = $('#taskTable');
  if (!box) return;
  const t = state.tasks;
  const list = filteredProblems(t);
  const topicOf = id => t.topics.find(x => x.id === id);
  box.innerHTML = list.length ? `<table class="catalog">
    <tr><th></th><th>Задача</th><th>Тема</th><th>Сложность</th><th>LeetCode</th></tr>
    ${list.map(p => {
      const topic = topicOf(p.topic);
      const warn = topic && !topic.lessonsDone ? `<span class="rec" title="Рекомендуется сначала пройти: ${esc(topic.lessons.map(moduleTitle).join(', '))}">урок</span>` : '';
      return `<tr data-href="#/task/${p.id}">
        <td class="st ${p.status ? 'st-' + p.status : ''}">${statusMark(p) || '&nbsp;'}</td>
        <td><a href="#/task/${p.id}">${esc(p.title)}</a></td>
        <td>${esc(topic?.title || '')} ${warn}</td>
        <td><span class="lc-diff ${DIFF[p.difficulty]}">${DIFF[p.difficulty]}</span></td>
        <td>${p.leetcode ? `<a href="${esc(p.leetcode.url)}" target="_blank" rel="noopener" title="${esc(p.leetcode.title)}">#${p.leetcode.num} &#8599;</a>` : ''}</td></tr>`;
    }).join('')}</table>` : '<p class="placeholder">Ничего не найдено. Сбрось фильтры.</p>';
  $$('tr[data-href]', box).forEach(tr => tr.onclick = e => { if (e.target.tagName !== 'A') location.hash = tr.dataset.href; });
}

// ---------------------------------------------------------------- Exercism

async function openExercismHome() {
  state.view = { type: 'exercism', id: 'exercism', codeMode: 'program' };
  setPanel('sandbox');
  $('#crumb').textContent = 'Exercism';
  const draft = (await api('/draft/sandbox')).code;
  setEditorModel('sandbox', draft ?? DEFAULT_SANDBOX, DEFAULT_SANDBOX);
  const x = state.exercism;
  const groups = groupByModule(x, x.problems).filter(g => g.items.length);
  $('#content').innerHTML = `<h1>${esc(x.title || 'Exercism')}</h1>
    <div class="md">${renderMd(x.intro || '')}</div>
    ${groups.map(g => `<h2>${esc(g.title)}</h2><ul>${g.items.map(p =>
      `<li><a href="#/ex/${p.id}">${esc(p.title)}</a> <span class="st ${p.status ? 'st-' + p.status : ''}">${statusMark(p)}</span></li>`).join('')}</ul>`).join('')}`;
}

// ---------------------------------------------------------------- Задача (любого типа)

async function openProblem(id, type) {
  const p = await api('/problem/' + id);
  const codeModeOf = { program: 'program', function: 'function', design: 'function', xunit: 'xunit', sql: 'sql' };
  state.view = { type, id, data: p, hintsShown: 0, codeMode: p.mode === 'data' ? 'data' : codeModeOf[p.kind] || 'program', sql: p.kind === 'sql' };
  // задачи курса с юнит-тестами ведут себя как Exercism: ввода нет, проверка тестами
  setPanel(p.kind === 'xunit' ? 'ex' : type);
  if (type === 'sql') {
    const mod = state.sql.modules.find(m => m.id === p.module);
    $('#crumb').textContent = 'SQL / ' + (mod ? mod.title + ' / ' : '') + p.title;
  } else if (type === 'problem') {
    const mod = state.course.modules.find(m => m.id === p.module);
    $('#crumb').textContent = (mod ? mod.title + ' / ' : '') + p.title;
  } else if (type === 'task') {
    const topic = state.tasks.topics.find(t => t.id === p.topic);
    $('#crumb').textContent = 'Задачи / ' + (topic ? topic.title + ' / ' : '') + p.title;
  } else {
    $('#crumb').textContent = 'Exercism / ' + p.title;
  }
  const starter = p.starter ?? '';
  setEditorModel('p:' + id, p.draft ?? starter, starter,
    p.kind === 'sql' ? 'query.sql' : (p.kind || 'program') === 'program' ? 'Program.cs' : 'Solution.cs', p.kind === 'sql' ? 'sql' : 'csharp');
  if (type === 'task') $('#stdin').value = (p.samples || []).map(s => s.raw).join('\n');
  else if (type === 'problem' && p.kind !== 'xunit') $('#stdin').value = p.samples?.[0]?.input ?? '';
  renderProblem();
}

function samplesHtml(p, type) {
  if (!p.samples?.length) return '';
  if (type === 'task') {
    return `<h2>Примеры</h2>${p.samples.map((s, i) => `
      <div class="example"><div class="example-title">Пример ${i + 1}</div>
        <pre class="plain"><b>Ввод:</b> ${esc(s.input).replace(/\n/g, ', ')}\n<b>Вывод:</b> ${esc(s.output)}</pre></div>`).join('')}
      <div class="sample-actions"><button id="btnSamplesToInput">&darr; Примеры в Тесткейсы</button></div>`;
  }
  const rows = p.samples.map((s, i) => `
    <tr><td><pre><code>${esc(s.input)}</code></pre>
      <div class="sample-actions"><button data-sample="${i}">&darr; во Ввод</button></div></td>
      <td><pre><code>${esc(s.output)}</code></pre></td></tr>`).join('');
  return `<h2>Примеры</h2><table class="samples"><tr><th>Ввод</th><th>Вывод</th></tr>${rows}</table>`;
}

function renderProblem() {
  const v = state.view, p = v.data, type = v.type;
  const statusTag = p.status === 'solved' ? '<span class="tag solved">&#10003; Решено</span>' :
    p.status === 'attempted' ? `<span class="tag attempted">Попыток: ${p.attempts}, лучший результат ${p.bestScore}%</span>` : '';
  const canSolution = p.status === 'solved' || p.attempts >= 3;
  const hist = (p.history || []).length ? `<div class="box"><h3>Мои попытки</h3><table class="history">${p.history.map((h, i) =>
    `<tr><td>${new Date(h.at).toLocaleString('ru-RU')}</td><td><b class="${h.verdict === 'AC' ? 'st-solved' : 'st-attempted'}">${verdictName(h.verdict)}</b></td><td>${h.score}%</td>
      <td><button class="link" data-attempt="${i}">открыть код</button></td></tr>`).join('')}</table></div>` : '';

  let meta, extra = '', after = '';
  if (type === 'task') {
    const topic = state.tasks.topics.find(t => t.id === p.topic);
    const lc = p.leetcode;
    meta = `<span class="lc-diff ${DIFF[p.difficulty]}">${DIFF[p.difficulty]}</span>
      ${topic ? `<span>${esc(topic.title)}</span>` : ''}
      ${lc ? `<a href="${esc(lc.url)}" target="_blank" rel="noopener">Похожа на LeetCode #${lc.num} ${esc(lc.title)} &#8599;</a>` : ''}
      ${statusTag}`;
    if (topic && !topic.lessonsDone)
      extra = `<div class="note">Рекомендуется сначала пройти: ${topic.lessons.map(mid => esc(moduleTitle(mid))).join(', ')}. Решать можно и сейчас.</div>`;
    if (topic?.intro && state.tasks.problems.find(x => x.topic === p.topic)?.id === p.id)
      extra += `<details class="box" open><summary><b>Вводная к теме «${esc(topic.title)}»</b></summary><div class="md">${renderMd(topic.intro)}</div></details>`;
    if (lc) after = `<div class="box lc-submit ${p.status === 'solved' ? 'hot' : ''}">
        <div><b>${p.status === 'solved' ? 'Решено! Теперь сдай оригинал на LeetCode' : 'Оригинал на LeetCode'}</b>
        <div class="muted">LeetCode проверит на своих тестах, в том числе на скорость.</div></div>
        <a class="btn ${p.status === 'solved' ? 'submit' : ''}" href="${esc(lc.url)}" target="_blank" rel="noopener">Сдать #${lc.num} на LeetCode &#8599;</a>
        <label class="lc-check"><input type="checkbox" data-lc="${lc.num}" ${state.course.leetcodeSolvedSet?.has(lc.num) ? 'checked' : ''}> сдал</label></div>`;
  } else if (type === 'ex') {
    meta = `<span>Exercism</span><span>Тестов: ${p.testCount}</span>
      ${p.sourceUrl ? `<a href="${esc(p.sourceUrl)}" target="_blank" rel="noopener">Оригинал на Exercism (англ.) &#8599;</a>` : ''}${statusTag}`;
    after = `<details class="box"><summary><b>Тесты</b> <span class="muted">(только чтение: по ним проверяется решение)</span></summary>
        <pre class="no-btn"><code class="language-csharp">${esc(p.testsSource || '')}</code></pre></details>
      <p class="muted license">Задача из <a href="https://github.com/exercism/csharp" target="_blank" rel="noopener">exercism/csharp</a>, лицензия MIT. Условие переведено на русский.</p>`;
  } else if (type === 'sql' && p.kind === 'xunit') {
    meta = `<span class="diff">${'&#9733;'.repeat(p.difficulty || 1)}</span><span>Тестов: ${p.testCount}</span>
      <span>Проверка юнит-тестами на свежей копии базы</span>${statusTag}`;
    after = `<details class="box"><summary><b>Тесты</b> <span class="muted">(только чтение: по ним проверяется решение)</span></summary>
        <pre class="no-btn"><code class="language-csharp">${esc(p.testsSource || '')}</code></pre></details>
      <details class="box"><summary><b>Схема базы</b> <span class="muted">(таблицы и столбцы)</span></summary>${sqlTablesHtml()}</details>`;
  } else if (type === 'sql') {
    meta = `<span class="diff">${'&#9733;'.repeat(p.difficulty || 1)}</span><span>Тестов: ${p.testCount}</span>
      <span>${p.ordered ? 'Порядок строк важен' : 'Порядок строк не важен'}</span>${statusTag}`;
    after = `<details class="box"><summary><b>Схема базы</b> <span class="muted">(таблицы и столбцы)</span></summary>${sqlTablesHtml()}</details>`;
  } else {
    meta = `<span class="diff">${'&#9733;'.repeat(p.difficulty || 1)}</span>
      <span>Лимит времени: ${(p.timeLimitMs / 1000).toFixed(1)} с</span><span>Тестов: ${p.testCount}</span>
      ${p.kind === 'xunit' ? '<span>Проверка юнит-тестами</span>' : ''}${statusTag}`;
    if (p.kind === 'xunit') after = `<details class="box"><summary><b>Тесты</b> <span class="muted">(только чтение: по ним проверяется решение)</span></summary>
        <pre class="no-btn"><code class="language-csharp">${esc(p.testsSource || '')}</code></pre></details>`;
  }

  const navRow = type === 'problem' || type === 'sql' ? navRowHtml(p.id)
    : type === 'task' ? setNavRowHtml(state.tasks.problems, p.id, 'task')
    : setNavRowHtml(groupByModule(state.exercism, state.exercism.problems).flatMap(g => g.items), p.id, 'ex');

  $('#content').innerHTML = `<h1>${esc(p.title)}</h1>
    <div class="meta">${meta}</div>
    ${extra}
    <div class="md">${renderMd(p.statement)}</div>
    ${p.inputFormat ? `<h2>Входные данные</h2><div class="md">${renderMd(p.inputFormat)}</div>` : ''}
    ${p.outputFormat ? `<h2>Выходные данные</h2><div class="md">${renderMd(p.outputFormat)}</div>` : ''}
    ${samplesHtml(p, type)}
    ${p.constraints ? `<h2>Ограничения</h2><div class="md">${renderMd(p.constraints)}</div>` : ''}
    ${p.notes ? `<h2>Пояснение</h2><div class="md">${renderMd(p.notes)}</div>` : ''}
    <div class="box">
      <div id="hints"></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        ${p.hintCount ? `<button id="btnHint">Подсказка (${v.hintsShown + 1} из ${p.hintCount})</button>` : ''}
        <button id="btnSolution" ${canSolution ? '' : 'disabled'} title="${canSolution ? '' : 'Станет доступно после решения или 3 попыток'}">Показать решение</button>
      </div>
      <div id="solutionBox"></div>
    </div>
    ${after}
    ${hist}
    ${navRow}`;
  decorateCode($('#content'));
  bindLcChecks($('#content'));

  $$('[data-sample]').forEach(b => b.onclick = () => { $('#stdin').value = p.samples[+b.dataset.sample].input; toast('Пример скопирован во Ввод'); });
  const bs = $('#btnSamplesToInput');
  if (bs) bs.onclick = () => { $('#stdin').value = p.samples.map(s => s.raw).join('\n'); toast('Примеры скопированы в Тесткейсы'); };
  $$('[data-attempt]').forEach(b => b.onclick = async () => {
    const r = await api(`/problem/${p.id}/attempt/${b.dataset.attempt}`);
    replaceEditorText(r.code); toast('Код попытки в редакторе. Ctrl+Z вернет текущий');
  });
  const bh = $('#btnHint');
  if (bh) bh.onclick = showNextHint;
  $('#btnSolution').onclick = showSolution;
}

async function showNextHint() {
  const v = state.view, p = v.data;
  if (v.hintsShown >= p.hintCount) return;
  const r = await api(`/problem/${p.id}/hint/${v.hintsShown}`);
  v.hintsShown++;
  const div = document.createElement('div');
  div.className = 'hint';
  div.innerHTML = `<b>Подсказка ${v.hintsShown}.</b> ` + renderMd(r.hint);
  $('#hints').appendChild(div);
  decorateCode(div);
  const bh = $('#btnHint');
  if (v.hintsShown >= p.hintCount) bh.remove();
  else bh.textContent = `Подсказка (${v.hintsShown + 1} из ${p.hintCount})`;
}

async function showSolution() {
  const p = state.view.data;
  if (p.status !== 'solved' && !confirm('Точно показать решение? Лучше сначала попробовать подсказки.')) return;
  const r = await api(`/problem/${p.id}/solution`);
  $('#solutionBox').innerHTML = `<h3>Эталонное решение</h3><pre><code class="language-${p.kind === 'sql' ? 'sql' : 'csharp'}">${esc(r.solution)}</code></pre>
    <p class="muted">Сравни со своим: что сделано иначе и почему? Попробуй потом написать его по памяти.</p>`;
  decorateCode($('#solutionBox'));
}

// ===================================================================== Раздел "Проект"
// Код ученик пишет в своей IDE, поэтому справа не редактор, а результаты проверки его API.

async function openProjectHome() {
  leaveEditor();
  state.project = await api('/project');
  const p = state.project;
  state.view = { type: 'project', id: 'project' };
  setPanel('project');
  $('#crumb').textContent = p.title;
  const next = p.steps.find(s => s.status !== 'solved');
  $('#content').innerHTML = `<h1>${esc(p.title)}</h1>
    <div class="md">${renderMd(p.intro)}</div>
    ${next ? `<p><a class="btn submit" href="#/project-step/${next.id}">${p.solved ? 'Продолжить' : 'Начать'}: шаг ${next.num}. ${esc(next.title)}</a></p>`
      : '<div class="lc-marker"><b>Все шаги пройдены.</b> Проект готов, его можно добавлять в резюме.</div>'}
    <div class="box"><h3>Мой API</h3>
      <div class="proj-field"><label for="projUrl">Адрес API</label>
        <input id="projUrl" type="text" placeholder="${esc(p.defaultUrl)}" value="${esc(p.apiUrl)}"></div>
      <div class="proj-field"><label for="projRepo">Репозиторий на GitHub</label>
        <input id="projRepo" type="text" placeholder="https://github.com/имя/warehouse" value="${esc(p.repo || '')}"></div>
      <div class="proj-actions"><button id="btnProjSave">Сохранить</button>
        ${p.repo ? `<a href="${esc(p.repo)}" target="_blank" rel="noopener">открыть репозиторий &#8599;</a>` : ''}
        <span class="muted" id="projSaveMsg"></span></div></div>
    <div class="box"><h3>База Warehouse</h3>
      <p>Постоянная база с теми же таблицами и данными, что в разделе <a href="#/sql">SQL</a>. Нужна с шага 3.</p>
      <div class="proj-actions" id="projDb"><span class="muted">Проверяю сервер...</span></div></div>
    <h2>Шаги</h2>
    <table class="catalog">${p.steps.map(s => `<tr data-href="#/project-step/${s.id}">
      <td class="st st-${s.status || ''}">${s.status === 'solved' ? '&#10003;' : s.num}</td>
      <td><b>${esc(s.title)}</b><br><span class="muted">${esc(s.summary)}</span></td></tr>`).join('')}</table>`;
  $$('tr[data-href]', $('#content')).forEach(r => r.onclick = () => location.hash = r.dataset.href);
  $('#btnProjSave').onclick = async () => {
    const r = await api('/project/settings', { apiUrl: $('#projUrl').value, repo: $('#projRepo').value });
    if (r.error) { $('#projSaveMsg').innerHTML = `<span class="proj-err">${esc(r.error)}</span>`; return; }
    toast('Сохранено');
    await openProjectHome();
  };
  $('#projPanel').innerHTML = '<div class="placeholder">Открой шаг: здесь будет кнопка проверки и ее результаты.</div>';
  refreshProjectStatus();
}

/** Состояние API и базы. Отдельным запросом: LocalDB может просыпаться несколько секунд. */
async function refreshProjectStatus() {
  let s;
  try { s = await api('/project/status'); } catch { return; }
  const chip = $('#projApi');
  if (chip) chip.innerHTML = s.api.up
    ? `<span class="tag solved">API отвечает</span> <span class="muted">${esc(s.api.url)}</span>`
    : `<span class="tag attempted">API не запущен</span> <span class="muted">${esc(s.api.error || s.api.url)}</span>`;
  const box = $('#projDb');
  if (!box) return;
  if (s.db.error) box.innerHTML = `<span class="proj-err">${esc(s.db.error)}</span>`;
  else if (!s.db.exists) box.innerHTML = `<button class="run" id="btnDbCreate">Создать базу</button> <span class="muted">сервер ${esc(s.db.server)}</span>`;
  else if (!s.db.ours) box.innerHTML = `<span class="proj-err">На сервере ${esc(s.db.server)} уже есть база Warehouse, но ее создал не SharpLearn. Переименуй ее, чтобы не потерять свои данные, и обнови страницу.</span>`;
  else box.innerHTML = `<span class="tag solved">База создана</span> <span class="muted">сервер ${esc(s.db.server)}</span> <button id="btnDbReset">Сбросить к начальным данным</button>`;
  const act = async (btn, action, done) => {
    btn.disabled = true;
    btn.textContent = 'Подожди...';
    const r = await api('/project/db', { action });
    if (r.error) showModal(`<h2>Не получилось</h2><p>${esc(r.error)}</p>`);
    else done();
    refreshProjectStatus();
  };
  const create = $('#btnDbCreate'), reset = $('#btnDbReset');
  if (create) create.onclick = () => act(create, 'create', () => toast('База Warehouse создана'));
  if (reset) reset.onclick = () => {
    if (!confirm('Удалить базу Warehouse и создать заново? Все, что ты в нее записал, пропадет.')) return;
    act(reset, 'reset', () => showModal(`<h2>База сброшена</h2><p>Данные вернулись к начальным.</p>
      <p>Если ты уже прошел шаг "Миграции", вместе с базой пропали твои изменения схемы. Верни их командой:</p>
      <pre><code>dotnet ef database update --project Warehouse.Api</code></pre>`));
  };
}

async function openProjectStep(id) {
  leaveEditor();
  const s = await api('/project/step/' + id);
  state.view = { type: 'project-step', id, data: s };
  setPanel('project');
  $('#crumb').textContent = `${state.project.title} / Шаг ${s.num}`;
  $('#content').innerHTML = `<h1>Шаг ${s.num}. ${esc(s.title)}</h1>
    <div class="meta"><span id="projMark"></span></div>
    <div class="md">${renderLessonMd(s.md, [])}</div>
    <h2>Критерии готовности</h2>
    <ul class="proj-criteria">${s.criteria.map(c => `<li>${marked.parseInline(c)}</li>`).join('')}</ul>
    <h2>Подсказки</h2>
    <div id="projHints"></div>
    <button id="btnProjHint"></button>
    <h2>Решение</h2>
    <div id="projSolution"></div>
    ${s.links.length ? `<h2>Документация</h2><ul class="links">${s.links.map(l => `<li><a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.title)} &#8599;</a></li>`).join('')}</ul>` : ''}
    ${setNavRowHtml(state.project.steps, id, 'project-step')}`;
  decorateCode($('#content'), false);
  checkVideos($('#content'));
  renderProjectHints();
  renderProjectSolution();
  renderProjectMark();
  $('#btnProjHint').onclick = async () => {
    const r = await api(`/project/step/${id}/hint`, {});
    s.hints = r.hints;
    s.solutionOpen = r.solutionOpen;
    renderProjectHints();
    renderProjectSolution();
  };

  if (s.manual) {
    $('#projPanel').innerHTML = `<div class="proj-head"><button class="submit" id="btnProjDone"></button></div>
      <div class="placeholder">Этот шаг проверяешь ты сам: SharpLearn видит только ответы API, а не твой код. Сверься с критериями слева.</div>`;
    const b = $('#btnProjDone');
    const label = () => { b.innerHTML = s.status === 'solved' ? 'Снять отметку' : '&#10003; Шаг готов'; };
    label();
    b.onclick = async () => {
      const done = s.status !== 'solved';
      await api(`/project/step/${id}/done`, { done });
      s.status = done ? 'solved' : null;
      s.solutionOpen = done || s.hints.length >= s.hintCount;
      label();
      renderProjectMark();
      renderProjectSolution();
      refreshSummaries();
    };
    return;
  }
  $('#projPanel').innerHTML = `<div class="proj-head"><button class="submit" id="btnProjCheck">&#10003; Проверить шаг</button><span id="projApi"></span></div>
    <div id="projResult"><div class="placeholder">Запусти свой API и нажми &laquo;Проверить шаг&raquo;. Проверка повторит и все прошлые шаги.
      Свои тестовые товары и заказы она потом удалит.</div></div>`;
  $('#btnProjCheck').onclick = () => checkProjectStep(id);
  refreshProjectStatus();
}

function renderProjectMark() {
  const s = state.view.data;
  $('#projMark').innerHTML = (s.status === 'solved' ? '<span class="tag solved">Пройден</span>' : s.status ? '<span class="tag attempted">Есть попытки</span>' : '')
    + (s.attempts ? ` попыток: ${s.attempts}` : '');
}

function renderProjectHints() {
  const s = state.view.data, n = s.hints.length;
  $('#projHints').innerHTML = s.hints.map((h, i) => `<div class="hint"><b>Подсказка ${i + 1}.</b> ${renderMd(h)}</div>`).join('');
  decorateCode($('#projHints'), false);
  $('#btnProjHint').hidden = n >= s.hintCount;
  $('#btnProjHint').textContent = `Подсказка (${n + 1} из ${s.hintCount})`;
}

function renderProjectSolution() {
  const s = state.view.data, box = $('#projSolution');
  if (!s.solutionOpen) {
    box.innerHTML = `<p class="muted">Откроется ${s.solutionAfterHints ? 'после всех подсказок' : 'после первой неудачной проверки'}.</p>`;
    return;
  }
  if ($('#btnProjSolution')) return;
  box.innerHTML = '<button id="btnProjSolution">Показать решение и объяснение</button>';
  $('#btnProjSolution').onclick = async () => {
    if (s.status !== 'solved' && !confirm('Точно показать решение? Лучше сначала попробовать подсказки.')) return;
    const r = await api(`/project/step/${s.id}/solution`);
    box.innerHTML = renderMd(r.solution);
    decorateCode(box, false);
  };
}

async function checkProjectStep(id) {
  const btn = $('#btnProjCheck');
  btn.disabled = true;
  btn.innerHTML = '&#8987; Проверяю...';
  let r;
  try { r = await api(`/project/step/${id}/check`, {}); }
  catch (e) { r = { verdict: 'SE', message: 'SharpLearn не ответил: ' + e.message, checks: [] }; }
  if (r.verdict !== 'SE') refreshSummaries();
  if (state.view?.id !== id) return;   // ушел на другую страницу, пока шла проверка
  btn.disabled = false;
  btn.innerHTML = '&#10003; Проверить шаг';
  const s = state.view.data;
  if (r.verdict !== 'SE') {
    s.attempts++;
    s.status = r.verdict === 'AC' ? 'solved' : s.status || 'attempted';
    s.solutionOpen = s.solutionAfterHints ? s.status === 'solved' || s.hints.length >= s.hintCount : true;
    renderProjectMark();
    renderProjectSolution();
  }
  $('#projResult').innerHTML = projectResultHtml(r, s);
  refreshProjectStatus();
}

function projectResultHtml(r, step) {
  const groups = new Map();
  for (const c of r.checks) (groups.get(c.step) || groups.set(c.step, []).get(c.step)).push(c);
  const next = r.verdict === 'AC' && state.project.steps[step.num];
  const col = (label, text) => text ? `<div><span class="lbl">${label}</span><pre>${esc(text)}</pre></div>` : '';
  const row = c => {
    const head = `<span class="mark">${c.status === 'ok' ? '&#10003;' : c.status === 'fail' ? '&#10007;' : '&middot;'}</span> ${esc(c.name)}`;
    if (c.status === 'skip') return `<div class="proj-check skip">${head} <span class="muted">${esc(c.why)}</span></div>`;
    return `<details class="proj-check ${c.status}" ${c.status === 'fail' ? 'open' : ''}><summary>${head}</summary>
      ${c.why ? `<div class="proj-why">${esc(c.why)}</div>` : ''}
      ${col('Запрос', c.request)}${col('Ожидалось', c.expected)}${col('Пришло', c.actual)}</details>`;
  };
  return `<div class="verdict ${r.verdict === 'AC' ? 'AC celebrate' : 'bad'}">${esc(r.message)}</div>
    ${r.verdict === 'SE' ? '<p class="muted">Проверка не состоялась, попытка не засчитана.</p>' : ''}
    ${next ? `<p><a class="btn submit" href="#/project-step/${next.id}">Дальше: шаг ${next.num}. ${esc(next.title)}</a></p>` : ''}
    ${[...groups].sort((a, b) => b[0] - a[0]).map(([n, list]) => {
      const ok = list.filter(c => c.status === 'ok').length;
      const open = n === step.num || list.some(c => c.status === 'fail');
      return `<details class="proj-step" ${open ? 'open' : ''}><summary>Шаг ${n}. ${esc(state.project.steps[n - 1].title)}
        <span class="muted">${ok} из ${list.length}</span></summary>${list.map(row).join('')}</details>`;
    }).join('')}`;
}

/** Черновик сохраняется с задержкой: дописываем его, пока открыт прошлый экран. */
function leaveEditor() {
  if (saveTimer && currentKey()) saveDraftNow();
}

function renderProjectSidebar() {
  const p = state.project;
  $('#course').innerHTML = `<a class="side-link" href="#/project" data-id="project"><span>&#128230; Страница проекта</span><span class="muted">${p.solved}/${p.total}</span></a>
    ${p.steps.map(s => `<a class="item ${s.status === 'solved' ? 'read' : ''}" href="#/project-step/${s.id}" data-id="${s.id}" title="${esc(s.summary)}">
      <span class="ic">${s.status === 'solved' ? '&#10003;' : s.num}</span><span class="t">${esc(s.title)}</span></a>`).join('')}`;
}

// ===================================================================== Раздел SQL

const DEFAULT_SQL = `-- Песочница SQL: любой запрос к учебной базе склада, Ctrl+Enter
SELECT TOP 10 Sku, Name, Price
FROM Products
ORDER BY Price DESC;`;

const SQL_KEYWORDS = ['SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'NOT', 'IN', 'BETWEEN', 'LIKE', 'IS NULL', 'IS NOT NULL', 'ORDER BY',
  'GROUP BY', 'HAVING', 'DISTINCT', 'TOP', 'AS', 'ASC', 'DESC', 'JOIN', 'INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'FULL JOIN',
  'CROSS JOIN', 'ON', 'UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT', 'EXISTS', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'WITH',
  'OVER', 'PARTITION BY', 'ROW_NUMBER()', 'RANK()', 'DENSE_RANK()', 'LAG', 'LEAD', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX',
  'COALESCE', 'ISNULL', 'CAST', 'CONVERT', 'ROUND', 'LEN', 'UPPER', 'LOWER', 'LEFT', 'RIGHT', 'SUBSTRING', 'CONCAT',
  'DATEADD', 'DATEDIFF', 'YEAR', 'MONTH', 'DAY', 'GETDATE()', 'INSERT INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE FROM',
  'CREATE TABLE', 'ALTER TABLE', 'DROP TABLE', 'PRIMARY KEY', 'FOREIGN KEY', 'REFERENCES', 'UNIQUE', 'CHECK', 'DEFAULT',
  'NOT NULL', 'IDENTITY(1,1)', 'CREATE INDEX', 'BEGIN TRANSACTION', 'COMMIT', 'ROLLBACK', 'BEGIN TRY', 'END TRY',
  'BEGIN CATCH', 'END CATCH', 'THROW', 'CREATE PROCEDURE', 'CREATE FUNCTION', 'CREATE VIEW', 'CREATE TRIGGER', 'RETURNS',
  'RETURN', 'DECLARE', 'EXEC', 'OUTPUT', 'INSERTED', 'DELETED', 'GO', 'INT', 'NVARCHAR', 'DECIMAL', 'DATE', 'DATETIME2', 'BIT'];

function registerSqlCompletion() {
  monaco.languages.registerCompletionItemProvider('sql', {
    triggerCharacters: ['.'],
    provideCompletionItems(model, position) {
      const word = model.getWordUntilPosition(position);
      const range = { startLineNumber: position.lineNumber, endLineNumber: position.lineNumber, startColumn: word.startColumn, endColumn: word.endColumn };
      const K = monaco.languages.CompletionItemKind;
      const tables = state.sql?.tables || [];
      const before = model.getLineContent(position.lineNumber).slice(0, word.startColumn - 1);
      const dot = /([A-Za-z_][\w]*)\.$/.exec(before);
      if (dot) {
        // после "Products." или "p." подсказываем столбцы (алиас ищем в тексте: FROM Products p)
        const name = dot[1];
        const text = model.getValue();
        let t = tables.find(x => x.name.toLowerCase() === name.toLowerCase());
        if (!t) {
          const m = new RegExp('(\\w+)\\s+(?:AS\\s+)?' + name + '\\b', 'i').exec(text.replace(/\b(ON|WHERE|JOIN|SET)\b/gi, ' $1 '));
          t = m && tables.find(x => x.name.toLowerCase() === m[1].toLowerCase());
        }
        const cols = t ? t.columns : [...new Map(tables.flatMap(x => x.columns).map(c => [c.name, c])).values()];
        return { suggestions: cols.map(c => ({ label: c.name, kind: K.Field, insertText: c.name, detail: c.type, documentation: c.note, range })) };
      }
      return {
        suggestions: [
          ...SQL_KEYWORDS.map(k => ({ label: k, kind: K.Keyword, insertText: k, range })),
          ...tables.map(t => ({ label: t.name, kind: K.Class, insertText: t.name, detail: 'таблица', documentation: t.note, range })),
          ...tables.flatMap(t => t.columns.map(c => ({ label: c.name, kind: K.Field, insertText: c.name, detail: `${t.name}.${c.name} ${c.type}`, documentation: c.note, range, sortText: 'z' + c.name }))),
        ],
      };
    },
  });
}

function sqlTablesHtml() {
  return (state.sql?.tables || []).map(t => `
    <div class="sql-table"><div class="sql-table-name">${esc(t.name)} <span class="muted">${esc(t.note || '')}</span></div>
      <table class="sql-cols">${t.columns.map(c => `<tr><td><code>${esc(c.name)}</code></td><td class="muted">${esc(c.type)}</td><td>${esc(c.note || '')}</td></tr>`).join('')}</table></div>`).join('');
}

async function openSqlHome() {
  state.sql = await api('/sql');
  state.view = { type: 'sqlhome', id: 'sql', codeMode: 'sql', sql: true };
  setPanel('sqlhome');
  $('#crumb').textContent = 'SQL / Учебная база';
  setEditorModel('sqlsandbox', DEFAULT_SQL, DEFAULT_SQL, 'sandbox.sql', 'sql');
  const e = state.sql.engine;
  $('#content').innerHTML = `<h1>SQL: учебная база склада</h1>
    <div class="note ${e.available ? '' : 'warn'}">${e.available ? '' : '<b>SQL Server недоступен.</b> '}${esc(e.status)}</div>
    <div class="md">${renderMd(state.sql.diagram)}</div>
    <div class="box"><h3>Сервер</h3>
      <p class="muted">По умолчанию используется LocalDB: <code>(localdb)\\MSSQLLocalDB</code>. Если у тебя другой SQL Server
      (например, в Docker на виртуальной машине), укажи его адрес. Подключение по учетной записи Windows.</p>
      <div style="display:flex;gap:8px"><input id="sqlServer" type="text" style="flex:1" placeholder="(localdb)\\MSSQLLocalDB" value="${esc(e.server || '')}">
      <button id="btnSqlServer">Сохранить</button></div></div>
    <h2>Таблицы</h2>${sqlTablesHtml()}
    <p class="muted">Справа песочница: пиши любой запрос и жми Ctrl+Enter. Каждый запуск получает свежую копию базы.</p>`;
  decorateCode($('#content'));
  $('#btnSqlServer').onclick = async () => {
    await api('/settings', { sqlServer: $('#sqlServer').value.trim() });
    toast('Сохранено. Новые запросы пойдут на этот сервер');
  };
}

async function runSql() {
  if (busy) return;
  busy = true;
  setBusy(true, 'run');
  switchTab('output');
  const out = $('#tab-output');
  out.innerHTML = '<div class="placeholder">Готовлю копию базы и выполняю запрос...</div>';
  try {
    const body = { code: editor.getValue() };
    if (state.view?.type === 'sql') body.problemId = state.view.id;
    const r = await api('/sql/run', body);
    out.innerHTML = sqlRunHtml(r);
    if (r.errorLine) {
      const m = editor.getModel();
      monaco.editor.setModelMarkers(m, 'roslyn', [{ severity: monaco.MarkerSeverity.Error, message: r.error,
        startLineNumber: r.errorLine, startColumn: 1, endLineNumber: r.errorLine, endColumn: m.getLineMaxColumn(r.errorLine) }]);
    } else monaco.editor.setModelMarkers(editor.getModel(), 'roslyn', []);
  } catch (e) {
    out.innerHTML = `<div class="out-hint">Сервер не ответил: ${esc(e.message)}</div>`;
  } finally {
    busy = false;
    setBusy(false);
  }
}

function sqlRunHtml(r) {
  if (r.engineError) return `<div class="out-hint err">${esc(r.engineError).replace(/\n/g, '<br>')}</div>`;
  const parts = [];
  if (r.error) parts.push(`<div class="out-hint err">${r.timedOut ? '' : 'Ошибка SQL'}${r.errorLine ? ` в строке ${r.errorLine}` : ''}: ${esc(r.error)}</div>`);
  (r.sets || []).forEach((set, i) => {
    const shown = set.rows.slice(0, 200);
    parts.push(`<div class="sql-result">
      ${r.sets.length > 1 ? `<div class="muted">Результат ${i + 1}</div>` : ''}
      <table class="sql-grid"><tr>${set.columns.map(c => `<th>${esc(c)}</th>`).join('')}</tr>
      ${shown.map(row => `<tr>${row.map(v => v === null ? '<td class="null">NULL</td>' : `<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</table>
      <div class="muted">Строк: ${set.rowCount}${set.rowCount > shown.length ? `, показаны первые ${shown.length}` : ''}</div></div>`);
  });
  if ((r.messages || []).length) parts.push(`<pre class="sql-msg">${esc(r.messages.join('\n'))}</pre>`);
  if (!parts.length) parts.push('<div class="placeholder">Выполнено, запрос ничего не вернул</div>');
  return `<div class="out-meta">${r.error ? 'Ошибка' : 'Выполнено'} &middot; ${r.timeMs ?? 0} мс</div>` + parts.join('');
}

// ===================================================================== Запуск и проверка

let busy = false;
async function runCode() {
  if (busy) return;
  const type = state.view?.type;
  if (type === 'ex' || state.view?.data?.kind === 'xunit') return submitCode();
  if (codeMode() === 'sql') return runSql();
  busy = true;
  setBusy(true, 'run');
  switchTab('output');
  const out = $('#tab-output');
  out.innerHTML = '<div class="placeholder">Компиляция и запуск...</div>';
  try {
    const body = { code: editor.getValue(), input: $('#stdin').value };
    if (type === 'task') body.problemId = state.view.id;
    const dataRun = codeMode() === 'dataprogram';
    if (dataRun) out.innerHTML = '<div class="placeholder">Готовлю копию базы, компилирую и запускаю...</div>';
    const r = await api(dataRun ? '/sql/csrun' : '/run', body);
    if (r.engineError) { out.innerHTML = `<div class="out-hint err">${esc(r.engineError).replace(/\n/g, '<br>')}</div>`; return; }
    if (r.kind === 'function') return renderFunctionRun(r.result);
    if (r.status === 'ce') {
      showDiagnostics(r.diagnostics);
      out.innerHTML = `<div class="out-hint">Ошибка компиляции. Код не запустился: исправь ошибки (клик переносит к строке).</div>${diagListHtml(r.diagnostics.filter(d => d.severity === 'error'))}`;
      bindDiagClicks(out);
      return;
    }
    const statusText = { ok: 'Завершено', re: 'Ошибка выполнения', tle: 'Прервано: слишком долго', ole: 'Прервано: слишком большой вывод' }[r.status];
    out.innerHTML = `<div class="out-meta">${statusText} &middot; ${r.timeMs} мс &middot; код возврата ${r.exitCode}</div>
      <pre class="out-stdout">${r.stdout ? esc(r.stdout) : '<span class="muted">(программа ничего не вывела)</span>'}</pre>
      ${r.stderr ? `<pre class="out-stderr">${esc(r.stderr)}</pre>` : ''}
      ${r.hint ? `<div class="out-hint">${esc(r.hint)}</div>` : ''}`;
  } catch (e) {
    out.innerHTML = `<div class="out-hint">Сервер не отвечает. Он запущен? (${esc(e.message)})</div>`;
  } finally {
    busy = false;
    setBusy(false);
  }
}

function renderFunctionRun(r) {
  const out = $('#tab-output');
  if (r.status === 'input') {
    out.innerHTML = `<div class="out-hint">${esc(r.message)}</div>`;
    return;
  }
  if (r.status === 'ce') {
    showDiagnostics(r.diagnostics);
    const errs = r.diagnostics.filter(d => d.severity === 'error');
    out.innerHTML = `<div class="out-hint">${errs.length ? 'Ошибка компиляции. Исправь ошибки (клик переносит к строке).' : esc(r.message)}</div>${diagListHtml(errs)}`;
    bindDiagClicks(out);
    return;
  }
  const allOk = r.cases.every(c => c.match === true);
  out.innerHTML = `<div class="out-meta">${allOk ? '&#10003; Совпадает с ожидаемым на всех тесткейсах' : 'Сравни свой вывод с ожидаемым'} &middot; ожидаемый ответ считает эталонное решение</div>
    ${r.cases.map(c => `<div class="case ${c.match === true ? 'ok' : c.match === false || c.error ? 'bad' : ''}">
      <div class="case-title">Тесткейс ${c.index + 1} ${c.match === true ? '&#10003;' : c.match === false ? '&#10006;' : ''}
        <span class="muted">${c.ms ? c.ms.toFixed(1) + ' мс' : ''}</span></div>
      <div class="cols">
        <div><div class="lbl">Ввод</div><pre>${esc(c.input)}</pre></div>
        <div><div class="lbl">Твой вывод</div><pre>${c.output != null ? esc(c.output) : '<span class="muted">-</span>'}</pre></div>
        <div><div class="lbl">Ожидается</div><pre>${c.expected != null ? esc(c.expected) : '<span class="muted">-</span>'}</pre></div>
      </div>
      ${c.stdout ? `<div class="lbl">Console.WriteLine</div><pre class="out-stdout">${esc(c.stdout)}</pre>` : ''}
      ${c.error ? `<pre class="out-stderr">${esc(c.error)}</pre>` : ''}</div>`).join('')}`;
}

async function submitCode() {
  const type = state.view?.type;
  if (busy || !['problem', 'task', 'ex', 'sql'].includes(type)) return;
  busy = true;
  setBusy(true, 'submit');
  switchTab('judge');
  const box = $('#tab-judge');
  box.innerHTML = '<div class="placeholder">Проверяю на тестах...</div>';
  const p = state.view.data;
  try {
    const r = await api('/submit', { problemId: p.id, code: editor.getValue() });
    renderJudge(r);
    const wasSolved = p.status === 'solved';
    const fresh = await api('/problem/' + p.id);
    state.view.data = fresh;
    const hintsShown = state.view.hintsShown;
    state.view.hintsShown = 0;
    renderProblem();
    for (let i = 0; i < hintsShown; i++) await showNextHint();
    await refreshSummaries();
    markActiveItem();
    if (r.verdict === 'AC') toast(wasSolved ? 'Снова все тесты пройдены' : 'Задача решена! &#127881;');
  } catch (e) {
    box.innerHTML = `<div class="out-hint">Ошибка проверки: ${esc(e.message)}</div>`;
  } finally {
    busy = false;
    setBusy(false);
  }
}

function verdictName(v) {
  return { AC: 'Принято', WA: 'Неправильный ответ', TLE: 'Превышено время', RE: 'Ошибка выполнения', CE: 'Ошибка компиляции', OLE: 'Слишком большой вывод', SKIP: 'Не запускался', SE: 'SQL Server недоступен' }[v] || v;
}

function renderJudge(r) {
  const box = $('#tab-judge');
  const type = state.view.type;
  if (r.verdict === 'CE') {
    showDiagnostics(r.diagnostics);
    const errs = r.diagnostics.filter(d => d.severity === 'error');
    box.innerHTML = `<div class="verdict bad">&#10006; ${verdictName('CE')}</div>
      ${errs.length ? diagListHtml(errs) : `<div class="out-hint">${esc(r.message)}</div>`}`;
    bindDiagClicks(box);
    return;
  }
  const next = r.verdict === 'AC' ? nextAfter(state.view.id, type) : null;
  const named = r.tests.some(t => t.name);
  const chips = named
    ? `<div class="test-list">${r.tests.map(t => `<div class="test-row ${t.verdict}" data-i="${t.index}">
        <span class="mark">${t.verdict === 'AC' ? '&#10003;' : t.verdict === 'SKIP' ? '&middot;' : '&#10006;'}</span>
        <span class="tname">${esc(t.name)}</span><span class="muted">${t.verdict === 'AC' ? t.timeMs + ' мс' : verdictName(t.verdict)}</span></div>`).join('')}</div>`
    : `<div class="tests">${r.tests.map(t => `<span class="tchip ${t.verdict} ${t.sample ? 'sample' : ''}" data-i="${t.index}"
        title="${verdictName(t.verdict)}, ${t.timeMs} мс${t.sample ? ' (пример, нажми для деталей)' : ''}">#${t.index + 1} ${t.verdict}</span>`).join('')}</div>`;
  const firstBad = r.tests.find(t => t.verdict !== 'AC');
  box.innerHTML = `<div class="verdict ${r.verdict === 'AC' ? 'AC celebrate' : 'bad'}">
      ${r.verdict === 'AC' ? '&#10003;' : '&#10006;'} ${esc(r.message)}
      <span class="score">${r.passed}/${r.total} тестов &middot; ${r.score}%</span></div>
    ${chips}
    <div id="tdetail"></div>
    ${next ? `<button class="submit" onclick="location.hash='#/${next.type}/${next.id}'">Дальше: ${esc(next.title)} &rarr;</button>` : ''}`;
  const showDetail = t => {
    if (!t) { $('#tdetail').innerHTML = ''; return; }
    const hidden = !t.sample && !t.name;
    $('#tdetail').innerHTML = `<div class="tdetail">
      <div><b>${t.name ? esc(t.name) : 'Тест ' + (t.index + 1)}:</b> ${verdictName(t.verdict)} &middot; ${t.timeMs} мс ${hidden ? '<span class="muted">(скрытый тест: данные не показываются)</span>' : ''}</div>
      ${t.hint ? `<div class="out-hint">${esc(t.hint)}</div>` : ''}
      ${t.input != null || t.expected != null ? `<div class="cols">
        <div><div class="lbl">Ввод</div><pre>${esc(t.input)}</pre></div>
        <div><div class="lbl">Ожидалось</div><pre>${esc(t.expected)}</pre></div>
        <div><div class="lbl">Твой ответ</div><pre>${esc(t.actual) || '<span class="muted">(пусто)</span>'}</pre></div></div>` : ''}
      ${t.stdout ? `<div class="lbl">Console.WriteLine</div><pre>${esc(t.stdout)}</pre>` : ''}
      ${t.stderr ? `<pre class="out-stderr">${esc(t.stderr)}</pre>` : ''}</div>`;
  };
  $$('.tchip.sample, .test-row', box).forEach(c => c.onclick = () => showDetail(r.tests[+c.dataset.i]));
  showDetail(firstBad);
}

function nextAfter(currentId, type) {
  if (type === 'task') {
    const list = state.tasks.problems;
    const i = list.findIndex(p => p.id === currentId);
    const n = list.slice(i + 1).find(p => p.status !== 'solved');
    return n ? { type: 'task', id: n.id, title: n.title } : null;
  }
  if (type === 'ex') {
    const list = groupByModule(state.exercism, state.exercism.problems).flatMap(g => g.items);
    const i = list.findIndex(p => p.id === currentId);
    const n = list.slice(i + 1).find(p => p.status !== 'solved');
    return n ? { type: 'ex', id: n.id, title: n.title } : null;
  }
  const sql = type === 'sql';
  const order = sql ? state.sqlOrder : state.order;
  const solved = id => sql
    ? state.sql.modules.some(m => m.problems.some(p => p.id === id && p.status === 'solved'))
    : findCourseProblem(id)?.status === 'solved';
  const i = order.findIndex(o => o.id === currentId);
  for (let j = i + 1; j < order.length; j++) {
    const o = order[j];
    if (o.type === 'lesson' || o.type === 'sql-lesson' || !solved(o.id)) return o;
  }
  return null;
}

function setBusy(on, which) {
  const run = $('#btnRun'), submit = $('#btnSubmit');
  run.disabled = on;
  submit.disabled = on;
  run.innerHTML = on && which === 'run' ? '&#8987; Запуск...' : run.dataset.label || '&#9654; Запустить';
  submit.innerHTML = on && which === 'submit' ? '&#8987; Проверка...' : submit.dataset.label || '&#10003; Отправить';
}

function switchTab(name) {
  $$('.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  $$('.tabbody').forEach(b => b.classList.toggle('active', b.id === 'tab-' + name));
}

// ===================================================================== Интерфейс

function bindUi() {
  $('#btnRun').onclick = runCode;
  $('#btnSubmit').onclick = submitCode;
  $('#btnSandbox').onclick = () => location.hash = '#/sandbox';
  $('#btnSidebar').onclick = () => { document.body.classList.toggle('no-sidebar'); };
  $$('#modeSwitch button').forEach(b => b.onclick = () => {
    const target = { learn: '#/', tasks: '#/tasks', exercism: '#/exercism', sql: '#/sql', project: '#/project' }[b.dataset.mode];
    location.hash = target;
  });
  $('#btnReset').onclick = () => {
    const starter = state.starters.get(currentKey()) ?? '';
    replaceEditorText(starter);
    toast('Стартовый код восстановлен. Ctrl+Z вернет твой');
  };
  $('#btnCheat').onclick = showCheatSheet;
  $('#btnSettings').onclick = showSettings;
  $$('.tabs button').forEach(b => b.onclick = () => switchTab(b.dataset.tab));
  $('#stdin').addEventListener('keydown', e => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); e.shiftKey ? submitCode() : runCode(); }
  });
  $('#modal').onclick = e => { if (e.target.id === 'modal' || e.target.classList.contains('modal-close')) $('#modal').hidden = true; };
  document.addEventListener('keydown', e => { if (e.key === 'Escape') $('#modal').hidden = true; });
  window.addEventListener('beforeunload', () => {
    if (!currentKey()) return;
    navigator.sendBeacon?.('/api/draft', new Blob([JSON.stringify({ key: currentKey(), code: editor.getValue() })], { type: 'application/json' }));
  });

  splitter($('#split1'), 'x', $('#left'), 'sl:split1');
  splitter($('#split2'), 'y', $('#panel'), 'sl:split2', true);
  splitter($('#split3'), 'x', $('#inputBox'), 'sl:split3');
}

function splitter(handle, axis, target, storeKey, inverse = false) {
  const saved = localStorage.getItem(storeKey);
  if (saved) target.style[axis === 'x' ? 'width' : 'height'] = saved;
  handle.addEventListener('mousedown', e => {
    e.preventDefault();
    handle.classList.add('dragging');
    const start = axis === 'x' ? e.clientX : e.clientY;
    const startSize = axis === 'x' ? target.offsetWidth : target.offsetHeight;
    const move = ev => {
      const d = (axis === 'x' ? ev.clientX : ev.clientY) - start;
      const size = Math.max(80, startSize + (inverse ? -d : d));
      target.style[axis === 'x' ? 'width' : 'height'] = size + 'px';
    };
    const up = () => {
      handle.classList.remove('dragging');
      document.removeEventListener('mousemove', move);
      document.removeEventListener('mouseup', up);
      localStorage.setItem(storeKey, target.style[axis === 'x' ? 'width' : 'height']);
    };
    document.addEventListener('mousemove', move);
    document.addEventListener('mouseup', up);
  });
}

function showModal(html) {
  $('#modalBody').innerHTML = html;
  $('#modal').hidden = false;
}

function showCheatSheet() {
  const rows = window.SNIPPETS.map(s => `<tr><td>${esc(s.prefix)}</td><td>${esc(s.desc)}</td><td><pre>${esc(s.body.replace(/\$\{\d+:([^}]*)\}/g, '$1').replace(/\$\d/g, '').replace(/\t/g, '    '))}</pre></td></tr>`).join('');
  showModal(`<h2>Tab-шпаргалка</h2>
    <p>Набери префикс и нажми <kbd>Tab</kbd>. Внутри сниппета <kbd>Tab</kbd> переходит к следующему полю, <kbd>Esc</kbd> выходит.
    Если открыт список подсказок, <kbd>Tab</kbd> или <kbd>Enter</kbd> вставляет выбранный пункт. Свои сниппеты можно добавить в <code>wwwroot/snippets.js</code>.</p>
    <h3>Горячие клавиши</h3>
    <table class="cheat">
      <tr><td>Ctrl+Enter</td><td>Запустить</td><td></td></tr>
      <tr><td>Ctrl+Shift+Enter</td><td>Отправить на проверку</td><td></td></tr>
      <tr><td>Ctrl+Space</td><td>Показать подсказки</td><td></td></tr>
      <tr><td>Ctrl+Shift+Space</td><td>Подсказка параметров метода</td><td></td></tr>
      <tr><td>Ctrl+/</td><td>Закомментировать строку</td><td></td></tr>
      <tr><td>Alt+&uarr; / Alt+&darr;</td><td>Переместить строку</td><td></td></tr>
      <tr><td>Shift+Alt+&darr;</td><td>Дублировать строку</td><td></td></tr>
      <tr><td>Ctrl+D</td><td>Выделить следующее такое же слово</td><td></td></tr>
      <tr><td>F2</td><td>Переименовать (в пределах файла)</td><td></td></tr>
      <tr><td>Ctrl+F / Ctrl+H</td><td>Поиск / замена</td><td></td></tr>
      <tr><td>F1</td><td>Все команды редактора</td><td></td></tr>
    </table>
    <h3>Сниппеты</h3>
    <table class="cheat">${rows}</table>`);
}

function showSettings() {
  const s = state.settings;
  showModal(`<h2>Настройки</h2>
    <div class="settings-row"><label>Тема</label>
      <select id="setTheme"><option value="dark">Темная</option><option value="light">Светлая</option></select></div>
    <div class="settings-row"><label>Размер шрифта в редакторе</label>
      <input id="setFont" type="number" min="10" max="28" value="${+(s.fontSize || 15)}" style="width:70px"></div>
    <div class="settings-row"><label>Мини-карта кода</label>
      <select id="setMinimap"><option value="off">Выключена</option><option value="on">Включена</option></select></div>
    <p class="muted" style="margin-top:18px">Прогресс и код хранятся в файле <code>data/progress.json</code> рядом с программой. Сделай его копию, чтобы не потерять.</p>
    <p class="muted" id="infoLine"></p>`);
  $('#setTheme').value = s.theme || 'dark';
  $('#setMinimap').value = s.minimap || 'off';
  const save = () => {
    state.settings = { ...state.settings, theme: $('#setTheme').value, fontSize: $('#setFont').value, minimap: $('#setMinimap').value };
    api('/settings', state.settings);
    applySettings();
  };
  ['#setTheme', '#setFont', '#setMinimap'].forEach(id => $(id).onchange = save);
  api('/info').then(i => { $('#infoLine').textContent = `.NET ${i.runtime} · ${i.os}`; });
}

function applySettings() {
  const s = state.settings;
  document.body.className = s.theme === 'light' ? 'theme-light' : 'theme-dark';
  if (editor) {
    monaco.editor.setTheme(s.theme === 'light' ? 'vs' : 'vs-dark');
    editor.updateOptions({ fontSize: +(s.fontSize || 15), minimap: { enabled: s.minimap === 'on' } });
  }
}

let toastTimer;
function toast(html) {
  const t = $('#toast');
  t.innerHTML = html;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.hidden = true, 2600);
}
