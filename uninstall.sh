#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 peacemakerv2
# =====================================================================
# iinferences — снятие пульта с Ubuntu
# Версия файла: 2.1 · 2027-01-01 15:22
#
# Последние правки:
#   2.1 · 2027-01-01 15:22 — GPL-3.0-or-later: SPDX-идентификатор и копирайт
#       добавлены в шапку файла.
#   2.0 · 2027-01-01 02:09 — снимает пульт из ТОГО каталога, где лежит скрипт
#       (раньше всегда трогал ~/iinferences). Юниты берутся не только по
#       iinferences-*, но и из systemd/ — иначе юнит, собранный под чужим
#       именем, оставался бы включённым после снятия.
#   1.1 · 2027-01-01 01:51 — исправлена опечатка «юнат» → «юнит».
#   1.0 · 2026-12-31 15:00 — первый вариант: остановка и отключение
#       юнитов, удаление юнитов и sudoers, удаление каталога проекта.
#
# Что делает: убирает пульт из своего каталога. Данные движков и модели НЕ трогает.
#
# Запуск (все варианты):
#   1) полное снятие (из каталога, где стоит пульт):
#        cd ~/iinferences && bash uninstall.sh
#      эффект: остановит и отключит юниты, удалит юниты и sudoers,
#              удалит каталог проекта вместе с git-клоном; спросит подтверждение
#   2) без подтверждения:
#        bash uninstall.sh --yes
#      эффект: то же, но без вопроса
#   3) только юниты и sudoers, каталог проекта оставить:
#        bash uninstall.sh --keep-files
#      эффект: юниты и sudoers удалены, каталог проекта остаётся
#   4) справка:
#        bash uninstall.sh --help
# =====================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Снимаем тот каталог, где лежит скрипт — он и есть установленный.
TARGET="$SCRIPT_DIR"
MANAGER_UNIT="iinferences-manager"
SUDOERS_FILE="/etc/sudoers.d/iinferences"

ASSUME_YES=no
KEEP_FILES=no

for arg in "$@"; do
  case "$arg" in
    --yes|-y)       ASSUME_YES=yes ;;
    --keep-files)   KEEP_FILES=yes ;;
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

if [ "$ASSUME_YES" != yes ]; then
  echo "Снять пульт iinferences из $TARGET ?"
  echo "Юниты и sudoers будут удалены, каталог $TARGET — вместе с git-клоном."
  echo "Данные и модели движков не пострадают."
  read -r -p "Продолжить [y/N] " reply
  case "$reply" in
    [yY]|[yY][eE][sS]) ;;
    *) echo "отменено"; exit 0 ;;
  esac
fi

# Юниты берём и по iinferences-*, и из systemd/ проекта: юнит движка может
# быть собран под чужим именем (например strata), и он остался бы включённым.
say "Остановка и отключение юнитов"
names=("$MANAGER_UNIT")
for unit_file in "$TARGET"/systemd/*.service; do
  [ -e "$unit_file" ] || continue
  names+=("$(basename "$unit_file" .service)")
done
for name in $(printf '%s\n' "${names[@]}" | awk '!seen[$0]++'); do
  [ -e "/etc/systemd/system/$name.service" ] || continue
  sudo systemctl disable --now "$name" 2>/dev/null || true
  sudo rm -f "/etc/systemd/system/$name.service"
  echo "удалён юнит: $name"
done

say "Удаление sudoers"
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