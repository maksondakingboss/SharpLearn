'use strict';
// SharpLearn: фронтенд. Monaco + свой C#-сервер подсказок на Roslyn.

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
  order: [],          // плоский список: {type, id, title, moduleId}
  view: null,         // {type: 'lesson'|'problem'|'sandbox'|'home', id, data}
  models: new Map(),  // key -> monaco model
  starters: new Map(),
  settings: {},
};
let editor, monacoRef;

// ===================================================================== Старт

require.config({ paths: { vs: 'lib/monaco/vs' } });
require(['vs/editor/editor.main'], async () => {
  monacoRef = monaco;
  await loadCourse();
  applySettings();
  createEditor();
  registerLanguageFeatures();
  bindUi();
  window.addEventListener('hashchange', route);
  route();
});

async function loadCourse() {
  state.course = await api('/course');
  state.settings = state.course.settings || {};
  state.order = [];
  for (const m of state.course.modules) {
    for (const l of m.lessons) state.order.push({ type: 'lesson', id: l.id, title: l.title, moduleId: m.id });
    for (const p of m.problems) state.order.push({ type: 'problem', id: p.id, title: p.title, moduleId: m.id });
  }
  renderSidebar();
  renderProgress();
}

function renderProgress() {
  const { solved, totalProblems } = state.course;
  $('#ptext').textContent = `${solved} / ${totalProblems}`;
  $('#pfill').style.width = totalProblems ? (100 * solved / totalProblems) + '%' : '0';
}

function renderSidebar() {
  const openIds = new Set($$('.module.open').map(e => e.dataset.id));
  const cur = state.view;
  const html = state.course.modules.map((m, i) => {
    const solved = m.problems.filter(p => p.status === 'solved').length;
    const done = m.problems.length > 0 && solved === m.problems.length;
    const isOpen = openIds.has(m.id) || (cur && state.order.find(o => o.id === cur.id)?.moduleId === m.id);
    const lessons = m.lessons.map(l => `
      <a class="item ${l.read ? 'read' : ''}" href="#/lesson/${l.id}" data-id="${l.id}">
        <span class="ic">${l.read ? '&#10003;' : '&#128214;'}</span><span class="t">${esc(l.title)}</span></a>`).join('');
    const problems = m.problems.map(p => `
      <a class="item" href="#/problem/${p.id}" data-id="${p.id}">
        <span class="ic">&#9998;</span><span class="t">${esc(p.title)}</span>
        <span class="diff">${'&#9733;'.repeat(p.difficulty || 1)}</span>
        <span class="st ${p.status ? 'st-' + p.status : ''}">${p.status === 'solved' ? '&#10003;' : p.status === 'attempted' ? (p.score + '%') : ''}</span></a>`).join('');
    return `<div class="module ${isOpen ? 'open' : ''} ${done ? 'done' : ''}" data-id="${m.id}">
      <div class="module-head"><span class="module-num">${done ? '&#10003;' : i + 1}</span>
        <span class="module-title">${esc(m.title)}</span>
        <span class="module-count">${solved}/${m.problems.length}</span></div>
      <div class="module-items">${lessons}${problems}</div></div>`;
  }).join('');
  $('#course').innerHTML = html;
  $$('.module-head').forEach(h => h.onclick = () => h.parentElement.classList.toggle('open'));
  markActiveItem();
}

