#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 peacemakerv2
# =====================================================================
# iinferences — менеджер (пульт) управления ИИ-инференс-движками
# Версия файла: 0.21 · 2027-01-02 10:41
#
# Последние правки:
#   0.21 · 2027-01-02 10:41 — кнопки «Выключить пульт» и «Выключить хост» перенесены
#       со страницы пульта на страницу настроек; добавлена кнопка «Перезагрузить хост»:
#       POST /api/host/reboot исполняет sudo -n systemctl reboot так же, как poweroff,
#       без ожидания ответа; sudoers дополнён командой /usr/bin/systemctl reboot.
#   0.20 · 2027-01-02 09:43 — кнопка «Выключить хост» на странице пульта:
#       POST /api/host/poweroff отдаёт sudo -n systemctl poweroff без ожидания
#       (хост умрёт раньше, чем systemctl завершится, как и при перезапуске пульта);
#       sudoers дополнен командой /usr/bin/systemctl poweroff; в --demo-режиме
#       команда отклоняется — хост при демо-проверке не выключается.
#   0.19 · 2027-01-01 21:11 — файл конфигурации самого движка правится из браузера:
#       ключ config_file в блоке движка, GET и PUT /api/engine/<id>/config, действие
#       restart у /api/engine/<id>/restart. На странице настроек у каждой карточки
#       движка — путь к его файлу конфига, кнопки «править», «сохранить» и
#       «перезапуск».
#   0.18 · 2027-01-01 15:22 — GPL-3.0-or-later: SPDX-идентификатор и копирайт
#       добавлены в шапку файла.
#   0.17 · 2027-01-01 14:48 — /settings отдаётся без токена: в странице нет данных,
#       API закрыт, а без токона она показывает карточку входа — как главная.
#       Раньше переход с инструкции давал 401, хотя токен в браузере уже есть.
#   0.16 · 2027-01-01 13:50 — автозапуск пульта из браузера: POST /api/manager/autostart
#       и поле autostart в ответе /api/manager; с карточек убраны две пояснительные
#       надписи про systemd и поле has_stop, которое больше никто не читает.
#   0.15 · 2027-01-01 13:30 — переключение больше не ломается о видеокарту:
#       ожидание освобождения хоста смотрит только на юнит и порт, а состав
#       видеокарты пишется в журнал строкой (на десктопе карту держит Xorg,
#       и условие «VRAM свободна» не выполнялось никогда); в журнал добавлены
#       цепочка переключения, смена состояния движка и его готовность.
#   0.14 · 2027-01-01 11:55 — журнал нажатий: любое обращение к API пишется
#       строкой «метод путь», кроме опроса /api/state и /api/logs; при неудаче
#       переключения движка пишется, что именно держало хост; wait_engine_down
#       берёт юнит через resolve_unit, а не из конфига; маршрут /manual.
#   0.13 · 2027-01-01 11:13 — состояние юнита пишется в журнал только при
#       изменении: опрос каждые 3 с больше не забивает окно «Логи» строками
#       «inactive» и «disabled»; ненулевой код таких команд ошибкой не считается.
#   0.12 · 2027-01-01 10:51 — юнит передаётся в systemctl полным именем с
#       .service: sudo сверяет аргументы точно, а в sudoers имена с суффиксом,
#       поэтому «stop strata» получало отказ «требуется указать пароль» и
#       все кнопки движка не работали; то же для перезапуска пульта.
#   0.11 · 2027-01-01 10:38 — журнал действий: каждая команда systemctl
#       пишется в журнал целиком, с префиксом sudo и кодом возврата, отказ
#       больше не исчезает молча; кнопка движка и её провал пишутся в журнал;
#       перезапуск пульта логирует свою команду. Успех чтения состояния
#       (is-active/is-enabled/status) не пишется — опрос каждые 3 с затопил бы
#       окно «Логи».
#   0.10 · 2027-01-01 09:45 — два бага с хоста: поиск каталогов считал
#       вложенное совпадение (SwarmUI/SwarmUITests внутри SwarmUI) отдельным
#       кандидатом и путь SwarmUI не определял; кнопка «Логи» на обеих
#       страницах — журнал пульта в окне снизу (GET /api/logs, 200 строк).
#   0.9 · 2027-01-01 01:05 — автоопределение каталогов движков: --fill-paths
#       берёт каталог из WorkingDirectory установленного юнита, а без юнита —
#       единственный найденный по имени; при нескольких кандидатах путь не
#       угадывает, а печатает их. Вызывается из install.sh.
#   0.8 · 2026-12-31 18:05 — три критических дыры и шесть багов из сверки:
#       пустой токен больше не открывает пульт (503, запись блока без
#       токена запрещена); sudoers генерируется по фактическим именам
#       юнитов, а не только по iinferences-*; у юнитов движков появилось
#       User=; --print-unit берёт разрешённое имя юнита; кавычки в
#       ExecStart/ExecStop сохраняются через shlex.join; юнит не
#       собирается без path/start; read_error доходит до карточки;
#       токен больше не попадает в журнал запросов; Conflicts учитывает
#       exclusive конкурента; readiness ограничена start_timeout, есть
#       хвост лога юнита на карточке и эскалация к SIGKILL.
#   0.7 · 2026-12-31 16:52 — автоподстановка юнита: resolve_unit() берёт
#       единственный найденный юнит движка, если юнит из конфига не
#       установлен; имена юнитов для Conflicts берутся из неё же.
#       Поиск юнитов кэшируется на 30 с.
#   0.6 · 2026-12-31 16:27 — поиск существующих юнитов: --find-units ищет
#       юниты, стартующие каталоги движков, чтобы не плодить дубли;
#       install.sh не перезаписывает уже установленный юнит (нужен --force).
#   0.5 · 2026-12-31 15:18 — POST /api/manager/shutdown: выключение пульта
#       по кнопке из браузера. Состояние автозапуска берётся из
#       systemctl is-enabled. sudo добавляется только командам, где он нужен.
#   0.4 · 2026-12-31 15:05 — Этап 4 плана: готовность и взаимоисключающий
#       запуск. Готовность через health-эндпоинт, состояние «запускается»,
#       остановка конкурента перед запуском с ожиданием освобождения хоста
#       (юнит, порт, nvidia-smi), файл «что запущено последним».
#   0.3 · 2026-12-31 14:45 — Этап 3 плана: управление systemd.
#       Генерация юнитов и sudoers из конфигов (--regen-units, --print-unit),
#       команды start/stop/autostart через systemctl под мьютексом,
#       состояние юнитов с кэшем 1.5 с.
#   0.2 · 2026-12-31 14:31 — Этап 2 плана: правка настроек из браузера.
#       POST /api/check, POST /api/engines, PUT /api/engines/<id>,
#       DELETE /api/engines/<id>, PUT /api/manager; запись под мьютексом,
#       каждая правка пишется в журнал; токен убран из ответа /api/state.
#   0.1 · 2026-12-31 11:14 — Этап 1 плана: каркас менеджера на stdlib.
#       Парсер текстовых блоков config/*.cfg, HTTP-API состояния,
#       раздача статических страниц.
#
# Зависимости: только стандартная библиотека Python 3.10+.
#
# Запуск (все варианты):
#   1) обычный запуск:
#        python3 server.py
#      эффект: пульт на host/port из config/manager.cfg (по умолчанию 0.0.0.0:7800)
#   2) только для своей машины (не слушать локалку):
#        python3 server.py --host 127.0.0.1
#      эффект: пульт доступен только с этого компьютера
#   3) свой порт:
#        python3 server.py --port 7810
#      эффект: пульт на 7810, остальные настройки из конфига
#   4) демо-режим (движки настоящие, но состояние подставное):
#        python3 server.py --demo
#      эффект: карточки показывают состояния без обращения к хосту,
#              на странице видна пометка «ДЕМО-РЕЖИМ»
#   5) проверить конфиги и выйти:
#        python3 server.py --check
#      эффект: список движков, предупреждения и ошибки парсера в stdout
#   6) пересобрать юниты из текущих конфигов:
#        python3 server.py --regen-units
#      эффект: в systemd/ лежат iinferences-<id>.service,
#              iinferences-manager.service и iinferences-sudoers
#   7) посмотреть юнит движка, не трогая диск:
#        python3 server.py --print-unit strata
#      эффект: текст юнита в stdout
#   8) найти юниты, которые уже стартуют каталоги движков:
#        python3 server.py --find-units
#      эффект: по каждому движку — его unit из конфига, установлен ли он,
#              и какие юниты в системе ссылаются на каталог движка
#   9) определить каталоги движков и вписать найденные:
#        python3 server.py --fill-paths
#      эффект: для движков с пустым path печатает найденный каталог и пишет его
#              в конфиг; при нескольких кандидатах — только печатает список
#  10) запуск под systemd (юнит iinferences-manager.service):
#        ExecStart=/usr/bin/python3 /home/user/iinferences/server.py
#      эффект: то же, что вариант 1, логи в journal
# =====================================================================

