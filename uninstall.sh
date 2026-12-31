#!/usr/bin/env bash
# =====================================================================
# iinferences — снятие пульта с Ubuntu
# Версия файла: 1.1 · 2027-01-01 01:51
#
# Последние правки:
#   1.1 · 2027-01-01 01:51 — исправлена опечатка «юнат» → «юнит».
#   1.0 · 2026-12-31 15:00 — первый вариант: остановка и отключение
#       юнитов, удаление юнитов и sudoers, удаление каталога проекта.
#
# Что делает: убирает пульт. Данные движков и модели НЕ трогает.
#
# Запуск (все варианты):
#   1) полное снятие:
#        bash uninstall.sh
#      эффект: остановит и отключит юниты, удалит юниты и sudoers,
#              удалит ~/iinferences; спросит подтверждение
#   2) без подтверждения:
#        bash uninstall.sh --yes
#      эффект: то же, но без вопроса
#   3) только юниты и sudoers, каталог проекта оставить:
#        bash uninstall.sh --keep-files
#      эффект: юниты и sudoers удалены, ~/iinferences остаётся
#   4) справка:
#        bash uninstall.sh --help
# =====================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="$HOME/iinferences"
MANAGER_UNIT="iinferences-manager"
SUDOERS_FILE="/etc/sudoers.d/iinferences"

ASSUME_YES=no
KEEP_FILES=no

for arg in "$@"; do
  case "$arg" in
    --yes|-y)       ASSUME_YES=yes ;;
    --keep-files)   KEEP_FILES=yes ;;
    --help|-h)
      sed -n '3,24p' "${BASH_SOURCE[0]}"
      exit 0 ;;
    *)
      echo "неизвестный аргумент: $arg (см. --help)" >&2
      exit 2 ;;
  esac
done

say() { printf '\n==> %s\n' "$1"; }

if [ "$ASSUME_YES" != yes ]; then
  read -r -p "Снять iinferences? Юниты и sudoers будут удалены, данные движков не пострадают [y/N] " reply
  case "$reply" in
    [yY]|[yY][eE][sS]) ;;
    *) echo "отменено"; exit 0 ;;
  esac
fi

say "Остановка и отключение юнитов"
for unit in /etc/systemd/system/iinferences-*.service; do
  [ -e "$unit" ] || continue
  name="$(basename "$unit" .service)"
  sudo systemctl disable --now "$name" 2>/dev/null || true
  echo "остановлен и отключён: $name"
done

say "Удаление юнитов и sudoers"
sudo rm -f /etc/systemd/system/iinferences-*.service
[ -e "$SUDOERS_FILE" ] && sudo rm -f "$SUDOERS_FILE" && echo "удалён $SUDOERS_FILE"
sudo systemctl daemon-reload

if [ "$KEEP_FILES" != yes ]; then
  say "Удаление каталога проекта"
  rm -rf "$TARGET"
  echo "удалён $TARGET"
else
  echo "каталог проекта оставлен: $TARGET"
fi

say "Готово"
echo "Хост работает как до установки: движки запускаются вручную из терминала."
echo "Данные и модели движков не тронуты."