function markActiveItem() {
  $$('.item').forEach(a => a.classList.toggle('active', state.view && a.dataset.id === state.view.id));
  const act = $('.item.active');
  if (act) act.scrollIntoView({ block: 'nearest' });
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

function getModel(key, initial) {
  let m = state.models.get(key);
  if (!m) {
    m = monaco.editor.createModel(initial ?? '', 'csharp', monaco.Uri.parse(`file:///${encodeURIComponent(key)}/Program.cs`));
    m.updateOptions({ tabSize: 4, insertSpaces: true });
    state.models.set(key, m);
  }
  return m;
}

function setEditorModel(key, code, starter) {
  state.starters.set(key, starter ?? '');
  const existed = state.models.has(key);
  const m = getModel(key, code);
  if (!existed) m.setValue(code ?? '');
  editor.setModel(m);
  editor.focus();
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
  return v.type === 'problem' ? 'p:' + v.id : v.type === 'lesson' ? 'l:' + v.id : 'sandbox';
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
  const code = editor.getValue();
  api('/draft', { key, code }).then(() => { $('#saveState').textContent = 'сохранено'; }).catch(() => { $('#saveState').textContent = 'не сохранено!'; });
}

// --- диагностика (красные подчеркивания)
let diagTimer, diagSeq = 0, lastDiags = [];
function scheduleDiagnostics(delay = 450) {
  clearTimeout(diagTimer);
  diagTimer = setTimeout(async () => {
    const model = editor.getModel();
    const seq = ++diagSeq;
    try {
      const diags = await api('/diagnostics', { code: model.getValue() });
      if (seq !== diagSeq || model !== editor.getModel()) return;
      showDiagnostics(diags, model);
    } catch { /* сервер выключен */ }
  }, delay);
}

function showDiagnostics(diags, model = editor.getModel()) {
  lastDiags = diags || [];
  monaco.editor.setModelMarkers(model, 'roslyn', lastDiags.map(d => ({
    severity: d.severity === 'error' ? monaco.MarkerSeverity.Error : monaco.MarkerSeverity.Warning,
    message: d.message, code: d.code,
    startLineNumber: d.line, startColumn: d.column, endLineNumber: d.endLine, endColumn: d.endColumn,
  })));
  const errs = lastDiags.filter(d => d.severity === 'error').length;
  const badge = $('#errCount');
  badge.hidden = errs === 0;
  badge.textContent = errs;
  $('#tab-problems').innerHTML = lastDiags.length ? diagListHtml(lastDiags) : '<div class="placeholder">Ошибок нет</div>';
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

const KIND = () => {
  const K = monaco.languages.CompletionItemKind;
  return {
    method: K.Method, extension: K.Method, property: K.Property, field: K.Field, event: K.Event,
    class: K.Class, struct: K.Struct, interface: K.Interface, enum: K.Enum, enumMember: K.EnumMember,
    namespace: K.Module, local: K.Variable, parameter: K.Variable, keyword: K.Keyword, constant: K.Constant,
    delegate: K.Function, typeParameter: K.TypeParameter, text: K.Text,
  };
};

function registerLanguageFeatures() {
  const kinds = KIND();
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
          kind: monaco.languages.CompletionItemKind.Snippet,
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
      try { res = await api('/complete', { code, position: offset }); } catch { return { suggestions: [] }; }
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
      try { r = await api('/hover', { code: model.getValue(), position: offset }); } catch { return null; }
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
      try { r = await api('/signature', { code: model.getValue(), position: model.getOffsetAt(position) }); } catch { return null; }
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
    if (type === 'lesson' && id) await openLesson(id);
    else if (type === 'problem' && id) await openProblem(id);
    else if (type === 'sandbox') await openSandbox();
    else await openHome();
  } catch (e) {
    $('#content').innerHTML = `<h1>Не найдено</h1><p>${esc(e.message)}</p>`;
  }
  markActiveItem();
  localStorage.setItem('sl:last', location.hash);
  $('#left').scrollTop = 0;
}

function setMode(mode) {
  $('#btnSubmit').style.display = mode === 'problem' ? '' : 'none';
  $('#btnReset').style.display = mode === 'sandbox' ? 'none' : '';
}

async function openHome() {
  state.view = { type: 'home', id: null };
  setMode('sandbox');
  $('#crumb').textContent = '';
  const draft = (await api('/draft/sandbox')).code;
  setEditorModel('sandbox', draft ?? DEFAULT_SANDBOX, DEFAULT_SANDBOX);
  const last = localStorage.getItem('sl:last');
  const firstUnsolved = state.order.find(o => o.type === 'problem' && !findProblemMeta(o.id)?.status);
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
  $('#content').innerHTML = `
    <h1>Привет! Это твой тренажер по C#</h1>
    <p>Слева курс: <b>уроки</b> (&#128214;) с теорией и примерами и <b>задачи</b> (&#9998;), которые проверяются автоматически на тестах, как на e-olymp.
    Справа настоящий редактор: подсказки по мере ввода, <kbd>Tab</kbd> раскрывает сниппеты (например, <code>cw</code> &rarr; <code>Console.WriteLine();</code>),
    ошибки подчеркиваются еще до запуска.</p>
    <p><kbd>Ctrl</kbd>+<kbd>Enter</kbd> запустить &nbsp; <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Enter</kbd> отправить на проверку &nbsp; <kbd>Ctrl</kbd>+<kbd>Space</kbd> подсказки</p>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      ${last && last !== '#/' && last !== '' ? `<button class="submit" onclick="location.hash='${esc(last)}'">Продолжить с места, где остановился</button>` : ''}
      ${state.order[0] ? `<button class="run" onclick="location.hash='#/${state.order[0].type}/${state.order[0].id}'">Начать с первого урока</button>` : ''}
      ${firstUnsolved ? `<button onclick="location.hash='#/problem/${firstUnsolved.id}'">Первая нерешенная задача</button>` : ''}
    </div>
    <div class="welcome-grid">${cards}</div>
    <p class="muted" style="margin-top:24px">Справа сейчас песочница: пиши любой код и запускай.</p>`;
  $$('.welcome-card').forEach(c => c.onclick = () => location.hash = c.dataset.href);
}

const DEFAULT_SANDBOX = `// Песочница: пиши любой код и жми Ctrl+Enter
Console.WriteLine("Привет, C#!");
`;

async function openSandbox() {
  state.view = { type: 'sandbox', id: 'sandbox' };
  setMode('sandbox');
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

function findProblemMeta(id) {
  for (const m of state.course.modules) for (const p of m.problems) if (p.id === id) return p;
  return null;
}

function navRowHtml(id) {
  const i = state.order.findIndex(o => o.id === id);
  const prev = state.order[i - 1], next = state.order[i + 1];
  const a = (o, label) => o ? `<button onclick="location.hash='#/${o.type}/${o.id}'">${label}</button>` : '<span></span>';
  return `<div class="nav-row">${a(prev, '&larr; ' + esc(prev?.title ?? ''))}${a(next, esc(next?.title ?? '') + ' &rarr;')}</div>`;
}

// ---------------------------------------------------------------- Урок

async function openLesson(id) {
  const l = await api('/lesson/' + id);
  state.view = { type: 'lesson', id, data: l };
  setMode('lesson');
  const mod = state.course.modules.find(m => m.id === l.module);
  $('#crumb').textContent = (mod ? mod.title + ' / ' : '') + l.title;
  const starter = l.starter || firstCodeBlock(l.md) || DEFAULT_SANDBOX;
  setEditorModel('l:' + id, l.draft ?? starter, starter);

  const links = (l.links || []).length ? `<div class="box"><h3>Почитать подробнее</h3><ul class="links">${l.links.map(x => `<li><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a></li>`).join('')}</ul></div>` : '';
  $('#content').innerHTML = `<h1>${esc(l.title)}</h1>
    <div class="meta"><span>&#128214; Урок</span><span>Код из примеров открывается в редакторе кнопкой &laquo;В редактор&raquo;</span></div>
    <div class="md">${renderMd(l.md)}</div>
    ${links}
    ${navRowHtml(id)}`;
  decorateCode($('#content'));
  if (!findLessonMeta(id)?.read) {
    api(`/lesson/${id}/read`, {}).then(() => { const lm = findLessonMeta(id); if (lm) lm.read = true; renderSidebar(); });
  }
}

function findLessonMeta(id) {
  for (const m of state.course.modules) for (const l of m.lessons) if (l.id === id) return l;
  return null;
}

function firstCodeBlock(md) {
  const m = /```csharp\n([\s\S]*?)```/.exec(md || '');
  return m ? m[1] : null;
}

function renderMd(md) {
  return marked.parse(md || '', { gfm: true, breaks: false });
}

// Подсветка кода в теории тем же движком, что и редактор + кнопка "В редактор"
function decorateCode(root) {
  $$('pre > code', root).forEach(code => {
    const lang = (code.className.match(/language-(\w+)/) || [])[1];
    const pre = code.parentElement;
    const text = code.textContent.replace(/\n$/, '');
    if (lang === 'csharp' || lang === 'cs') {
      monaco.editor.colorize(text, 'csharp', { tabSize: 4 }).then(html => { code.innerHTML = html; });
      const b = document.createElement('button');
      b.className = 'to-editor';
      b.textContent = 'В редактор';
      b.onclick = () => { replaceEditorText(text); toast('Пример в редакторе. Ctrl+Z вернет прошлый код'); };
      pre.appendChild(b);
    }
  });
}

// ---------------------------------------------------------------- Задача

async function openProblem(id) {
  const p = await api('/problem/' + id);
  state.view = { type: 'problem', id, data: p, hintsShown: 0 };
  setMode('problem');
  const mod = state.course.modules.find(m => m.id === p.module);
  $('#crumb').textContent = (mod ? mod.title + ' / ' : '') + p.title;
  const starter = p.starter ?? '';
  setEditorModel('p:' + id, p.draft ?? starter, starter);
  $('#stdin').value = p.samples?.[0]?.input ?? '';
  renderProblem();
  $('#tab-judge').innerHTML = '<div class="placeholder">Нажми &laquo;Отправить&raquo;, чтобы проверить решение на всех тестах</div>';
}

function renderProblem() {
  const p = state.view.data;
  const statusTag = p.status === 'solved' ? '<span class="tag solved">&#10003; Решено</span>' :
    p.status === 'attempted' ? `<span class="tag attempted">Попыток: ${p.attempts}, лучший результат ${p.bestScore}%</span>` : '';
  const samples = (p.samples || []).map((s, i) => `
    <tr><td><pre><code>${esc(s.input)}</code></pre>
      <div class="sample-actions"><button data-sample="${i}">&darr; во Ввод</button></div></td>
      <td><pre><code>${esc(s.output)}</code></pre></td></tr>`).join('');
  const canSolution = p.status === 'solved' || p.attempts >= 3;
  const hist = (p.history || []).length ? `<div class="box"><h3>Мои попытки</h3><table class="history">${p.history.map((h, i) =>
    `<tr><td>${new Date(h.at).toLocaleString('ru-RU')}</td><td><b class="${h.verdict === 'AC' ? 'st-solved' : 'st-attempted'}">${verdictName(h.verdict)}</b></td><td>${h.score}%</td>
      <td><button class="link" data-attempt="${i}">открыть код</button></td></tr>`).join('')}</table></div>` : '';

  $('#content').innerHTML = `<h1>${esc(p.title)}</h1>
    <div class="meta"><span class="diff">${'&#9733;'.repeat(p.difficulty || 1)}</span>
      <span>Лимит времени: ${(p.timeLimitMs / 1000).toFixed(1)} с</span><span>Тестов: ${p.testCount}</span>${statusTag}</div>
    <div class="md">${renderMd(p.statement)}</div>
    ${p.inputFormat ? `<h2>Входные данные</h2><div class="md">${renderMd(p.inputFormat)}</div>` : ''}
    ${p.outputFormat ? `<h2>Выходные данные</h2><div class="md">${renderMd(p.outputFormat)}</div>` : ''}
    ${samples ? `<h2>Примеры</h2><table class="samples"><tr><th>Ввод</th><th>Вывод</th></tr>${samples}</table>` : ''}
    ${p.notes ? `<h2>Пояснение</h2><div class="md">${renderMd(p.notes)}</div>` : ''}
    <div class="box">
      <div id="hints"></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        ${p.hintCount ? `<button id="btnHint">Подсказка (${state.view.hintsShown + 1} из ${p.hintCount})</button>` : ''}
        <button id="btnSolution" ${canSolution ? '' : 'disabled'} title="${canSolution ? '' : 'Станет доступно после решения или 3 попыток'}">Показать решение</button>
      </div>
      <div id="solutionBox"></div>
    </div>
    ${hist}
    ${navRowHtml(p.id)}`;
  decorateCode($('#content'));

  $$('[data-sample]').forEach(b => b.onclick = () => { $('#stdin').value = p.samples[+b.dataset.sample].input; toast('Пример скопирован во Ввод'); });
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
  $('#solutionBox').innerHTML = `<h3>Эталонное решение</h3><pre><code class="language-csharp">${esc(r.solution)}</code></pre>
    <p class="muted">Сравни со своим: что сделано иначе и почему? Попробуй потом написать его по памяти.</p>`;
  decorateCode($('#solutionBox'));
}

// ===================================================================== Запуск и проверка

let busy = false;
async function runCode() {
  if (busy) return;
  busy = true;
  setBusy(true, 'run');
  switchTab('output');
  const out = $('#tab-output');
  out.innerHTML = '<div class="placeholder">Компиляция и запуск...</div>';
  try {
    const r = await api('/run', { code: editor.getValue(), input: $('#stdin').value });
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

async function submitCode() {
  if (busy || state.view?.type !== 'problem') return;
  busy = true;
  setBusy(true, 'submit');
  switchTab('judge');
  const box = $('#tab-judge');
  box.innerHTML = '<div class="placeholder">Проверяю на тестах...</div>';
  const p = state.view.data;
  try {
    const r = await api('/submit', { problemId: p.id, code: editor.getValue() });
    renderJudge(r);
    // обновляем статус и боковую панель
    const meta = findProblemMeta(p.id);
    const wasSolved = meta.status === 'solved';
    meta.status = r.verdict === 'AC' ? 'solved' : (meta.status === 'solved' ? 'solved' : 'attempted');
    meta.score = Math.max(meta.score || 0, r.score);
    if (r.verdict === 'AC' && !wasSolved) state.course.solved++;
    const fresh = await api('/problem/' + p.id);
    state.view.data = fresh;
    const hintsShown = state.view.hintsShown;
    renderProblem();
    for (let i = 0; i < hintsShown; i++) { state.view.hintsShown = i; await showNextHint(); }
    renderSidebar();
    renderProgress();
    if (r.verdict === 'AC') toast(wasSolved ? 'Снова все тесты пройдены' : 'Задача решена! &#127881;');
  } catch (e) {
    box.innerHTML = `<div class="out-hint">Ошибка проверки: ${esc(e.message)}</div>`;
  } finally {
    busy = false;
    setBusy(false);
  }
}

function verdictName(v) {
  return { AC: 'Принято', WA: 'Неправильный ответ', TLE: 'Превышено время', RE: 'Ошибка выполнения', CE: 'Ошибка компиляции', OLE: 'Слишком большой вывод' }[v] || v;
}

function renderJudge(r) {
  const box = $('#tab-judge');
  if (r.verdict === 'CE') {
    showDiagnostics(r.diagnostics);
    box.innerHTML = `<div class="verdict bad">&#10006; ${verdictName('CE')}</div>${diagListHtml(r.diagnostics.filter(d => d.severity === 'error'))}`;
    bindDiagClicks(box);
    return;
  }
  const next = r.verdict === 'AC' ? nextUnsolved(state.view.id) : null;
  const chips = r.tests.map(t => `<span class="tchip ${t.verdict} ${t.sample ? 'sample' : ''}" data-i="${t.index}"
    title="${verdictName(t.verdict)}, ${t.timeMs} мс${t.sample ? ' (пример, нажми для деталей)' : ''}">#${t.index + 1} ${t.verdict}</span>`).join('');
  const firstBad = r.tests.find(t => t.verdict !== 'AC');
  box.innerHTML = `<div class="verdict ${r.verdict === 'AC' ? 'AC celebrate' : 'bad'}">
      ${r.verdict === 'AC' ? '&#10003;' : '&#10006;'} ${esc(r.message)}
      <span class="score">${r.passed}/${r.total} тестов &middot; ${r.score}%</span></div>
    <div class="tests">${chips}</div>
    <div id="tdetail"></div>
    ${next ? `<button class="submit" onclick="location.hash='#/${next.type}/${next.id}'">Дальше: ${esc(next.title)} &rarr;</button>` : ''}`;
  const showDetail = t => {
    if (!t) { $('#tdetail').innerHTML = ''; return; }
    const hidden = !t.sample;
    $('#tdetail').innerHTML = `<div class="tdetail">
      <div><b>Тест ${t.index + 1}:</b> ${verdictName(t.verdict)} &middot; ${t.timeMs} мс ${hidden ? '<span class="muted">(скрытый тест: данные не показываются)</span>' : ''}</div>
      ${t.hint ? `<div class="out-hint">${esc(t.hint)}</div>` : ''}
      ${!hidden ? `<div class="cols">
        <div><div class="lbl">Ввод</div><pre>${esc(t.input)}</pre></div>
        <div><div class="lbl">Ожидалось</div><pre>${esc(t.expected)}</pre></div>
        <div><div class="lbl">Твой вывод</div><pre>${esc(t.actual) || '<span class="muted">(пусто)</span>'}</pre></div></div>` : ''}
      ${t.stderr ? `<pre class="out-stderr">${esc(t.stderr)}</pre>` : ''}</div>`;
  };
  $$('.tchip.sample', box).forEach(c => c.onclick = () => showDetail(r.tests[+c.dataset.i]));
  showDetail(firstBad);
}

function nextUnsolved(currentId) {
  const i = state.order.findIndex(o => o.id === currentId);
  for (let j = i + 1; j < state.order.length; j++) {
    const o = state.order[j];
    if (o.type === 'lesson') return o;
    if (findProblemMeta(o.id)?.status !== 'solved') return o;
  }
  return null;
}

function setBusy(on, which) {
  $('#btnRun').disabled = on;
  $('#btnSubmit').disabled = on;
  $('#btnRun').innerHTML = on && which === 'run' ? '&#8987; Запуск...' : '&#9654; Запустить';
  $('#btnSubmit').innerHTML = on && which === 'submit' ? '&#8987; Проверка...' : '&#10003; Отправить';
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
