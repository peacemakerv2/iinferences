// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2027 peacemakerv2

'use strict';

/* iinferences — страница настроек. Этап 2: текстовые блоки параметров
 * движков и пульта, проверка, сохранение, добавление и удаление движка. */

const TOKEN_KEY = 'iinferences_token';
const MANAGER_REPO = 'https://github.com/peacemakerv2/iinferences';

function engineTemplate(id) {
  return [
    '# Движок: ' + id,
    '#',
    '# Блок можно целиком заменить текстом, сгенерированным нейросетью',
    '# по README апстрима — править только path и start.',
    '',
    'name            = ' + id,
    'path            =',
    'repo            =',
    'start           =',
    'stop            =',
    'host            = 0.0.0.0',
    'port            =',
    'health          =',
    'unit            =',
    'autostart       = false',
    'exclusive       = true',
    'start_timeout   = 120',
    '',
  ].join('\n');
}

let token = localStorage.getItem(TOKEN_KEY) || '';
let engines = [];

const urlToken = new URLSearchParams(location.search).get('token');
if (urlToken) {
  token = urlToken;
  localStorage.setItem(TOKEN_KEY, token);
}
let current = null;      // { kind: 'engine'|'manager', id }
let savedText = '';
let allowParallel = false;

const $ = (id) => document.getElementById(id);

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function headers() {
  return token ? { 'X-Token': token } : {};
}

function isDirty() {
  return $('text').value !== savedText;
}

function showMsg(text, kind) {
  const box = $('msg');
  box.textContent = text;
  box.className = 'msg ' + (kind || '');
  box.hidden = false;
}

function hideMsg() {
  $('msg').hidden = true;
}

function showTokenCard(message) {
  $('token-card').hidden = false;
  $('workspace').hidden = true;
  $('token-error').textContent = message || '';
  $('token-error').hidden = !message;
}

function hideTokenCard() {
  $('token-card').hidden = true;
  $('workspace').hidden = false;
}

