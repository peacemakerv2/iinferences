#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 peacemakerv2
# =====================================================================
# iinferences — обновление установленного пульта
# Версия файла: 1.1 · 2027-01-01 15:22
#
# Последние правки:
#   1.1 · 2027-01-01 15:22 — GPL-3.0-or-later: SPDX-идентификатор и копирайт
#       добавлены в шапку файла.
#   1.0 · 2027-01-01 02:20 — первый вариант: git pull из своего каталога
#       и переустановка через install.sh. Отдельного каталога для исходников
#       нет: ~/iinferences и есть и клон, и установленный пульт.
#
# Что делает: забирает свежие файлы из git и переустанавливает пульт.
# Конфиги (config/manager.cfg, config/engines/*.cfg) не трогает — их в git нет.
# Если каталог не git-репозиторий, обновить по git нельзя: скрипт скажет
# об этом и подскажет, что делать.
#
# Запуск (все варианты):
#   1) обновить и переустановить:
#        cd ~/iinferences && bash update.sh
#      эффект: git pull, затем install.sh --regen-units; конфиги не трогает
#   2) с перезаписью установленных юнитов:
#        bash update.sh --force
#      эффект: то же плюс install.sh --regen-units --force — перезапишет и
#              юнит, собранный вручную (например strata.service)
#   3) только забрать файлы, ничего не переустанавливать:
#        bash update.sh --pull-only
#      эффект: git pull и выход, юниты и пульт не трогаются
#   4) справка:
#        bash update.sh --help
# =====================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MANAGER_UNIT="iinferences-manager"

FORCE=no
PULL_ONLY=no

for arg in "$@"; do
  case "$arg" in
    --force)     FORCE=yes ;;
    --pull-only) PULL_ONLY=yes ;;
    --help|-h)
      # печатаем шапку до закрывающей разделительной строки — не сломается,
      # когда шапка вырастет
      awk 'FNR==1{next} /^# ={5,}/{if(seen)exit; seen=1; next} {print}' "${BASH_SOURCE[0]}"
      exit 0 ;;
    *)
      echo "неизвестный аргумент: $arg (см. --help)" >&2
      exit 2 ;;
  esac
done

say() { printf '\n==> %s\n' "$1"; }
die() { printf '\nОШИБКА: %s\n' "$1" >&2; exit 1; }

[ -f "$SCRIPT_DIR/install.sh" ] || die "рядом нет install.sh — это не каталог iinferences"

say "Проверка каталога"
git -C "$SCRIPT_DIR" rev-parse --git-dir >/dev/null 2>&1 \
  || die "каталог не git-репозиторий — обновить по git нельзя. Заново scp проект в $SCRIPT_DIR и запусти install.sh"

# Свои правки в отслеживаемых файлах мешают pull: сначала разберись с ними.
if ! git -C "$SCRIPT_DIR" diff --quiet || ! git -C "$SCRIPT_DIR" diff --cached --quiet; then
  git -C "$SCRIPT_DIR" status --short
  die "есть незакоммиченные правки — сначала разберись с ними"
fi

BRANCH="$(git -C "$SCRIPT_DIR" rev-parse --abbrev-ref HEAD)"
BEFORE="$(git -C "$SCRIPT_DIR" rev-parse --short HEAD)"

say "git pull ($BRANCH)"
git -C "$SCRIPT_DIR" pull --ff-only || die "git pull не получился — смотри вывод выше"

AFTER="$(git -C "$SCRIPT_DIR" rev-parse --short HEAD)"
if [ "$BEFORE" = "$AFTER" ]; then
  echo "уже на актуальной версии: $AFTER"
else
  echo "$BEFORE → $AFTER"
  git -C "$SCRIPT_DIR" log --oneline "$BEFORE..$AFTER" | head -20
fi

if [ "$PULL_ONLY" = yes ]; then
  say "Файлы обновлены, переустановка пропущена"
  exit 0
fi

say "Переустановка"
if systemctl is-enabled --quiet "$MANAGER_UNIT" 2>/dev/null; then
  if [ "$FORCE" = yes ]; then
    bash "$SCRIPT_DIR/install.sh" --regen-units --force
  else
    bash "$SCRIPT_DIR/install.sh" --regen-units
  fi
else
  echo "пульт ещё не установлен — запускаю полную установку"
  bash "$SCRIPT_DIR/install.sh"
fi

say "Готово"
echo "пульт:      systemctl status $MANAGER_UNIT"
echo "логи:       journalctl -u $MANAGER_UNIT -f"
echo "конфиги:    $SCRIPT_DIR/config (не тронуты обновлением)"