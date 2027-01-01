#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 peacemakerv2
# =====================================================================
# iinferences — тесты парсера и валидации блоков настроек
# Версия файла: 1.3 · 2027-01-01 15:22
#
# Последние правки:
#   1.3 · 2027-01-01 15:22 — GPL-3.0-or-later: SPDX-идентификатор и копирайт
#       добавлены в шапку файла.
#   1.2 · 2027-01-01 09:45 — проверка search_engine_dirs: вложенное совпадение
#       (SwarmUI/SwarmUITests) не считается отдельным кандидатом.
#   1.1 · 2026-12-31 18:05 — проверка, что блок пульта без token не проходит
#       валидацию: пульт слушает 0.0.0.0, пустой токен открывает его локалке.
#   1.0 · 2026-12-31 11:14 — первый вариант: разбор блока, неизвестный
#       ключ, обязательные ключи, port/bool/start_timeout, битый блок.
#
# Запуск (все варианты):
#   1) из каталога проекта:
#        python3 tests/test_parser.py
#      эффект: прогон всех проверок, в конце "ВСЕ ПРОВЕРКИ ПРОШЛИ"
#   2) подробный вывод каждого шага:
#        python3 tests/test_parser.py -v
#      эффект: то же плюс список всех проверок
#   3) один конкретный проверки по имени:
#        python3 tests/test_parser.py -k unknown_key
#      эффект: только найденная проверка
#   4) под systemd/CI как smoke-тест:
#        python3 tests/test_parser.py || exit 1
#      эффект: ненулевой код возврата при любой провале
# =====================================================================

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import server  # noqa: E402

VERBOSE = "-v" in sys.argv
KEY = None
if "-k" in sys.argv:
    KEY = sys.argv[sys.argv.index("-k") + 1]

CASES = []


def case(name):
    def wrap(fn):
        CASES.append((name, fn))
        return fn
    return wrap


@case("parse_simple")
def _():
    params, lines, warnings = server.parse_block(
        "# комментарий\nname = Тест\n\nport = 8080\n", server.ENGINE_KEYS)
    assert params["name"] == "Тест", params
    assert params["port"] == "8080", params
    assert lines["port"] == 4, lines
    assert warnings == [], warnings


@case("unknown_key_is_warning")
def _():
    params, lines, warnings = server.parse_block("name = Тест\nмусор = 1\n", server.ENGINE_KEYS)
    assert "мусор" not in params, params
    assert len(warnings) == 1 and warnings[0]["line"] == 2, warnings


@case("line_without_equals")
def _():
    _, _, warnings = server.parse_block("name = Тест\nсорока строк\n", server.ENGINE_KEYS)
    assert len(warnings) == 1 and "без '='" in warnings[0]["text"], warnings


@case("missing_required")
def _():
    data = server.read_block(_tmp("# блок без обязательных ключей\n"), "engine")
    texts = " ".join(e["text"] for e in data["errors"])
    assert "name" in texts and "path" in texts, data["errors"]


@case("bad_port")
def _():
    data = server.read_block(_tmp("name = Тест\npath = /\nport = 99999\n"), "engine")
    assert any("port" in e["text"] for e in data["errors"]), data["errors"]


@case("bad_bool")
def _():
    data = server.read_block(_tmp("name = Тест\npath = /\nautostart = maybe\n"), "engine")
    assert any("autostart" in e["text"] for e in data["errors"]), data["errors"]


@case("bad_timeout")
def _():
    data = server.read_block(_tmp("name = Тест\npath = /\nstart_timeout = 5\n"), "engine")
    assert any("start_timeout" in e["text"] for e in data["errors"]), data["errors"]


@case("manager_requires_token")
def _():
    data = server.read_block(_tmp("port = 7800\nhost = 0.0.0.0\n"), "manager")
    assert any("token" in e["text"] for e in data["errors"]), data["errors"]


@case("manager_with_token_is_valid")
def _():
    data = server.read_block(_tmp("port = 7800\ntoken = abc123def456\n"), "manager")
    assert not data["errors"], data["errors"]


@case("missing_path_is_warning")
def _():
    data = server.read_block(_tmp("name = Тест\npath = /нет/такого"), "engine")
    assert not data["errors"], data["errors"]
    assert any("не найден" in w["text"] for w in data["warnings"]), data["warnings"]


@case("broken_block_does_not_crash")
def _():
    broken = _tmp("=== не конфиг ===\nname\n[[[")
    data = server.read_block(broken, "engine")
    assert data["errors"], "битый блок обязан дать ошибки"
    assert data["warnings"] or data["errors"]


@case("missing_file")
def _():
    data = server.read_block(Path("/нет/такого/файла.cfg"), "engine")
    assert data["read_error"], data


@case("search_skips_nested_dirs")
def _():
    root = _TMPDIR / "roots"
    (root / "scat" / "SwarmUI" / "SwarmUITests").mkdir(parents=True, exist_ok=True)
    roots = server.SEARCH_ROOTS
    server.SEARCH_ROOTS = (root,)
    try:
        found = server.search_engine_dirs("swarmui")
    finally:
        server.SEARCH_ROOTS = roots
    assert found == [str(root / "scat" / "SwarmUI")], found


_TMPDIR = Path(__file__).resolve().parent / "_tmp"


def _tmp(text):
    _TMPDIR.mkdir(exist_ok=True)
    path = _TMPDIR / "case.cfg"
    path.write_text(text, encoding="utf-8")
    return path


def main():
    selected = [c for c in CASES if KEY is None or c[0] == KEY]
    if not selected:
        print("проверка '%s' не найдена" % KEY)
        return 2
    failed = 0
    for name, fn in selected:
        try:
            fn()
            print("OK   %s" % name)
        except AssertionError as exc:
            failed += 1
            print("FAIL %s — %s" % (name, exc))
        except Exception as exc:
            failed += 1
            print("ERR  %s — %s: %s" % (name, type(exc).__name__, exc))
    if VERBOSE:
        print("\nвсего проверок: %d" % len(CASES))
    if failed:
        print("\nПРОВАЛ: %d" % failed)
        return 1
    print("\nВСЕ ПРОВЕРКИ ПРОШЛИ")
    return 0


if __name__ == "__main__":
    sys.exit(main())