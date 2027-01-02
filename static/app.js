// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2027 peacemakerv2

'use strict';

/* iinferences — страница пульта: карточки движков, кнопки, автозапуск,
 * выключение пульта. Карточка показывает ошибку юнита и нечитаемый cfg. */

const POLL_MS = 3000;
const BUSY_POLL_MS = 1000;
const TOKEN_KEY = 'iinferences_token';

let token = localStorage.getItem(TOKEN_KEY) || '';
let timer = null;
let busy = false;

const $ = (id) => document.getElementById(id);

const STATUS_CLASS = {
  stopped: 'st-stopped',
  starting: 'st-starting',
  running: 'st-running',
  stopping: 'st-stopping',
  error: 'st-error',
};

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function headers() {
  return token ? { 'X-Token': token } : {};
}

function showFatal(text) {
  $('fatal').textContent = text;
  $('fatal').hidden = false;
}

function hideFatal() {
  $('fatal').hidden = true;
}

function showTokenCard(message) {
  $('token-card').hidden = false;
  $('cards').hidden = true;
  $('token-error').textContent = message || '';
  $('token-error').hidden = !message;
}

function hideTokenCard() {
  $('token-card').hidden = true;
  $('token-error').hidden = true;
}

async function api(url, method) {
  const response = await fetch(url, { method: method || 'GET', headers: headers() });
  let data = {};
  try {
    data = await response.json();
  } catch (err) {
    data = {};
  }
  if (!response.ok) {
    const error = new Error(data.error || 'HTTP ' + response.status);
    error.status = response.status;
    throw error;
  }
  return data;
}

function metaRow(key, value) {
  const row = el('div', 'meta');
  row.appendChild(el('span', 'k', key));
  row.appendChild(document.createTextNode(value));
  return row;
}

function renderCard(engine, state) {
  const card = el('article', 'card');

  const head = el('div', 'card-head');
  head.appendChild(el('h2', null, engine.name));
  head.appendChild(el('span', 'badge ' + (STATUS_CLASS[engine.status] || ''), engine.status_text));
  card.appendChild(head);

  if (state.allow_parallel) {
    card.appendChild(el('div', 'meta', 'режим нескольких движков включён'));
  }

  card.appendChild(metaRow('Каталог', engine.path || 'не задан'));
  card.appendChild(metaRow('Порт', engine.port || '—'));
  const unitText = !engine.unit ? 'не задан'
    : engine.unit_source === 'found' ? engine.unit + ' (найден в системе)'
    : engine.unit;
  card.appendChild(metaRow('Юнит', unitText));

  if (engine.url) {
    const row = el('div', 'meta');
    row.appendChild(el('span', 'k', 'Адрес'));
    const link = el('a', null, engine.url);
    link.href = engine.url;
    link.target = '_blank';
    link.rel = 'noopener';
    row.appendChild(link);
    if (engine.local_only) row.appendChild(document.createTextNode(' — доступен только на хосте'));
    card.appendChild(row);
  }

  const messageBox = el('div', 'msg');
  messageBox.hidden = true;

  const actions = el('div', 'actions');

  const broken = engine.errors.length > 0 || Boolean(engine.read_error);
  const runBtn = el('button', 'btn primary', 'Запустить');
  runBtn.disabled = engine.running || engine.status === 'starting' || broken;
  runBtn.addEventListener('click', () => operate(engine.id, 'start', messageBox));
  actions.appendChild(runBtn);

  const stopBtn = el('button', 'btn danger', 'Остановить');
  stopBtn.disabled = !engine.running && engine.status !== 'starting';
  stopBtn.addEventListener('click', () => {
    if (!confirm('Остановить ' + engine.name + '?\n\nДвижок освободит видеокарту. '
      + 'Данные и модели не трогаются.')) return;
    operate(engine.id, 'stop', messageBox);
  });
  actions.appendChild(stopBtn);

  const openBtn = el('a', 'btn', 'Открыть');
  if (engine.ready && engine.url) {
    openBtn.href = engine.url;
    openBtn.target = '_blank';
    openBtn.rel = 'noopener';
  } else {
    openBtn.classList.add('disabled');
    openBtn.setAttribute('aria-disabled', 'true');
    openBtn.title = 'ссылка станет активной, когда движок будет готов';
  }
  actions.appendChild(openBtn);

  if (engine.repo) {
    const repoBtn = el('a', 'btn', 'Репозиторий');
    repoBtn.href = engine.repo;
    repoBtn.target = '_blank';
    repoBtn.rel = 'noopener';
    actions.appendChild(repoBtn);
  }
  card.appendChild(actions);
  card.appendChild(messageBox);

  const label = el('label', 'check');
  const box = el('input');
  box.type = 'checkbox';
  box.checked = engine.autostart;
  box.addEventListener('change', () => operate(engine.id, 'autostart', messageBox, box));
  label.appendChild(box);
  label.appendChild(document.createTextNode(' Автозапуск при включении компьютера'));
  card.appendChild(label);

  if (engine.read_error || engine.error || engine.errors.length || engine.warnings.length) {
    const notes = el('div', 'notes');
    if (engine.read_error) notes.appendChild(el('div', 'err-line', engine.read_error));
    if (engine.error) notes.appendChild(el('div', 'err-line', engine.error));
    engine.errors.forEach((item) => notes.appendChild(el('div', 'err-line', 'строка ' + item.line + ': ' + item.text)));
    engine.warnings.forEach((item) => notes.appendChild(el('div', 'warn-line', 'строка ' + item.line + ': ' + item.text)));
    card.appendChild(notes);
  }

  return card;
}

