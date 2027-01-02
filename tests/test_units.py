#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 peacemakerv2
# =====================================================================
# iinferences — тесты генерации systemd-юнитов и sudoers
# Версия файла: 1.7 · 2027-01-02 10:41
#
# Последние правки:
#   1.7 · 2027-01-02 10:41 — проверка sudoers покрывает и systemctl reboot:
#       кнопка «Перезагрузить хост» исполняет sudo -n systemctl reboot, и без
#       этой строки sudo отдаёт отказ «требуется указать пароль».
#   1.6 · 2027-01-02 09:43 — проверка, что sudoers накрывает systemctl poweroff:
#       кнопка «Выключить хост» исполняет sudo -n systemctl poweroff, и без этой
#       строки sudo отдаёт отказ «требуется указать пароль».
#   1.5 · 2027-01-01 15:22 — GPL-3.0-or-later: SPDX-идентификатор и копирайт
#       добавлены в шапку файла.
#   1.4 · 2027-01-01 10:51 — проверка, что в systemctl уходит полное имя юнита
#       с .service: sudo сверяет аргументы точно, и «stop strata» не совпадает
#       со «stop strata.service» из sudoers.
#   1.3 · 2027-01-01 01:09 — проверки определения каталога движка: юнит даёт
#       точный путь, поиск по имени берёт только единственный результат,
#       чужой юнит не учитывается, set_block_key не трогает остальные строки.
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
import shutil
import sys
import tempfile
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


@case("sudoers_covers_host_poweroff_and_reboot")
def _():
    """Кнопки «Выключить хост» и «Перезагрузить хост» исполняют systemctl poweroff/reboot."""
    text = server.render_sudoers("operator")
    assert "/usr/bin/systemctl poweroff" in text, text
    assert "/usr/bin/systemctl reboot" in text, text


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


TREE_ROOT = None


def with_tree(units, layout):
    """Временное дерево юнитов и каталогов вместо путей реального хоста.

    В телах юнитов можно писать {root} — подставится корень дерева.
    Возвращает (оригиналы функций, корень дерева).
    """
    global TREE_ROOT
    root = Path(tempfile.mkdtemp(prefix="iinferences-tree-"))
    TREE_ROOT = root
    unit_dir = root / "units"
    unit_dir.mkdir()
    for name, body in units.items():
        (unit_dir / (name + ".service")).write_text(body.replace("{root}", str(root)),
                                                   encoding="utf-8")
    for directory in layout:
        (root / directory).mkdir(parents=True, exist_ok=True)
    original = (server.SEARCH_ROOTS, server.UNIT_SEARCH_DIRS,
                server.unit_installed, server.find_units_for)
    server.SEARCH_ROOTS = (root / "home", root / "opt")
    server.UNIT_SEARCH_DIRS = (unit_dir,)
    server.unit_installed = lambda unit: (unit_dir / (unit + ".service")).is_file()
    server.find_units_for = lambda path: []
    return original, root


def restore_tree(stub):
    (server.SEARCH_ROOTS, server.UNIT_SEARCH_DIRS,
     server.unit_installed, server.find_units_for) = stub
    if TREE_ROOT is not None:
        shutil.rmtree(TREE_ROOT, ignore_errors=True)


def cfg_file(text):
    root = Path(tempfile.mkdtemp(prefix="iinferences-cfg-"))
    path = root / "engine.cfg"
    path.write_text(text, encoding="utf-8")
    return path, root


@case("unit_directories_reads_working_directory")
def _():
    stub, root = with_tree({"strata": "[Service]\nWorkingDirectory={root}/home/user/Strata\n"},
                           ["home/user/Strata"])
    try:
        assert server.unit_directories("strata") == [str(root) + "/home/user/Strata"]
    finally:
        restore_tree(stub)


@case("unit_directories_ignores_foreign_unit")
def _():
    stub, root = with_tree({"nginx": "[Service]\nWorkingDirectory={root}/home/user/Strata\n"},
                           ["home/user/Strata"])
    try:
        assert server.unit_directories("strata") == [], "чужой юнит не должен учитываться"
    finally:
        restore_tree(stub)