async function api(method, url, payload) {
  const options = { method, headers: headers() };
  if (payload !== undefined) {
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(url, options);
  let data = {};
  try {
    data = await response.json();
  } catch (err) {
    data = {};
  }
  if (!response.ok) {
    const error = new Error(data.error || 'HTTP ' + response.status);
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}

function readKey(text, key) {
  const match = text.match(new RegExp('^\\s*' + key + '\\s*=\\s*(.*)$', 'm'));
  return match ? match[1].trim() : '';
}

function renderList() {
  const box = $('engine-list');
  box.textContent = '';

  const items = engines.slice();
  if (current && current.isNew && !items.some((e) => e.id === current.id)) {
    items.push({ id: current.id, name: current.id, errors: [], pending: true });
  }

  items.forEach((engine) => {
    const active = current && current.kind === 'engine' && current.id === engine.id;
    const item = el('button', 'list-item' + (active ? ' active' : ''));
    item.type = 'button';
    item.appendChild(el('span', null, engine.name));
    if (engine.pending) item.appendChild(el('span', 'tag', 'новый'));
    if (active && isDirty()) item.appendChild(el('span', 'dot', '•'));
    if (engine.errors.length) item.appendChild(el('span', 'tag err', 'ошибка'));
    if (!engine.pending) item.addEventListener('click', () => selectEngine(engine.id));
    box.appendChild(item);
  });

  if (!items.length) box.appendChild(el('div', 'hint', 'движков нет'));

  const managerItem = $('manager-item');
  managerItem.textContent = '';
  const managerActive = current && current.kind === 'manager';
  const managerButton = el('button', 'list-item' + (managerActive ? ' active' : ''));
  managerButton.type = 'button';
  managerButton.appendChild(el('span', null, 'Пульт (manager.cfg)'));
  if (managerActive && isDirty()) managerButton.appendChild(el('span', 'dot', '•'));
  managerButton.addEventListener('click', selectManager);
  managerItem.appendChild(managerButton);
}

function renderCheck(result) {
  const box = $('check-result');
  box.textContent = '';
  const items = (result.errors || []).map((i) => ({ i, cls: 'err-line' }))
    .concat((result.warnings || []).map((i) => ({ i, cls: 'warn-line' })));
  if (!items.length) {
    box.appendChild(el('div', 'ok-line', 'проблем не найдено'));
    box.hidden = false;
    return;
  }
  items.forEach(({ i, cls }) =>
    box.appendChild(el('div', cls, 'строка ' + i.line + ': ' + i.text)));
  box.hidden = false;
}

function updateRepoButton(text) {
  const repo = readKey(text, 'repo');
  const button = $('btn-repo');
  button.hidden = !repo;
  if (repo) button.href = repo;
}

function selectEngine(id) {
  const engine = engines.find((e) => e.id === id);
  if (!engine) return;
  current = { kind: 'engine', id };
  savedText = engine.text;
  $('text').value = engine.text;
  $('editor-title').textContent = engine.name;
  $('parallel-row').hidden = true;
  $('restart-row').hidden = true;
  $('manager-autostart-row').hidden = true;
  $('regen-hint').hidden = !(readKey(engine.text, 'start') || readKey(engine.text, 'stop'));
  $('check-result').hidden = true;
  hideMsg();
  updateRepoButton(engine.text);
  renderList();
}

function selectManager() {
  current = { kind: 'manager', id: 'manager' };
  api('GET', '/api/manager').then((data) => {
    savedText = data.text;
    $('text').value = data.text;
    $('editor-title').textContent = 'Глобальные настройки пульта';
    $('check-result').hidden = true;
    $('regen-hint').hidden = true;
    hideMsg();

    allowParallel = readKey(data.text, 'allow_parallel') === 'true';
    $('allow-parallel').checked = allowParallel;
    $('manager-autostart').checked = data.autostart === true;
    $('parallel-row').hidden = false;
    $('restart-row').hidden = false;
    $('manager-autostart-row').hidden = false;
    $('btn-repo').hidden = false;
    $('btn-repo').href = MANAGER_REPO;
    renderList();
  }).catch((error) => showMsg(error.message, 'error'));
}

async function reload() {
  try {
    const data = await api('GET', '/api/engines');
    engines = data.engines;
    if (!current || current.kind !== 'engine' ||
        !engines.some((e) => e.id === current.id)) {
      current = engines.length ? { kind: 'engine', id: engines[0].id } : null;
    }
    renderList();
    if (current && current.kind === 'engine') selectEngine(current.id);
    hideTokenCard();
  } catch (error) {
    if (error.status === 401) {
      showTokenCard(token ? 'Токен не подошёл.' : '');
    } else {
      showMsg(error.message, 'error');
    }
  }
}

async function check() {
  if (!current) return;
  hideMsg();
  try {
    const result = await api('POST', '/api/check', { kind: current.kind, text: $('text').value });
    renderCheck(result);
    showMsg(result.ok ? 'блок читается' : 'есть ошибки — сохранение запрещено',
             result.ok ? 'ok' : 'error');
  } catch (error) {
    showMsg(error.message, 'error');
  }
}

async function save() {
  if (!current) return;
  hideMsg();
  const text = $('text').value;

  let method, url, payload;
  if (current.kind === 'manager') {
    method = 'PUT';
    url = '/api/manager';
    payload = { text };
  } else if (current.isNew) {
    method = 'POST';
    url = '/api/engines';
    payload = { id: current.id, text };
  } else {
    method = 'PUT';
    url = '/api/engines/' + current.id;
    payload = { text };
  }

  try {
    const data = await api(method, url, payload);
    savedText = text;
    if (current.isNew) current.isNew = false;
    showMsg('сохранено' + (data.note ? ' — ' + data.note : ''), 'ok');
    renderCheck({ errors: [], warnings: data.warnings || [] });
    if (current.kind === 'manager' && readKey(text, 'token') !== token) {
      token = '';
      localStorage.removeItem(TOKEN_KEY);
      showTokenCard('Токен изменён — войди заново с новым токеном.');
      return;
    }
    await reload();
  } catch (error) {
    if (error.data && error.data.errors) renderCheck(error.data);
    showMsg(error.message, 'error');
  }
}

function revert() {
  $('text').value = savedText;
  $('check-result').hidden = true;
  hideMsg();
  renderList();
}

function addEngine() {
  const id = (prompt('id нового движка (строчная латиница, цифры, дефис):') || '').trim().toLowerCase();
  if (!id) return;
  if (!/^[a-z0-9][a-z0-9_-]{0,63}$/.test(id)) {
    showMsg('id: строчная латиница, цифры, дефис и подчёркивание', 'error');
    return;
  }
  if (engines.some((e) => e.id === id)) {
    showMsg('движок «' + id + '» уже существует', 'error');
    return;
  }
  current = { kind: 'engine', id, isNew: true };
  savedText = '';
  $('text').value = engineTemplate(id);
  $('editor-title').textContent = id + ' — новый, не сохранён';
  $('check-result').hidden = true;
  $('regen-hint').hidden = true;
  $('parallel-row').hidden = true;
  $('restart-row').hidden = true;
  $('manager-autostart-row').hidden = true;
  $('btn-repo').hidden = true;
  hideMsg();
  showMsg('заполни path и port, потом «Сохранить» — файл появится в config/engines/', 'error');
  renderList();
}

async function deleteEngine() {
  if (!current || current.kind !== 'engine') {
    showMsg('сначала выбери движок в списке', 'error');
    return;
  }
  if (!confirm('Удалить файл настроек движка ' + current.id + '?\nДанные движка и модели не трогаются.')) return;
  try {
    await api('DELETE', '/api/engines/' + current.id);
    current = null;
    await reload();
  } catch (error) {
    showMsg(error.message, 'error');
  }
}

async function toggleParallel() {
  const wanted = $('allow-parallel').checked;
  if (wanted) {
    const ok = confirm('Движки делят одну видеокарту: одновременный запуск почти наверняка '
      + 'закончится ошибкой нехватки видеопамяти. Включить режим нескольких движков?');
    if (!ok) { $('allow-parallel').checked = false; return; }
  } else if (allowParallel) {
    if (!confirm('Выключить режим нескольких движков? Если сейчас работают два — один придётся остановить.')) {
      $('allow-parallel').checked = true;
      return;
    }
  }
  allowParallel = wanted;
  $('text').value = setKey($('text').value, 'allow_parallel', wanted ? 'true' : 'false');
  await save();
}

async function toggleManagerAutostart() {
  const wanted = $('manager-autostart').checked;
  if (!wanted && !confirm('Выключить автозапуск пульта?\n\nПри включении компьютера пульт '
    + 'сам не поднимется. Включить обратно: systemctl start iinferences-manager.service')) {
    $('manager-autostart').checked = true;
    return;
  }
  try {
    const data = await api('POST', '/api/manager/autostart', { enabled: wanted });
    showMsg(data.note || 'готово', 'ok');
  } catch (error) {
    $('manager-autostart').checked = !wanted;
    showMsg(error.message, 'error');
  }
}

async function restartManager() {
  if (!confirm('Перезапустить пульт iinferences?\n\nДвижки не трогаются. '
    + 'Страница обновится сама, когда пульт поднимется.')) return;
  showMsg('пульт перезапускается…', 'ok');
  try {
    await api('POST', '/api/manager/restart');
  } catch (error) {
    // Пульт умрёт вместе со своей группой — ответ может не дойти до браузера.
    if (error.status) { showMsg(error.message, 'error'); return; }
  }
  for (let attempt = 0; attempt < 30; attempt += 1) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    try {
      await api('GET', '/api/engines');
      await reload();
      showMsg('пульт поднят', 'ok');
      return;
    } catch (error) {
      if (error.status === 401) { showTokenCard(token ? 'Токен не подошёл.' : ''); return; }
    }
  }
  showMsg('пульт не ответил за 60 секунд — проверь: systemctl status iinferences-manager', 'error');
}

function setKey(text, key, value) {
  const pattern = new RegExp('^(\\s*' + key + '\\s*=\\s*).*$', 'm');
  if (pattern.test(text)) return text.replace(pattern, '$1' + value);
  return text.replace(/\n*$/, '') + '\n' + key + ' = ' + value + '\n';
}

$('token-form').addEventListener('submit', (event) => {
  event.preventDefault();
  token = $('token-input').value.trim();
  if (token) localStorage.setItem(TOKEN_KEY, token);
  $('token-input').value = '';
  reload();
});

$('btn-token').addEventListener('click', () => {
  if (!confirm('Забыть токен в этом браузере?\n\nПульт перестанет пускать команды, '
    + 'пока ты не введёшь токен заново.')) return;
  token = '';
  localStorage.removeItem(TOKEN_KEY);
  showTokenCard('');
  $('token-input').focus();
});

$('btn-check').addEventListener('click', check);
$('btn-save').addEventListener('click', save);
$('btn-revert').addEventListener('click', revert);
$('btn-add').addEventListener('click', addEngine);
$('btn-del').addEventListener('click', deleteEngine);
$('allow-parallel').addEventListener('change', toggleParallel);
$('manager-autostart').addEventListener('change', toggleManagerAutostart);
$('btn-restart').addEventListener('click', restartManager);

$('text').addEventListener('input', renderList);

window.addEventListener('beforeunload', (event) => {
  if (isDirty()) {
    event.preventDefault();
    event.returnValue = '';
  }
});

if (!token) showTokenCard('');
reload();