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
  if (open) {
    loadLogs();
    logsTimer = setInterval(loadLogs, LOGS_POLL_MS);
  } else {
    clearInterval(logsTimer);
    logsTimer = null;
  }
}

logsNode('btn-logs').addEventListener('click', toggleLogs);