import argparse
import getpass
import json
import logging
import mimetypes
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
CONFIG_DIR = BASE / "config"
ENGINES_DIR = CONFIG_DIR / "engines"
STATIC_DIR = BASE / "static"
MANAGER_CFG = CONFIG_DIR / "manager.cfg"

MANAGER_DEFAULTS = {
    "port": "7800",
    "host": "0.0.0.0",
    "public_host": "127.0.0.1",
    "token": "",
    "allow_parallel": "false",
    "state_file": "config/state.json",
}

ENGINE_DEFAULTS = {
    "name": "",
    "path": "",
    "config_file": "",
    "repo": "",
    "start": "",
    "stop": "",
    "host": "127.0.0.1",
    "port": "",
    "health": "",
    "unit": "",
    "autostart": "false",
    "exclusive": "true",
    "start_timeout": "120",
}

MANAGER_KEYS = set(MANAGER_DEFAULTS)
ENGINE_KEYS = set(ENGINE_DEFAULTS)
REQUIRED_KEYS = ("name", "path")

LOCK = threading.Lock()
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
ENGINE_PATH_RE = re.compile(r"^/api/engines/([a-z0-9][a-z0-9_-]{0,63})$")
ENGINE_ACTION_RE = re.compile(r"^/api/engine/([a-z0-9][a-z0-9_-]{0,63})/(start|stop|restart|autostart)$")
ENGINE_CONFIG_RE = re.compile(r"^/api/engine/([a-z0-9][a-z0-9_-]{0,63})/config$")
POLL_PATHS = frozenset(("/api/state", "/api/logs"))
MAX_CONFIG_BYTES = 1024 * 1024
log = logging.getLogger("iinferences")

LOG_BUFFER_LIMIT = 200
LOG_BUFFER = deque(maxlen=LOG_BUFFER_LIMIT)


class LogBufferHandler(logging.Handler):
    """Копия журнала в памяти: окно «Логи» на страницах читает её через /api/logs."""

    def emit(self, record):
        LOG_BUFFER.append(self.format(record))


_buffer_handler = LogBufferHandler()
_buffer_handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", datefmt="%H:%M:%S"))
log.addHandler(_buffer_handler)


def check_text(text, kind):
    """Проверка блока без записи. Возвращает (warnings, errors)."""
    known = ENGINE_KEYS if kind == "engine" else MANAGER_KEYS
    defaults = ENGINE_DEFAULTS if kind == "engine" else MANAGER_DEFAULTS
    params, lines, warnings = parse_block(text, known)
    for key, value in defaults.items():
        params.setdefault(key, value)
    errors, extra = validate_block(params, lines, kind)
    return warnings + extra, errors


def write_block(path, text, what):
    """Пишет блок на диск под мьютексом. Ошибки валидации — не пишем."""
    kind = "manager" if path == MANAGER_CFG else "engine"
    warnings, errors = check_text(text, kind)
    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings}
    with LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    log.info("%s: %s", path.name, what)
    return {"ok": True, "errors": [], "warnings": warnings}


def parse_block(text, known_keys):
    """Разбирает блок 'ключ = значение'.

    Возвращает (params, lines, warnings): params — значения, lines — номер
    строки каждого ключа, warnings — список {line, text}.
    """
    params, lines, warnings = {}, {}, []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" not in line:
            warnings.append({"line": n, "text": "строка без '=' — пропущена"})
            continue
        key, _, value = line.partition("=")
        key = key.strip().lower()
        value = value.strip()
        if key not in known_keys:
            warnings.append({"line": n, "text": "неизвестный параметр '%s' — проигнорирован" % key})
            continue
        params[key] = value
        lines[key] = n
    return params, lines, warnings


def validate_block(params, lines, kind):
    """Возвращает (errors, warnings) — список {line, text}."""
    errors, warnings = [], []

    def err(key, text):
        errors.append({"line": lines.get(key, 0), "text": text})

    if kind == "engine":
        for key in REQUIRED_KEYS:
            if not params.get(key):
                err(key, "обязательный параметр '%s' не задан" % key)
        port = params.get("port", "")
        if port and (not port.isdigit() or not 1 <= int(port) <= 65535):
            err("port", "port '%s' — нужно целое число 1–65535" % port)
        for key in ("autostart", "exclusive"):
            value = params.get(key, "")
            if value and value not in ("true", "false"):
                err(key, "%s='%s' — нужно true или false" % (key, value))
        timeout = params.get("start_timeout", "")
        if timeout and (not timeout.isdigit() or not 10 <= int(timeout) <= 1800):
            err("start_timeout", "start_timeout='%s' — нужно целое число 10–1800" % timeout)
        path = params.get("path", "")
        if path and not Path(path).is_dir():
            warnings.append({"line": lines.get("path", 0), "text": "каталог '%s' не найден" % path})
    else:
        port = params.get("port", "")
        if port and (not port.isdigit() or not 1 <= int(port) <= 65535):
            err("port", "port '%s' — нужно целое число 1–65535" % port)
        value = params.get("allow_parallel", "")
        if value and value not in ("true", "false"):
            err("allow_parallel", "allow_parallel='%s' — нужно true или false" % value)
        # Пульт слушает 0.0.0.0, поэтому без токена он открыт всей локалке.
        if not params.get("token"):
            err("token", "token обязателен — пульт слушает 0.0.0.0, заполни token")

    return errors, warnings