function render(data) {
  const cards = $('cards');
  cards.textContent = '';
  data.engines.forEach((engine) => cards.appendChild(renderCard(engine, data)));
  cards.hidden = data.engines.length === 0;

  const demo = $('banner-demo');
  demo.hidden = !data.demo;
  demo.textContent = 'ДЕМО-РЕЖИМ: состояние движков подставное, настоящих сервисов рядом нет.';

  const parallel = $('banner-parallel');
  parallel.hidden = !data.allow_parallel;
  parallel.textContent = 'Включён режим нескольких движков одновременно. Движки делят одну '
    + 'видеокарту, и одновременный запуск почти наверняка закончится ошибкой нехватки видеопамяти.';

  $('foot').textContent = 'движков в реестре: ' + data.engines.length
    + ' · токен: ' + (token ? 'задан' : 'не задан');
}

async function operate(id, action, messageBox, checkbox) {
  messageBox.hidden = false;
  messageBox.className = 'msg';
  messageBox.textContent = 'выполняется…';
  busy = true;
  try {
    await api('/api/engine/' + id + '/' + action, 'POST');
    messageBox.className = 'msg ok';
    messageBox.textContent = 'готово';
  } catch (error) {
    messageBox.className = 'msg error';
    messageBox.textContent = error.message;
    if (checkbox) checkbox.checked = !checkbox.checked;
  } finally {
    busy = false;
    schedulePoll();
  }
}

function schedulePoll() {
  if (timer) clearTimeout(timer);
  timer = setTimeout(refresh, busy ? BUSY_POLL_MS : POLL_MS);
}

async function refresh() {
  try {
    render(await api('/api/state'));
    hideFatal();
    hideTokenCard();
  } catch (error) {
    if (error.status === 401) {
      showTokenCard(token ? 'Токен не подошёл. Введи токен из config/manager.cfg.' : '');
    } else {
      showFatal(error.message);
    }
  } finally {
    schedulePoll();
  }
}

$('token-form').addEventListener('submit', (event) => {
  event.preventDefault();
  token = $('token-input').value.trim();
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
  $('token-input').value = '';
  refresh();
});

$('btn-shutdown').addEventListener('click', () => {
  if (!confirm('Выключить пульт iinferences?\n\nСтраница перестанет открываться.\n'
    + 'Включить обратно: systemctl start iinferences-manager.service')) return;
  api('/api/manager/shutdown', 'POST').then((data) => {
    if (timer) {
      clearTimeout(timer);
      timer = null;
    }
    showFatal(data.note || 'пульт выключен');
  }).catch((error) => showFatal(error.message));
});

$('btn-poweroff').addEventListener('click', () => {
  if (!confirm('Выключить хост?\n\nВыполнится команда sudo systemctl poweroff — '
    + 'компьютер полностью выключится. Включить обратно — только кнопкой питания.')) return;
  api('/api/host/poweroff', 'POST').then((data) => {
    if (timer) {
      clearTimeout(timer);
      timer = null;
    }
    showFatal(data.note || 'хост выключается');
  }).catch((error) => showFatal(error.message));
});

$('btn-settings').addEventListener('click', () => {
  location.href = '/settings' + (token ? '?token=' + encodeURIComponent(token) : '');
});

if (!token) showTokenCard('');
refresh();