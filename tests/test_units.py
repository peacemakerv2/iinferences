#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =====================================================================
# iinferences — тесты генерации systemd-юнитов и sudoers
# Версия файла: 1.2 · 2026-12-31 18:05
#
# Последние правки:
#   1.2 · 2026-12-31 18:05 — sudoers по фактическим именам юнитов (чужой
#       strata.service без wildcard), User= у юнита движка, пропуск юнита
#       без path/start, кавычки в ExecStart, Conflicts только по exclusive.
#   1.1 · 2026-12-31 16:52 — проверки resolve_unit(): приоритет установленного
#       юнита из конфига, подстановка единственного найденного, сохранение
#       конфига при неясности; Conflicts из разрешённого имени.
#   1.0 · 2026-12-31 14:45 — первый вариант: Conflicts, абсолютные пути,
#       отсутствие ExecStop при пустом stop, sudoers, разбор команды.
#
# Запуск (все варианты):
#   1) из каталога проекта:
#        python3 tests/test_units.py
#      эффект: прогон всех проверок, в конце "ВСЕ ПРОВЕРКИ ПРОШЛИ"
#   2) подробный вывод:
#        python3 tests/test_units.py -v
#      эффект: то же плюс общее число проверок
#   3) одна проверка по имени:
#        python3 tests/test_units.py -k conflicts
#      эффект: только найденная проверка
#   4) как smoke-тест в CI:
#        python3 tests/test_units.py || exit 1
#      эффект: ненулевой код возврата при любом провале
# =====================================================================

import shlex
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


def engine(engine_id, **params):
    defaults = dict(name=engine_id, path="/home/user/" + engine_id,
                    unit="iinferences-" + engine_id, exclusive="true",
                    start="./run.sh")
    defaults.update(params)
    return {"id": engine_id, "params": defaults}


@case("exec_start_is_absolute_posix")
def _():
    units = server.render_units([engine("strata", start="./run-x.sh", stop="./stop.sh")], False)
    text = units["iinferences-strata"]
    assert "ExecStart=/home/user/strata/run-x.sh" in text, text
    assert "\\" not in text, text


@case("conflicts_between_exclusive_engines")
def _():
    engines = [engine("strata"), engine("swarmui")]
    text = server.render_units(engines, False)["iinferences-strata"]
    assert "Conflicts=iinferences-swarmui" in text, text


@case("no_conflicts_when_parallel_allowed")
def _():
    engines = [engine("strata"), engine("swarmui")]
    text = server.render_units(engines, True)["iinferences-strata"]
    assert "Conflicts" not in text, text


@case("no_conflicts_when_not_exclusive")
def _():
    engines = [engine("strata", exclusive="false"), engine("swarmui")]
    text = server.render_units(engines, False)["iinferences-strata"]
    assert "Conflicts" not in text, text


@case("exec_stop_omitted_when_empty")
def _():
    text = server.render_units([engine("swarmui", stop="")], False)["iinferences-swarmui"]
    assert "ExecStop" not in text, text


@case("engine_without_unit_is_skipped")
def _():
    units = server.render_units([engine("nounit", unit="")], False)
    assert units == {}, units


@case("sudoers_lists_all_actions")
def _():
    text = server.render_sudoers("operator")
    for action in server.SUDO_ACTIONS:
        assert "/usr/bin/systemctl %s iinferences-manager.service" % action in text, text
    assert "operator ALL=(root) NOPASSWD: IINFERENCES" in text, text


@case("sudoers_covers_reused_foreign_unit")
def _():
    """Юнит движка может зваться чужим именем — wildcard его не накрывает."""
    text = server.render_sudoers("operator", ["strata", "iinferences-swarmui"])
    assert "/usr/bin/systemctl start strata.service" in text, text
    assert "/usr/bin/systemctl stop strata.service" in text, text
    assert "iinferences-*.service" not in text, text


@case("engine_unit_runs_as_user")
def _():
    units = server.render_units([engine("strata", start="./run.sh")], False, "scat")
    assert "User=scat" in units["iinferences-strata"], units


@case("unit_skipped_without_path_or_start")
def _():
    assert server.render_units([engine("fresh", start="")], False) == {}
    assert server.render_units([engine("fresh", path="")], False) == {}


@case("exec_start_keeps_quoted_args")
def _():
    units = server.render_units([engine("swarmui", start='./launch.sh --note "hello world"')], False)
    line = [l for l in units["iinferences-swarmui"].splitlines()
            if l.startswith("ExecStart=")][0]
    parts = shlex.split(line[len("ExecStart="):])
    assert parts == ["/home/user/swarmui/launch.sh", "--note", "hello world"], parts


@case("conflicts_ignores_non_exclusive_rival")
def _():
    engines = [engine("strata"), engine("swarmui", exclusive="false")]
    text = server.render_units(engines, False)["iinferences-strata"]
    assert "Conflicts" not in text, text


@case("resolve_command_keeps_quoted_args")
def _():
    parts = server.resolve_command("/opt/x", './launch.sh --host "0.0.0.0" --mode none')
    assert parts == ["/opt/x/launch.sh", "--host", "0.0.0.0", "--mode", "none"], parts


@case("resolve_command_absolute_untouched")
def _():
    parts = server.resolve_command("/opt/x", "/usr/bin/env python3 -m http.server")
    assert parts == ["/usr/bin/env", "python3", "-m", "http.server"], parts


STRATA_PATH = "/home/user/strata"


def with_stub(installed, found_by_path):
    """Подставляет заглушки проверки юнитов и их поиска по каталогу."""
    original = (server.unit_installed, server.find_units_for)
    server.unit_installed = lambda unit: unit in installed
    server.find_units_for = lambda path: list(found_by_path.get(path, []))
    return original


def restore(stub):
    server.unit_installed, server.find_units_for = stub


@case("resolve_unit_prefers_installed_config")
def _():
    stub = with_stub({"iinferences-strata"}, {STRATA_PATH: ["strata"]})
    try:
        assert server.resolve_unit(engine("strata")) == ("iinferences-strata", "config")
    finally:
        restore(stub)


@case("resolve_unit_substitutes_single_found")
def _():
    stub = with_stub(set(), {STRATA_PATH: ["strata"]})
    try:
        assert server.resolve_unit(engine("strata")) == ("strata", "found")
    finally:
        restore(stub)


@case("resolve_unit_keeps_config_on_ambiguity")
def _():
    stub = with_stub(set(), {STRATA_PATH: ["strata", "strata-old"]})
    try:
        assert server.resolve_unit(engine("strata")) == ("iinferences-strata", "config")
    finally:
        restore(stub)


@case("resolve_unit_keeps_config_on_nothing_found")
def _():
    stub = with_stub(set(), {})
    try:
        assert server.resolve_unit(engine("strata")) == ("iinferences-strata", "config")
    finally:
        restore(stub)


@case("render_units_uses_resolved_names_for_conflicts")
def _():
    stub = with_stub(set(), {STRATA_PATH: ["strata"]})
    try:
        engines = [engine("strata", unit="iinferences-strata"), engine("swarmui")]
        text = server.render_units(engines, False)["iinferences-swarmui"]
        assert "Conflicts=strata" in text, text
    finally:
        restore(stub)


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