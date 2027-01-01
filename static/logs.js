// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2027 peacemakerv2

'use strict';

/* iinferences — окно журнала пульта: кнопка «Логи» на обеих страницах
 * показывает и прячет текстовое окно снизу; пока окно открыто, журнал
 * обновляется каждые LOGS_POLL_MS. */

const LOGS_POLL_MS = 4000;

let logsTimer = null;

function logsNode(id) {
  return document.getElementById(id);
}

async function loadLogs() {
  const token = localStorage.getItem('iinferences_token') || '';
  const pre = logsNode('logs-text');
  const atBottom = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 4;
  try {
    const response = await fetch('/api/logs', {
      headers: token ? { 'X-Token': token } : {},
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'HTTP ' + response.status);
    pre.textContent = (data.lines || []).join('\n') || 'журнал пуст';
    if (atBottom) pre.scrollTop = pre.scrollHeight;
  } catch (error) {
    pre.textContent = error.message;
  }
}

function toggleLogs() {
  const box = logsNode('logs-window');
  const open = box.hidden;
  box.hidden = !open;
  logsNode('btn-logs').setAttribute('aria-pressed', String(open));
  logsNode('copy-note').textContent = '';
  if (open) {
    loadLogs();
    logsTimer = setInterval(loadLogs, LOGS_POLL_MS);
  } else {
    clearInterval(logsTimer);
    logsTimer = null;
  }
}

function legacyCopy(text) {
  return new Promise((resolve, reject) => {
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    document.body.appendChild(area);
    area.select();
    const copied = document.execCommand('copy');
    document.body.removeChild(area);
    if (copied) resolve();
    else reject(new Error('буфер недоступен — выдели текст вручную'));
  });
}

/* Пульт слушает 0.0.0.0 по обычному HTTP, а navigator.clipboard работает
 * только в защищённом контексте и может отказать в праве — при любом отказе
 * идёт запасной путь через textarea. */
function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text).catch(() => legacyCopy(text));
  }
  return legacyCopy(text);
}

logsNode('btn-copy-logs').addEventListener('click', () => {
  const note = logsNode('copy-note');
  copyText(logsNode('logs-text').textContent || '').then(() => {
    note.textContent = 'скопировано';
    note.className = 'msg ok';
  }).catch((error) => {
    note.textContent = error.message;
    note.className = 'msg error';
  });
});

logsNode('btn-logs').addEventListener('click', toggleLogs);