def read_block(path, kind):
    """Читает один cfg-файл. Битый файл не роняет менеджер."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return {"text": "", "params": {}, "lines": {}, "warnings": [], "errors": [],
                "read_error": "файл не читается: %s" % exc}
    known = ENGINE_KEYS if kind == "engine" else MANAGER_KEYS
    params, lines, warnings = parse_block(text, known)
    defaults = ENGINE_DEFAULTS if kind == "engine" else MANAGER_DEFAULTS
    for key, value in defaults.items():
        params.setdefault(key, value)
    errors, extra = validate_block(params, lines, kind)
    return {"text": text, "params": params, "lines": lines,
            "warnings": warnings + extra, "errors": errors, "read_error": None}


def load_manager():
    if MANAGER_CFG.exists():
        data = read_block(MANAGER_CFG, "manager")
    else:
        data = {"text": "", "params": dict(MANAGER_DEFAULTS), "lines": {},
                "warnings": [{"line": 0, "text": "config/manager.cfg отсутствует — используются значения по умолчанию"}],
                "errors": [], "read_error": None}
    data["id"] = "manager"
    return data


def load_engines():
    engines = []
    if ENGINES_DIR.is_dir():
        for path in sorted(ENGINES_DIR.glob("*.cfg")):
            data = read_block(path, "engine")
            engines.append(dict(data, id=path.stem))
    return engines


def engine_config_file(engine):
    """Файл конфигурации самого движка — путь из ключа config_file.

    Возвращает (path, error): path пустой, если ключ не задан или файла нет.
    Файл должен уже существовать: пульт правит конфиг движка, а не создаёт его.
    """
    raw = engine["params"].get("config_file", "").strip()
    if not raw:
        return None, "у движка не задан путь к файлу конфига — заполни config_file"
    target = Path(raw).expanduser()
    if not target.is_file():
        return None, "файл конфига не найден: %s" % target
    return target, ""


def port_open(port, timeout=1.0):
    if not port:
        return False
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout):
            return True
    except (OSError, ValueError):
        return False


def engine_url(params, manager):
    port = params.get("port", "")
    if not port:
        return ""
    host = manager["params"].get("public_host") or "127.0.0.1"
    return "http://%s:%s" % (host, port)


def engine_state(engine, manager, demo):
    params = engine["params"]
    state = {
        "id": engine["id"],
        "name": params.get("name") or engine["id"],
        "running": False,
        "status": "stopped",
        "status_text": "не запущен",
        "url": engine_url(params, manager),
        "local_only": params.get("host") == "127.0.0.1",
        "repo": params.get("repo", ""),
        "autostart": params.get("autostart") == "true",
        "exclusive": params.get("exclusive") == "true",
        "port": params.get("port", ""),
        "path": params.get("path", ""),
        "unit": params.get("unit", ""),
        "unit_source": "",
        "read_error": engine.get("read_error") or "",
        "ready": False,
        "error": "",
        "warnings": engine["warnings"],
        "errors": engine["errors"],
    }
    # Файл не читается — это не «движок обычный», а «настройки недоступны».
    if engine.get("read_error"):
        state["status"] = "error"
        state["status_text"] = "настройки не читаются"
        state["error"] = engine["read_error"]
        return state
    if engine["errors"]:
        state["status"] = "error"
        state["status_text"] = "настройки не читаются"
        state["error"] = "; ".join(e["text"] for e in engine["errors"])
        return state
    if demo:
        # Этап 1: настоящих движков рядом нет, состояние подставляется.
        if engine["id"] == "strata":
            state.update(running=True, status="running", status_text="работает", ready=True)
        return state
    unit, unit_source = resolve_unit(engine)
    state["unit"] = unit
    state["unit_source"] = unit_source
    if unit:
        status = unit_status(unit)
    else:
        process = BACKGROUND.get(engine["id"])
        status = "running" if process and process.poll() is None else "stopped"

    # «процесс жив» ≠ «сервис готов»: готовность определяем опросом (п. 2.3 плана)
    ready = bool(params.get("port")) and engine_ready(engine)
    if status == "running" and params.get("port") and not ready:
        status = "starting"
    if unit:
        state["autostart"] = unit_enabled(unit)

    state["status"] = status
    state["ready"] = ready
    state["status_text"] = {"running": "работает", "starting": "запускается",
                            "stopping": "останавливается", "stopped": "не запущен",
                            "error": "ошибка"}.get(status, status)
    state["running"] = status == "running"
    if status == "error":
        state["error"] = "юнит %s в состоянии failed: %s" % (unit, unit_log_tail(unit) or unit)
    elif status == "starting" and started_too_long(engine):
        state["status"] = "error"
        state["status_text"] = "ошибка"
        state["error"] = ("движок не готов за %s с: %s"
                          % (readiness_limit(engine), unit_log_tail(unit) or unit))
    return state


PUBLIC_MANAGER_KEYS = [k for k in MANAGER_DEFAULTS if k != "token"]

UNIT_DIR = BASE / "systemd"
MANAGER_UNIT = "iinferences-manager"
CACHE_TTL = 1.5
STATE_CACHE = {"at": 0.0, "data": None}
BACKGROUND = {}
HTTPD = None
STARTED_AT = {}


def split_command(text):
    """Строка команды в список аргументов; конвейеры и подстановки не разборются."""
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def resolve_command(path, command):
    """./script.sh -> абсолютный путь: в ExecStart относительных путей нет.

    Разделитель всегда POSIX: юниты собираются для Linux-хоста.
    """
    parts = split_command(command)
    if parts and not parts[0].startswith("/"):
        parts[0] = str(PurePosixPath(path) / parts[0])
    return parts


def render_units(engines, allow_parallel, user=""):
    """Тексты юнитов движков: {имя юнита: содержимое}.

    Имя берётся из resolve_unit: если юнит для движка уже установлен,
    генерируется файл с его именем, а установщик его не перезаписывает.
    Юнит без path или start не собирается: systemd не принимает пустые
    WorkingDirectory= и ExecStart=, а движок всё равно не запустится.
    """
    resolved = []
    for engine in engines:
        unit, _ = resolve_unit(engine)
        if not unit:
            continue
        params = engine["params"]
        if not params.get("path") or not params.get("start"):
            log.warning("движок %s: юнит %s не собран — не задан path или start",
                        engine["id"], unit)
            continue
        resolved.append((engine, unit))

    result = {}
    for engine, unit in resolved:
        params = engine["params"]
        path = params.get("path", "")
        lines = [
            "# generated from config/engines/%s.cfg — правь конфиг, не этот файл" % engine["id"],
            "[Unit]",
            "Description=iinferences: %s" % (params.get("name") or unit),
            "After=network-online.target",
            "Wants=network-online.target",
        ]
        if params.get("exclusive") == "true" and not allow_parallel:
            rivals = [name for rival, name in resolved
                      if name != unit and rival["params"].get("exclusive") == "true"]
            if rivals:
                lines.append("Conflicts=%s" % " ".join(rivals))
        lines += [
            "",
            "[Service]",
            "Type=simple",
        ]
        # Без User= системный юнит стартует от root и плодит root-файлы
        # в каталоге движка и в ~/.config пользователя.
        if user:
            lines.append("User=%s" % user)
        lines += [
            "WorkingDirectory=%s" % path,
            "ExecStart=%s" % shlex.join(resolve_command(path, params.get("start", ""))),
        ]
        if params.get("stop"):
            lines.append("ExecStop=%s" % shlex.join(resolve_command(path, params["stop"])))
        lines += [
            "Restart=on-failure",
            "RestartSec=10",
            # 90 с на все движки: Strata освобождает page-locked RAM дольше обычного таймаута
            "TimeoutStopSec=90",
            "KillMode=control-group",
            "StandardOutput=journal",
            "StandardError=journal",
            "",
            "[Install]",
            "WantedBy=multi-user.target",
            "",
        ]
        result[unit] = "\n".join(lines)
    return result


def render_manager_unit(user):
    return "\n".join([
        "# generated — правь config/manager.cfg и пересобирай: install.sh --regen-units",
        "[Unit]",
        "Description=iinferences: пульт управления движками",
        "After=network-online.target",
        "Wants=network-online.target",
        "",
        "[Service]",
        "Type=simple",
        "User=%s" % user,
        "WorkingDirectory=%s" % BASE,
        "ExecStart=/usr/bin/python3 %s" % (BASE / "server.py"),
        "Restart=on-failure",
        "RestartSec=5",
        "StandardOutput=journal",
        "StandardError=journal",
        "",
        "[Install]",
        "WantedBy=multi-user.target",
        "",
    ])


SUDO_ACTIONS = ("start", "stop", "restart", "enable", "disable", "is-active", "status")


def render_sudoers(user, units=()):
    """Точечные права: systemctl над юнитами, которые реально используются,
    плюс poweroff и reboot хоста для кнопок на странице настроек.

    wildcard iinferences-*.service не накрывает юнит с чужим именем: движок
    может переиспользовать уже установленный вручную strata.service, и тогда
    sudo -n systemctl start strata получает отказ и кнопка отдаёт 500.
    """
    names = sorted({name for name in units if name} | {MANAGER_UNIT})
    commands = ["/usr/bin/systemctl %s %s.service" % (action, name)
                for name in names for action in SUDO_ACTIONS]
    commands.append("/usr/bin/systemctl poweroff")
    commands.append("/usr/bin/systemctl reboot")
    return "\n".join([
        "# iinferences: точечные права — systemctl над юнитами пульта и движков плюс poweroff и reboot хоста",
        "# проверять перед записью: visudo -c -f /etc/sudoers.d/iinferences",
        "Cmnd_Alias IINFERENCES = %s" % ", ".join(commands),
        "%s ALL=(root) NOPASSWD: IINFERENCES" % user,
        "",
    ])


def used_units(engines):
    """Имена юнитов, которые реально будут использоваться — для sudoers."""
    return [resolve_unit(engine)[0] for engine in engines]


UNIT_SEARCH_DIRS = (
    Path("/etc/systemd/system"),
    Path("/run/systemd/system"),
    Path("/lib/systemd/system"),
    Path("/usr/lib/systemd/system"),
)

FOUND_TTL = 30.0
_FOUND_CACHE = {}


def find_units_for(path):
    """Ищет юниты, которые стартуют каталог движка.

    Нужны, чтобы не плодить дубли: если юнит для движка уже есть,
    его надо переиспользовать, а не создавать новый. Результат кэшируется:
    скан всех юнитов-systemd дорогой, а состояние опрашивается часто.
    """
    if not path:
        return []
    cached = _FOUND_CACHE.get(path)
    if cached and time.time() - cached[0] < FOUND_TTL:
        return cached[1]

    found = []
    for directory in UNIT_SEARCH_DIRS:
        if not directory.is_dir():
            continue
        for unit in sorted(directory.glob("*.service")):
            try:
                text = unit.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if path in text and unit.stem not in found:
                found.append(unit.stem)

    _FOUND_CACHE[path] = (time.time(), found)
    return found


def unit_installed(unit):
    """Есть ли юнит уже установленный в системе."""
    if not unit:
        return False
    for directory in UNIT_SEARCH_DIRS:
        if (directory / (unit + ".service")).is_file():
            return True
    return False


def resolve_unit(engine):
    """Юнит движка: из конфига, а если он не установлен — единственный найденный.

    Возвращает (имя юнита, источник): "config" — как записано в конфиге
    (пустая строка, если юнита нет и находить нечего), "found" — подставлен
    единственный найденный.
    """
    unit = engine["params"].get("unit", "")
    if unit and unit_installed(unit):
        return unit, "config"
    found = find_units_for(engine["params"].get("path", ""))
    if len(found) == 1:
        return found[0], "found"
    return unit, "config"


SEARCH_ROOTS = (Path("/home"), Path("/opt"), Path("/srv"), Path("/usr/local"))
SEARCH_DEPTH = 4


def working_directory_of(unit_path):
    """WorkingDirectory из файла юнита."""
    try:
        text = unit_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    for line in text.splitlines():
        if line.strip().startswith("WorkingDirectory="):
            return line.split("=", 1)[1].strip()
    return ""


def unit_directories(engine_id):
    """Каталоги из установленных юнитов, имя которых относится к движку.

    Ищем по имени юнита, а не по каталогу движка: каталога в конфиге может
    и не быть — это как раз тот случай, когда путь надо определить.
    """
    needle = engine_id.lower()
    found = set()
    for directory in UNIT_SEARCH_DIRS:
        if not directory.is_dir():
            continue
        for unit in sorted(directory.glob("*.service")):
            if needle not in unit.stem.lower():
                continue
            workdir = working_directory_of(unit)
            if workdir and Path(workdir).is_dir() and needle in workdir.lower():
                found.add(workdir)
    return sorted(found)


def search_engine_dirs(engine_id):
    """Каталоги, имя которых содержит id движка. Только чтение.

    Сверяем имя, а не весь путь: иначе в кандидаты попадают все подкаталоги
    движка (ComfyUI, venv, Models) — у SwarmUI их больше сотни, и путь
    никогда не считается единственным. Вложенное совпадение (SwarmUI/SwarmUITests
    внутри SwarmUI) — подкаталог установки, а не вторая установка: не считаем
    его кандидатом, иначе путь никогда не считается единственным.
    """
    needle = engine_id.lower()
    found = set()
    for root in SEARCH_ROOTS:
        if not root.is_dir():
            continue
        base = len(root.parts)
        for current, dirs, _ in os.walk(root):
            depth = len(Path(current).parts) - base
            if depth > SEARCH_DEPTH:
                dirs[:] = []
                continue
            # скрытые каталоги и node_modules — не установочные каталоги движков
            dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
            if needle in Path(current).name.lower():
                found.add(current)
    paths = sorted(found)
    parts_of = {p: Path(p).parts for p in paths}
    return [p for p in paths
            if not any(q != p and len(parts_of[q]) < len(parts_of[p])
                       and parts_of[q] == parts_of[p][:len(parts_of[q])]
                       for q in paths)]


def detect_path(engine):
    """Каталог движка, когда в конфиге он пуст.

    Сначала берём WorkingDirectory установленного юнита — это точный путь.
    Потом поиск по имени каталогов, и только единственный результат: при
    нескольких кандидатах путь не угадываем, иначе пульт стартует не тот.
    Возвращает (путь, источник, кандидаты).
    """
    engine_id = engine["id"]
    candidates = unit_directories(engine_id)
    if len(candidates) == 1:
        return candidates[0], "unit", candidates
    candidates = search_engine_dirs(engine_id)
    if len(candidates) == 1:
        return candidates[0], "search", candidates
    return "", ("ambiguous" if candidates else "none"), candidates


def set_block_key(path, key, value):
    """Меняет значение одного ключа в cfg-файле, не трогая остальное."""
    text = path.read_text(encoding="utf-8")
    # [ \t] вместо \s: \s съедает перевод строки, и значение уезжает на следующую строку
    pattern = re.compile(r"^([ \t]*" + re.escape(key) + r"[ \t]*=[ \t]*)(.*)$", re.MULTILINE)
    if pattern.search(text):
        def replace(match):
            prefix = match.group(1)
            if not prefix.endswith((" ", "\t")):
                prefix += " "
            return prefix + value
        text = pattern.sub(replace, text, count=1)
    else:
        text = text.rstrip("\n") + "\n%s = %s\n" % (key, value)
    path.write_text(text, encoding="utf-8")


def current_user():
    """От какого пользователя запускать юниты; на хосте это держатель проекта."""
    try:
        return getpass.getuser()
    except Exception:
        return "root"


def regen_units():
    """Собирает юниты и sudoers из текущих конфигов в каталог systemd/."""
    user = current_user()
    engines = load_engines()
    manager = load_manager()
    allow_parallel = manager["params"].get("allow_parallel") == "true"

    UNIT_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in render_units(engines, allow_parallel, user).items():
        target = UNIT_DIR / (name + ".service")
        target.write_text(text, encoding="utf-8")
        written.append(target.name)
    for filename, text in ((MANAGER_UNIT + ".service", render_manager_unit(user)),
                           ("iinferences-sudoers", render_sudoers(user, used_units(engines)))):
        target = UNIT_DIR / filename
        target.write_text(text, encoding="utf-8")
        written.append(filename)
    log.info("пересобраны юниты: %s", ", ".join(written))
    return written


ROOT_ACTIONS = {"start", "stop", "restart", "enable", "disable"}
READ_ACTIONS = {"is-active", "is-enabled", "status"}
SYSTEMCTL = shutil.which("systemctl") or "systemctl"
LAST_READ_STATE = {}


def unit_name(unit):
    """Полное имя юнита с суффиксом .service.

    sudo сверяет аргументы команды точно, а в sudoers имена записаны с
    суффиксом: «stop strata» не совпадает со «stop strata.service» и
    получает отказ «требуется указать пароль».
    """
    if not unit or unit.endswith(".service"):
        return unit
    return unit + ".service"


def systemctl(*args, timeout=60):
    """systemctl списком аргументов, без shell=True.

    sudo добавляется только там, где он реально нужен: чтение состояния
    (is-active, is-enabled, status) работает и без root.

    Команды чтения состояния пульт дёргает каждые 3 с, поэтому в журнал
    уходит только изменение состояния — иначе окно «Логи» забито одинаковыми
    строками. Ненулевой код здесь не ошибка: 3 — это inactive, 1 — disabled.
    """
    if len(args) > 1:
        args = (args[0], unit_name(args[1])) + args[2:]
    command = [SYSTEMCTL] + list(args)
    action = args[0] if args else ""
    if action in ROOT_ACTIONS and hasattr(os, "geteuid") and os.geteuid() != 0:
        command = ["sudo", "-n"] + command
    line = " ".join(command)
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        log.error("systemctl не найден: %s", line)
        return {"ok": False, "error": "systemctl не найден — пульт запущен не на Linux-хосте"}
    except subprocess.TimeoutExpired:
        log.error("systemctl не ответил за %d с: %s", timeout, line)
        return {"ok": False, "error": "systemctl не ответил за %d секунд" % timeout}
    except OSError as exc:
        log.error("systemctl не запустился: %s — %s", exc, line)
        return {"ok": False, "error": "systemctl не запустился: %s" % exc}
    if action in READ_ACTIONS:
        state = (result.returncode, result.stdout.strip(), result.stderr.strip())
        if LAST_READ_STATE.get(line) != state:
            LAST_READ_STATE[line] = state
            log.info("%s — %s", line, state[1] or state[2] or "код %d" % state[0])
    elif result.returncode != 0:
        log.error("%s — код %d: %s", line, result.returncode,
                  result.stderr.strip() or result.stdout.strip() or "без сообщения")
    elif action in ROOT_ACTIONS:
        log.info("выполнено: %s", line)
    return {"ok": result.returncode == 0, "code": result.returncode,
            "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def start_engine(engine):
    unit, _ = resolve_unit(engine)
    if unit:
        note_started(engine["id"])
        result = systemctl("start", unit)
        if result["ok"]:
            log.info("юнит %s запущен", unit)
        return result
    command = engine["params"].get("start")
    if not command:
        return {"ok": False, "error": "у движка не задан ни unit, ни start"}
    path = engine["params"].get("path", "")
    parts = resolve_command(path, command)
    try:
        process = subprocess.Popen(parts, cwd=path,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
    except OSError as exc:
        return {"ok": False, "error": "не удалось запустить: %s" % exc}
    BACKGROUND[engine["id"]] = process
    note_started(engine["id"])
    log.info("движок %s запущен командой %s (pid %d)", engine["id"], " ".join(parts), process.pid)
    return {"ok": True}


def stop_engine(engine):
    STARTED_AT.pop(engine["id"], None)
    unit, _ = resolve_unit(engine)
    if unit:
        result = systemctl("stop", unit)
        if result["ok"]:
            log.info("юнит %s остановлен", unit)
        return result
    command = engine["params"].get("stop")
    if command:
        parts = resolve_command(engine["params"].get("path", ""), command)
        try:
            subprocess.run(parts, cwd=engine["params"].get("path", ""), timeout=90)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.warning("штатная остановка %s не сработала: %s", engine["id"], exc)
    process = BACKGROUND.pop(engine["id"], None)
    if process and process.poll() is None:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
        except OSError as exc:
            return {"ok": False, "error": "не удалось остановить процесс: %s" % exc}
        # Виснет — добиваем: п. 6.4 плана, иначе процесс остаётся с видеокартой.
        deadline = time.time() + 15
        while process.poll() is None and time.time() < deadline:
            time.sleep(0.5)
        if process.poll() is None:
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                log.warning("движок %s не остановился за 15 с — добил сигналом KILL",
                            engine["id"])
            except OSError:
                pass
        else:
            log.info("движок %s остановлен сигналом", engine["id"])
    return {"ok": True}


def set_autostart(engine, enabled, engines, allow_parallel):
    unit, _ = resolve_unit(engine)
    if not unit:
        return {"ok": False, "error": "у движка не задан unit — автозапуск недоступен"}
    result = systemctl("enable" if enabled else "disable", unit)
    if result["ok"] and enabled and not allow_parallel:
        for other in engines:
            other_unit, _ = resolve_unit(other)
            if other_unit and other_unit != unit:
                systemctl("disable", other_unit)
    if result["ok"]:
        log.info("автозапуск %s: %s", unit, "включён" if enabled else "выключен")
    return result


def manager_autostart():
    """Стоит ли пульт в автозапуске — источник истины systemd, а не конфиг."""
    return systemctl("is-enabled", MANAGER_UNIT, timeout=10).get("stdout", "") == "enabled"


def set_manager_autostart(enabled):
    result = systemctl("enable" if enabled else "disable", MANAGER_UNIT)
    if result["ok"]:
        log.info("автозапуск пульта: %s", "включён" if enabled else "выключен")
    return result


def unit_status(unit):
    if not unit:
        return "stopped"
    result = systemctl("is-active", unit, timeout=10)
    text = result.get("stdout", "")
    if text == "active":
        return "running"
    if text == "activating":
        return "starting"
    if text == "deactivating":
        return "stopping"
    if text == "failed":
        return "error"
    return "stopped"


def unit_enabled(unit):
    """Стоит ли юнит в автозапуске — источник истины systemd, а не конфиг."""
    if not unit:
        return False
    result = systemctl("is-enabled", unit, timeout=10)
    return result.get("stdout", "") == "enabled"


def engine_ready(engine, timeout=2):
    """Готовность движка: health-эндпоинт, а если он не задан — открытый порт."""
    params = engine["params"]
    port = params.get("port", "")
    if not port:
        return False
    health = params.get("health", "")
    if not health:
        return port_open(port, timeout)
    try:
        with urlopen("http://127.0.0.1:%s%s" % (port, health), timeout=timeout) as response:
            return response.status == 200
    except Exception:
        return False


def readiness_limit(engine):
    """Сколько секунд ждать готовность движка — из start_timeout (п. 6.2 плана)."""
    try:
        return int(engine["params"].get("start_timeout") or ENGINE_DEFAULTS["start_timeout"])
    except ValueError:
        return int(ENGINE_DEFAULTS["start_timeout"])


def note_started(engine_id):
    STARTED_AT[engine_id] = time.time()


def started_too_long(engine):
    """Прошёл ли весь отведённый движком срок готовности."""
    started = STARTED_AT.get(engine["id"])
    return bool(started) and time.time() - started > readiness_limit(engine)


def unit_log_tail(unit, lines=6):
    """Последние строки юнита — чтобы видеть ошибку карточкой, а не по SSH."""
    if not unit:
        return ""
    result = systemctl("status", unit, "--no-pager", "-n", str(lines), timeout=10)
    text = (result.get("stdout") or result.get("stderr") or "").strip()
    if not text:
        return ""
    return " / ".join(text.splitlines()[-3:])


def vram_apps():
    """Процессы на видеокарте: строки «pid, имя, память» из nvidia-smi."""
    try:
        result = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,name,used_memory",
                                "--format=csv,noheader"],
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def wait_engine_down(engine, timeout=40):
    """Ждём освобождения хоста: юнит неактивен, порт закрыт.

    Видеокарту не ждём: процесс движка уходит вместе с группой юнита, а на
    десктопе карту держит Xorg — условие «VRAM свободна» не выполняется
    никогда и ломало переключение. Состояние карты пишем в журнал.
    """
    port = engine["params"].get("port", "")
    unit, _ = resolve_unit(engine)
    apps = vram_apps()
    log.info("ожидание хоста: юнит %s, порт %s; на видеокарте: %s",
             unit or "—", port or "—", ", ".join(apps) or "пусто")
    deadline = time.time() + timeout
    reason = ""
    while time.time() < deadline:
        if unit and unit_status(unit) != "stopped":
            reason = "юнит %s ещё не остановлен" % unit
        elif port and port_open(port):
            reason = "порт %s ещё открыт" % port
        else:
            log.info("хост свободен")
            return True
        time.sleep(1)
    log.error("хост не освободился за %d с: %s", timeout, reason or "причина не известна")
    return False


def start_with_exclusion(engine, engines, allow_parallel):
    """Запуск с предварительной остановкой конкурента (п. 3.2 плана)."""
    if allow_parallel:
        log.info("режим нескольких движков: запускаю %s, конкурентов не трогаю", engine["id"])
        return start_engine(engine)

    manager = load_manager()
    for rival in engines:
        if rival["id"] == engine["id"] or rival["params"].get("exclusive") != "true":
            continue
        if not engine_state(rival, manager, False)["running"]:
            continue
        log.info("конкурент %s работает — останавливаю, чтобы запустить %s",
                 rival["id"], engine["id"])
        result = stop_engine(rival)
        if not result["ok"]:
            error = result.get("error") or result.get("stderr") or ""
            log.error("не удалось остановить %s: %s", rival["id"], error)
            return {"ok": False, "error": "не удалось остановить %s: %s" % (rival["id"], error)}
        if not wait_engine_down(rival):
            return {"ok": False,
                    "error": "%s не освободил хост за отведённое время — остановка зависла; "
                             "посмотри journalctl -u %s" % (rival["id"], rival["params"].get("unit"))}
        log.info("конкурент %s остановлен и освободил хост", rival["id"])

    return start_engine(engine)


def write_state_file(manager, engine_id):
    """Файл «что было запущено последним» — для диагностики."""
    name = manager["params"].get("state_file") or MANAGER_DEFAULTS["state_file"]
    path = (BASE / name) if not Path(name).is_absolute() else Path(name)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"last_started": engine_id,
                                    "at": time.strftime("%Y-%m-%d %H:%M:%S")},
                                   ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        log.warning("не удалось записать %s: %s", path, exc)


LAST_STATUS = {}


def note_status(engine_id, status_text):
    """Смена состояния движка — строка в журнал, иначе переключение не видно.

    Состояние пересобирается каждые 1,5 с, поэтому пишем только изменение.
    """
    if LAST_STATUS.get(engine_id) != status_text:
        LAST_STATUS[engine_id] = status_text
        log.info("движок %s: %s", engine_id, status_text)


def build_state(demo=False):
    now = time.time()
    if not demo and STATE_CACHE["data"] is not None and now - STATE_CACHE["at"] < CACHE_TTL:
        return STATE_CACHE["data"]

    manager = load_manager()
    engines = load_engines()
    states = []
    for engine in engines:
        state = engine_state(engine, manager, demo)
        note_status(engine["id"], state["status_text"])
        states.append(state)
    data = {
        "manager": {k: manager["params"].get(k, MANAGER_DEFAULTS[k]) for k in PUBLIC_MANAGER_KEYS},
        "manager_warnings": manager["warnings"],
        "allow_parallel": manager["params"].get("allow_parallel") == "true",
        "demo": demo,
        "engines": states,
    }
    if not demo:
        STATE_CACHE.update(at=now, data=data)
    return data


def invalidate_state():
    STATE_CACHE.update(at=0.0, data=None)


class Handler(BaseHTTPRequestHandler):
    server_version = "iinferences/0.7"
    demo = False

    def log_message(self, fmt, *args):
        # Токен из ?token= в журнал не пишем: юниты пишут в journal, а его читают.
        sys.stderr.write("%s - %s %s\n" % (self.address_string(), self.command,
                                           self.path.split("?", 1)[0]))

    # -- служебное ----------------------------------------------------
    def _send(self, code, body, content_type):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, payload):
        self._send(code, json.dumps(payload, ensure_ascii=False), "application/json; charset=utf-8")

    def _token_state(self):
        """'ok' — токен совпал, 'missing' — в конфиге его нет, 'wrong' — не совпал.

        Пустой токен не означает «доступ открыт»: пульт слушает 0.0.0.0,
        и без токена команды исполняются из локальной сети. Исключение —
        --demo: хоста рядом нет, подставное состояние locally.
        """
        token = load_manager()["params"].get("token", "")
        if not token:
            return "ok" if self.demo else "missing"
        given = self.headers.get("X-Token", "")
        if not given:
            given = parse_qs(urlparse(self.path).query).get("token", [""])[0]
        return "ok" if given == token else "wrong"

    def _require_token(self):
        state = self._token_state()
        if state == "ok":
            return True
        if state == "missing":
            self._json(503, {"ok": False,
                             "error": "токен не задан: заполни token в config/manager.cfg "
                                      "или поставь пульт через install.sh"})
        else:
            self._json(401, {"ok": False, "error": "нужен токен: заголовок X-Token или ?token="})
        return False

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return {}
        if not length:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    # -- маршруты -----------------------------------------------------
    def _log_request(self, method, path):
        """Журнал нажатий: любое обращение к API, кроме опроса состояния.

        /api/state и /api/logs приходят каждые 3-4 с и затопили бы журнал.
        """
        if path in POLL_PATHS:
            return
        log.info("%s %s", method, path)

    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/api/"):
            self._log_request("GET", path)

        if path == "/api/state":
            if not self._require_token():
                return
            return self._json(200, build_state(self.demo))

        if path == "/api/engines":
            if not self._require_token():
                return
            engines = load_engines()
            return self._json(200, {
                "ok": True,
                "engines": [{"id": e["id"], "name": e["params"].get("name") or e["id"],
                             "text": e["text"], "warnings": e["warnings"], "errors": e["errors"],
                             "read_error": e.get("read_error") or ""}
                            for e in engines],
            })

        if path == "/api/manager":
            if not self._require_token():
                return
            manager = load_manager()
            return self._json(200, {"ok": True, "text": manager["text"],
                                    "warnings": manager["warnings"], "errors": manager["errors"],
                                    "autostart": manager_autostart()})

        found = ENGINE_CONFIG_RE.match(path)
        if found:
            if not self._require_token():
                return
            return self._engine_config(found.group(1))

        if path == "/api/logs":
            if not self._require_token():
                return
            return self._json(200, {"ok": True, "lines": list(LOG_BUFFER)})

        if path.startswith("/static/"):
            return self._static(path)

        if path in ("/", "/index.html"):
            return self._static("/static/index.html")

        if path in ("/manual", "/manual.html"):
            return self._static("/static/manual.html")

        if path in ("/settings", "/settings.html"):
            # Страница без токена отдаётся: в ней нет данных, а API закрыт токеном.
            # Как на главной — без токена она показывает карточку входа.
            return self._static("/static/settings.html")

        self._send(404, "404 не найдено: %s" % path, "text/plain; charset=utf-8")

    def do_POST(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self._send(404, "404", "text/plain; charset=utf-8")
        self._log_request("POST", path)
        if not self._require_token():
            return
        body = self._body()

        if path == "/api/check":
            kind = body.get("kind", "engine")
            if kind not in ("engine", "manager"):
                return self._json(400, {"ok": False, "error": "kind должен быть engine или manager"})
            warnings, errors = check_text(body.get("text", ""), kind)
            return self._json(200, {"ok": not errors, "errors": errors, "warnings": warnings})

        if path == "/api/manager/shutdown":
            return self._shutdown()

        if path == "/api/manager/restart":
            return self._restart_manager()

        if path == "/api/manager/autostart":
            return self._manager_autostart(bool(body.get("enabled")))

        if path == "/api/host/poweroff":
            return self._host_command("poweroff")

        if path == "/api/host/reboot":
            return self._host_command("reboot")

        if path == "/api/engines":
            engine_id = str(body.get("id", "")).strip().lower()
            if not ID_RE.match(engine_id):
                return self._json(400, {"ok": False, "error":
                    "id: строчная латиница, цифры, дефис и подчёркивание"})
            target = ENGINES_DIR / (engine_id + ".cfg")
            if target.exists():
                return self._json(409, {"ok": False, "error": "движок '%s' уже существует" % engine_id})
            result = write_block(target, body.get("text", ""), "создан движок %s" % engine_id)
            if not result["ok"]:
                return self._json(400, {"ok": False, "errors": result["errors"],
                                        "warnings": result["warnings"]})
            return self._json(200, {"ok": True, "id": engine_id, "warnings": result["warnings"],
                                    "note": "юнит systemd создаётся командой install.sh --regen-units"})

        found = ENGINE_ACTION_RE.match(path)
        if found:
            return self._engine_action(found.group(1), found.group(2), body)

        self._send(404, "404 не найдено: %s" % path, "text/plain; charset=utf-8")

    def _shutdown(self):
        """Выключение пульта по кнопке из браузера.

        Останов идёт в отдельном потоке: shutdown() из потока-обработчика
        привёл бы к взаимной блокировке с serve_forever().
        """
        if HTTPD is None:
            return self._json(500, {"ok": False, "error": "сервер ещё не запущен"})
        log.info("пульт выключен по запросу из браузера")
        threading.Thread(target=HTTPD.shutdown, daemon=True).start()
        return self._json(200, {"ok": True,
                                "note": "пульт выключается; включить: systemctl start "
                                        + unit_name(MANAGER_UNIT)})

    def _host_command(self, action):
        """Выключение или перезагрузка хоста по кнопке из браузера: sudo systemctl <action>.

        Команда отдаётся без ожидания: хост умрёт раньше, чем systemctl
        завершится, и ответ может не дойти до браузера — как при перезапуске пульта.
        В демо-режиме команды отклоняются: хост при демо-проверке трогать нельзя.
        """
        if self.demo:
            return self._json(400, {"ok": False,
                                    "error": "демо-режим: хост не трогается"})
        command = [SYSTEMCTL, action]
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            command = ["sudo", "-n"] + command
        try:
            subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError as exc:
            log.error("хост %s: %s — %s", action, exc, " ".join(command))
            return self._json(500, {"ok": False, "error": "не удалось выполнить: %s" % exc})
        log.info("хост %s по запросу из браузера: %s", action, " ".join(command))
        return self._json(200, {"ok": True, "note": HOST_NOTES[action]})

    def _manager_autostart(self, enabled):
        """Автозапуск своего юнита из браузера: enable/disable iinferences-manager."""
        result = set_manager_autostart(enabled)
        if not result["ok"]:
            return self._json(500, {"ok": False,
                                    "error": result.get("error") or result.get("stderr")
                                            or "команда не сработала"})
        return self._json(200, {"ok": True,
                                "note": "автозапуск пульта "
                                        + ("включён" if enabled else "выключен")})

    def _restart_manager(self):
        """Перезапуск своего юнита из браузера (п. 8.5.3 плана).

        Нужен после смены port/host: юнит читает конфиг только при старте.
        Перезапуск ведёт systemd, а наш процесс умрёт вместе со своей группой,
        поэтому команда отдаётся без ожидания и ответ уходит сразу.
        """
        command = [SYSTEMCTL, "restart", unit_name(MANAGER_UNIT)]
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            command = ["sudo", "-n"] + command
        try:
            subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError as exc:
            log.error("пульт не перезапустился: %s — %s", exc, " ".join(command))
            return self._json(500, {"ok": False, "error": "не удалось перезапустить: %s" % exc})
        log.info("пульт перезапускается по запросу из браузера: %s", " ".join(command))
        return self._json(200, {"ok": True,
                                "note": "пульт перезапускается; страница обновится сама"})

    def _engine_config(self, engine_id):
        """Текст файла конфигурации движка — читается по пути из config_file."""
        engine = next((e for e in load_engines() if e["id"] == engine_id), None)
        if not engine:
            return self._json(404, {"ok": False, "error": "движок '%s' не найден" % engine_id})
        target, error = engine_config_file(engine)
        if not target:
            return self._json(400, {"ok": False, "error": error})
        try:
            if target.stat().st_size > MAX_CONFIG_BYTES:
                return self._json(400, {"ok": False,
                                        "error": "файл конфига больше %d МБ — не открываю"
                                                % (MAX_CONFIG_BYTES // (1024 * 1024))})
            text = target.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            log.error("конфиг движка %s не читается: %s", target, exc)
            return self._json(500, {"ok": False, "error": "файл не читается: %s" % exc})
        return self._json(200, {"ok": True, "path": str(target), "text": text})

    def _engine_config_write(self, engine_id, body):
        """Запись отредактированного файла конфигурации движка."""
        engine = next((e for e in load_engines() if e["id"] == engine_id), None)
        if not engine:
            return self._json(404, {"ok": False, "error": "движок '%s' не найден" % engine_id})
        target, error = engine_config_file(engine)
        if not target:
            return self._json(400, {"ok": False, "error": error})
        try:
            with LOCK:
                target.write_text(body.get("text", ""), encoding="utf-8")
        except OSError as exc:
            log.error("конфиг движка %s не записан: %s", target, exc)
            return self._json(500, {"ok": False, "error": "файл не записан: %s" % exc})
        log.info("конфиг движка %s записан: %s", engine_id, target)
        return self._json(200, {"ok": True, "path": str(target)})

    def _engine_action(self, engine_id, action, body):
        """start / stop / restart / autostart под одним мьютексом."""
        engines = load_engines()
        engine = next((e for e in engines if e["id"] == engine_id), None)
        if not engine:
            log.error("движок %s не найден в реестре", engine_id)
            return self._json(404, {"ok": False, "error": "движок '%s' не найден" % engine_id})

        manager = load_manager()
        allow_parallel = manager["params"].get("allow_parallel") == "true"

        if not LOCK.acquire(timeout=1):
            log.warning("%s %s: другая операция уже идёт — отказано", action, engine_id)
            return self._json(409, {"ok": False,
                                    "error": "операция уже выполняется — дождись окончания"})
        try:
            if action == "start":
                result = start_with_exclusion(engine, engines, allow_parallel)
                if result["ok"]:
                    write_state_file(manager, engine_id)
            elif action == "stop":
                result = stop_engine(engine)
            elif action == "restart":
                # Перезапуск нужен после правки конфига движка: он читает его
                # только при старте. Останавливаем и запускаем заново сами.
                stopped = stop_engine(engine)
                if not stopped["ok"]:
                    result = stopped
                else:
                    result = start_with_exclusion(engine, engines, allow_parallel)
                    if result["ok"]:
                        write_state_file(manager, engine_id)
            elif action == "autostart":
                result = set_autostart(engine, bool(body.get("enabled")), engines, allow_parallel)
            else:
                return self._json(404, {"ok": False, "error": "неизвестное действие '%s'" % action})
        finally:
            LOCK.release()

        invalidate_state()
        if not result["ok"]:
            error = result.get("error") or result.get("stderr") or "команда не сработала"
            log.error("%s %s не выполнено: %s", action, engine_id, error)
            return self._json(500, {"ok": False, "error": error})
        return self._json(200, {"ok": True, "note": result.get("stdout", "")})

    def do_PUT(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self._send(404, "404", "text/plain; charset=utf-8")
        self._log_request("PUT", path)
        if not self._require_token():
            return
        body = self._body()

        if path == "/api/manager":
            result = write_block(MANAGER_CFG, body.get("text", ""), "изменены настройки пульта")
            if not result["ok"]:
                return self._json(400, {"ok": False, "errors": result["errors"],
                                        "warnings": result["warnings"]})
            return self._json(200, {"ok": True, "warnings": result["warnings"],
                                    "note": "смена port требует перезапуска пульта"})

        found = ENGINE_CONFIG_RE.match(path)
        if found:
            return self._engine_config_write(found.group(1), body)

        found = ENGINE_PATH_RE.match(path)
        if found:
            engine_id = found.group(1)
            target = ENGINES_DIR / (engine_id + ".cfg")
            if not target.exists():
                return self._json(404, {"ok": False, "error": "движок '%s' не найден" % engine_id})
            result = write_block(target, body.get("text", ""), "изменены настройки движка %s" % engine_id)
            if not result["ok"]:
                return self._json(400, {"ok": False, "errors": result["errors"],
                                        "warnings": result["warnings"]})
            return self._json(200, {"ok": True, "warnings": result["warnings"],
                                    "note": "правка start/stop применится после пересоздания юнита"})

        self._send(404, "404 не найдено: %s" % path, "text/plain; charset=utf-8")

    def do_DELETE(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return self._send(404, "404", "text/plain; charset=utf-8")
        self._log_request("DELETE", path)
        if not self._require_token():
            return
        found = ENGINE_PATH_RE.match(path)
        if not found:
            return self._send(404, "404 не найдено: %s" % path, "text/plain; charset=utf-8")
        engine_id = found.group(1)
        target = ENGINES_DIR / (engine_id + ".cfg")
        if not target.exists():
            return self._json(404, {"ok": False, "error": "движок '%s' не найден" % engine_id})
        with LOCK:
            target.unlink()
        log.info("удалён файл настроек %s.cfg; данные движка не тронуты", engine_id)
        return self._json(200, {"ok": True})

    # -- раздача файлов ------------------------------------------------
    def _static(self, path):
        target = (STATIC_DIR / path[len("/static/"):]).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            return self._send(404, "404 не найдено: %s" % path, "text/plain; charset=utf-8")
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        return self._send(200, target.read_bytes(), ctype)


def main():
    parser = argparse.ArgumentParser(description="iinferences — пульт управления ИИ-инференс-движками")
    parser.add_argument("--host", help="адрес привязки (переопределяет host из config/manager.cfg)")
    parser.add_argument("--port", type=int, help="порт пульта (переопределяет port из config/manager.cfg)")
    parser.add_argument("--demo", action="store_true", help="подставное состояние движков, без обращения к хосту")
    parser.add_argument("--check", action="store_true", help="проверить конфиги и выйти")
    parser.add_argument("--regen-units", action="store_true",
                        help="пересобрать юниты и sudoers из текущих конфигов в systemd/")
    parser.add_argument("--print-unit", metavar="ID",
                        help="напечатать юнит движка с id, ничего не пиша на диск")
    parser.add_argument("--find-units", action="store_true",
                        help="найти существующие юниты, стартующие каталоги движков")
    parser.add_argument("--fill-paths", action="store_true",
                        help="определить каталоги движков с пустым path и вписать единственные найденные")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="iinferences: %(message)s", stream=sys.stderr)

    manager = load_manager()
    if manager["warnings"]:
        for w in manager["warnings"]:
            print("manager.cfg: %s" % w["text"])

    if args.check:
        engines = load_engines()
        if not engines:
            print("в %s нет ни одного *.cfg" % ENGINES_DIR)
        for e in engines:
            print("\n[%s] %s" % (e["id"], e["params"].get("name") or ""))
            if e.get("read_error"):
                print("  файл не читается: %s" % e["read_error"])
            for item in e["errors"]:
                print("  ошибка (строка %s): %s" % (item["line"], item["text"]))
            for item in e["warnings"]:
                print("  предупреждение (строка %s): %s" % (item["line"], item["text"]))
        return 0

    if args.find_units:
        engines = load_engines()
        for engine in engines:
            path = engine["params"].get("path", "")
            unit = engine["params"].get("unit", "")
            found = find_units_for(path)
            resolved, source = resolve_unit(engine)
            print("\n[%s] путь: %s" % (engine["id"], path or "не задан"))
            print("  unit в конфиге: %s%s" % (unit or "не задан",
                                              " (установлен)" if unit_installed(unit) else " (не установлен)"))
            if found:
                for name in found:
                    print("  найден юнит: %s" % name)
            else:
                print("  юнитов, стартующих этот каталог, не найдено")
            if source == "found":
                print("  ИСПОЛЬЗУЕМ найденный: %s — юнит из конфига не установлен" % resolved)
            elif resolved:
                print("  используем: %s" % resolved)
            else:
                print("  юнит не определён — запуск командой start")
        return 0

    if args.fill_paths:
        engines = load_engines()
        if not engines:
            print("в %s нет ни одного *.cfg" % ENGINES_DIR)
            return 1
        written = 0
        for engine in engines:
            engine_id = engine["id"]
            current = engine["params"].get("path", "")
            if current:
                print("[%s] путь уже задан: %s" % (engine_id, current))
                continue
            path, source, candidates = detect_path(engine)
            if path:
                set_block_key(ENGINES_DIR / (engine_id + ".cfg"), "path", path)
                written += 1
                print("[%s] каталог определён (%s): %s — записан в конфиг"
                      % (engine_id, "из юнита" if source == "unit" else "поиск по имени", path))
            elif source == "ambiguous":
                print("[%s] каталог не определён — кандидатов несколько, впиши path вручную:" % engine_id)
                for candidate in candidates:
                    print("    %s" % candidate)
            else:
                print("[%s] каталог не найден — впиши path вручную" % engine_id)
        print("записано путей: %d" % written)
        return 0

    if args.print_unit:
        engines = load_engines()
        engine = next((e for e in engines if e["id"] == args.print_unit), None)
        if not engine:
            print("движок '%s' не найден" % args.print_unit)
            return 1
        allow_parallel = manager["params"].get("allow_parallel") == "true"
        units = render_units(engines, allow_parallel, current_user())
        # Имя юнита берётся из resolve_unit, а не из конфига: юнит может
        # быть подставлен найденным (например strata вместо iinferences-strata).
        unit, _ = resolve_unit(engine)
        if not unit:
            print("у движка не задан ни unit, ни найденный юнит")
            return 1
        text = units.get(unit)
        if not text:
            print("юнит '%s' не собран: у движка не задан path или start" % unit)
            return 1
        print(text)
        return 0

    if args.regen_units:
        for name in regen_units():
            print("записан systemd/%s" % name)
        return 0

    host = args.host or manager["params"].get("host") or MANAGER_DEFAULTS["host"]
    port = args.port or int(manager["params"].get("port") or MANAGER_DEFAULTS["port"])

    handler = type("Handler", (Handler,), {"demo": args.demo})
    try:
        httpd = ThreadingHTTPServer((host, port), handler)
    except OSError as exc:
        print("не удалось занять %s:%s — %s" % (host, port, exc))
        print("если порт занят сторонним процессом, освободи его или укажи --port")
        return 1

    global HTTPD
    HTTPD = httpd

    print("iinferences: http://%s:%s  (движков в реестре: %d%s)"
          % (host, port, len(load_engines()), ", ДЕМО-РЕЖИМ" if args.demo else ""))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\noстановлен")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())