@case("detect_path_prefers_unit_directory")
def _():
    stub, root = with_tree({"strata": "[Service]\nWorkingDirectory={root}/home/user/Strata\n"},
                           ["home/user/Strata"])
    try:
        path, source, _ = server.detect_path(engine("strata", path="", unit=""))
        assert path == str(root) + "/home/user/Strata", path
        assert source == "unit", source
    finally:
        restore_tree(stub)


@case("detect_path_unit_wins_over_ambiguous_search")
def _():
    """Юнит даёт точный путь, даже когда поиск по имени находит несколько."""
    stub, root = with_tree({"strata": "[Service]\nWorkingDirectory={root}/home/user/Strata\n"},
                           ["home/user/Strata", "home/user/strata-data"])
    try:
        path, source, _ = server.detect_path(engine("strata", path="", unit=""))
        assert path == str(root) + "/home/user/Strata", path
        assert source == "unit", source
    finally:
        restore_tree(stub)


@case("detect_path_falls_back_to_unique_search")
def _():
    stub, _ = with_tree({}, ["home/user/SwarmUI"])
    try:
        path, source, _ = server.detect_path(engine("swarmui", path="", unit=""))
        assert path.endswith("SwarmUI"), path
        assert source == "search", source
    finally:
        restore_tree(stub)


@case("search_ignores_nested_subdirectories")
def _():
    """Подкаталоги движка не должны становиться кандидатами: у SwarmUI их сотни."""
    stub, _ = with_tree({}, ["home/user/SwarmUI", "home/user/SwarmUI/ComfyUI",
                             "home/user/SwarmUI/venv/lib", "home/user/SwarmUI/Models/Lora"])
    try:
        path, source, candidates = server.detect_path(engine("swarmui", path="", unit=""))
        assert path.endswith("SwarmUI"), path
        assert source == "search", source
        assert len(candidates) == 1, candidates
    finally:
        restore_tree(stub)


@case("detect_path_refuses_ambiguous_search")
def _():
    stub, _ = with_tree({}, ["home/user/Strata", "home/user/strata-data"])
    try:
        path, source, candidates = server.detect_path(engine("strata", path="", unit=""))
        assert path == "", path
        assert source == "ambiguous", source
        assert len(candidates) == 2, candidates
    finally:
        restore_tree(stub)


@case("detect_path_reports_nothing_found")
def _():
    stub, _ = with_tree({}, ["home/user/other"])
    try:
        _, source, _ = server.detect_path(engine("strata", path="", unit=""))
        assert source == "none", source
    finally:
        restore_tree(stub)


@case("set_block_key_replaces_existing_key")
def _():
    path, root = cfg_file("name = Тест\npath            =\nport = 8080\n")
    try:
        server.set_block_key(path, "path", "/home/user/Strata")
        text = path.read_text(encoding="utf-8")
        assert "path            = /home/user/Strata" in text, text
        assert "port = 8080" in text, text
    finally:
        shutil.rmtree(root, ignore_errors=True)


@case("set_block_key_appends_missing_key")
def _():
    path, root = cfg_file("name = Тест\n")
    try:
        server.set_block_key(path, "path", "/home/user/Strata")
        assert "path = /home/user/Strata" in path.read_text(encoding="utf-8")
    finally:
        shutil.rmtree(root, ignore_errors=True)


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


@case("systemctl_gets_full_unit_name")
def _():
    """sudo сверяет аргументы точно: команда обязана совпадать с sudoers."""
    recorded = []

    def fake_run(command, **kwargs):
        recorded.append(command)
        return type("Result", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    original = server.subprocess.run
    server.subprocess.run = fake_run
    try:
        server.systemctl("stop", "strata")
        server.systemctl("is-active", "strata.service")
        server.systemctl("restart", server.MANAGER_UNIT)
        assert server.unit_name("") == ""
    finally:
        server.subprocess.run = original
    assert [command[-1] for command in recorded] == [
        "strata.service", "strata.service", "iinferences-manager.service"], recorded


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