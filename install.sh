#!/usr/bin/env bash
# =====================================================================
# iinferences — установка пульта на Ubuntu по SSH
# Версия файла: 1.6 · 2027-01-01 01:51
#
# Последние правки:
#   1.6 · 2027-01-01 01:51 — исправлена опечатка «юнат» → «юнит».
#   1.5 · 2027-01-01 01:45 — копирование через tar с исключением .git и release/:
#       cp -a тянул .git в ~/iinferences и падал на pack-файлах, обрывая установку
#       до создания конфигов (токен при этом не создавался).
#   1.4 · 2027-01-01 10:20 — каталоги движков определяются автоматически
#       (--fill-paths: из юнита или единственный найденный по имени), а проверка
#       конфигов выполняется самой установкой — гонять --check-only вручную не нужно.
#   1.3 · 2026-12-31 18:05 — public_host больше не остаётся пустым: берётся
#       адрес интерфейса с маршрутом по умолчанию (не первый из hostname -I,
#       там docker-бриджи), иначе ссылка «Открыть» вела на 127.0.0.1.
#   1.2 · 2026-12-31 17:18 — два бага установки: шаблоны ложились в
#       config/examples/ вместо config/ и config/engines/; grep без
#       || true ронял скрипт при set -euo pipefail на свежем клоне,
#       где config/manager.cfg ещё нет.
#   1.1 · 2026-12-31 16:05 — юниты ищутся, а не создаются вслепую:
#       существующий юнит для движка не перезаписывается (нужен --force),
#       перед установкой печатается поиск юнитов по каталогам движков.
#   1.0 · 2026-12-31 15:00 — первый вариант: проверки, копирование в
#       ~/iinferences, конфиги из шаблонов, юниты, sudoers, запуск пульта.
#
# Что делает: ставит пульт в домашний каталог пользователя, создаёт
# юниты systemd и точечный файл sudoers, поднимает пульт. Данные и
# модели движков не трогает. Если юнит для движка уже есть — берёт его.
# Окружение и конфиги проверяются самой установкой; --check-only нужен
# только чтобы увидеть проблемы, ничего не меняя.
#
# Запуск (все варианты):
#   1) полная установка:
#        bash install.sh
#      эффект: проверит окружение, найдёт существующие юниты, скопирует
#              проект в ~/iinferences, создаст конфиги из шаблонов,
#              сгенерирует токен, поставит юниты и sudoers, поднимет
#              iinferences-manager
#   2) пересобрать юниты после правки конфигов:
#        bash install.sh --regen-units
#      эффект: пересоберёт юниты из config/*.cfg, daemon-reload,
#              перезапустит пульт; конфиги не трогает
#   3) перезаписать существующие юниты:
#        bash install.sh --regen-units --force
#      эффект: юниты в /etc/systemd/system перезаписываются сборкой из
#              конфигов; нужно после правки start/stop у движка с готовым юнитом
#   4) без sudoers:
#        bash install.sh --no-sudoers
#      эффект: юниты ставятся, файл /etc/sudoers.d/iinferences не пишется
#   5) только проверить окружение, ничего не менять:
#        bash install.sh --check-only
#      эффект: список проблем окружения, никаких изменений
#   6) справка:
#        bash install.sh --help
# =====================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="$HOME/iinferences"
MANAGER_UNIT="iinferences-manager"
SUDOERS_FILE="/etc/sudoers.d/iinferences"

WITH_SUDOERS=yes
REGEN_ONLY=no
CHECK_ONLY=no
FORCE=no

for arg in "$@"; do
  case "$arg" in
    --regen-units) REGEN_ONLY=yes ;;
    --no-sudoers)  WITH_SUDOERS=no ;;
    --check-only)  CHECK_ONLY=yes ;;
    --force)       FORCE=yes ;;
    --help|-h)
      sed -n '3,39p' "${BASH_SOURCE[0]}"
      exit 0 ;;
    *)
      echo "неизвестный аргумент: $arg (см. --help)" >&2
      exit 2 ;;
  esac
done

say() { printf '\n==> %s\n' "$1"; }
die() { printf '\nОШИБКА: %s\n' "$1" >&2; exit 1; }

# ---------------------------------------------------------------- проверки
say "Проверка окружения"

command -v python3 >/dev/null 2>&1 || die "python3 не найден"
PYVER="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || die "нужен Python 3.10+, найден $PYVER"
echo "python3: $PYVER"

command -v systemctl >/dev/null 2>&1 || die "systemctl не найден — это не systemd-хост"
echo "systemctl: есть"

# На свежем клоне config/manager.cfg ещё нет: grep вернёт ошибку, а set -e
# с pipefail убьёт скрипт — поэтому || true и значение по умолчанию.
MANAGER_PORT="$(grep -E '^[[:space:]]*port[[:space:]]*=' "$SCRIPT_DIR/config/manager.cfg" 2>/dev/null \
  | head -1 | sed 's/^[^=]*=[[:space:]]*//' || true)"
MANAGER_PORT="${MANAGER_PORT:-7800}"
if (exec 3<>"/dev/tcp/127.0.0.1/$MANAGER_PORT") 2>/dev/null; then
  exec 3<&- 3>&-
  echo "порт $MANAGER_PORT занят — пульт на нём не встанет"
  [ "$CHECK_ONLY" = yes ] || die "освободи порт $MANAGER_PORT или поменяй port в config/manager.cfg"
else
  echo "порт $MANAGER_PORT свободен"
fi

MISSING_PATHS=0
for cfg in "$SCRIPT_DIR"/config/engines/*.cfg; do
  [ -e "$cfg" ] || continue
  engine_path="$(grep -E '^[[:space:]]*path[[:space:]]*=' "$cfg" | head -1 | sed 's/^[^=]*=[[:space:]]*//' || true)"
  if [ -z "$engine_path" ] || [ ! -d "$engine_path" ]; then
    echo "движок $(basename "$cfg"): каталог '${engine_path:-не задан}' не найден"
    MISSING_PATHS=$((MISSING_PATHS + 1))
  fi
done
[ "$MISSING_PATHS" -eq 0 ] || echo "внимание: $MISSING_PATHS движок указывают на отсутствующие каталоги"

if [ "$CHECK_ONLY" = yes ]; then
  say "Проверка завершена, ничего не изменено"
  exit 0
fi

# ---------------------------------------------------------------- копирование
if [ "$SCRIPT_DIR" != "$TARGET" ]; then
  say "Копирование проекта в $TARGET"
  mkdir -p "$TARGET"
  # .git и release/ не копируем: ~/iinferences — развёрнутая копия, обновление
  # идёт из ~/iinferences-src. cp -a тянул .git и падал на pack-файлах, из-за
  # чего set -e обрывал установку ещё до создания конфигов.
  ( cd "$SCRIPT_DIR" && tar cf - --exclude='./.git' --exclude='./release' . ) \
    | ( cd "$TARGET" && tar xf - )
  rm -rf "$TARGET/__pycache__" "$TARGET/tests/_tmp"
  if [ -e "$TARGET/.git" ]; then
    echo "внимание: в $TARGET остался .git от прежней установки;"
    echo "         убрать: rm -rf $TARGET/.git"
  fi
else
  echo "проект уже в $TARGET"
fi

# ---------------------------------------------------------------- конфиги
say "Конфиги"
mkdir -p "$TARGET/config/engines"
for example in "$TARGET"/config/examples/*.cfg.example; do
  [ -e "$example" ] || continue
  base="$(basename "$example" .cfg.example)"
  if [ "$base" = "manager" ]; then
    target="$TARGET/config/manager.cfg"
  else
    target="$TARGET/config/engines/$base.cfg"
  fi
  if [ -e "$target" ]; then
    echo "уже есть: ${target#"$TARGET"/}"
  else
    cp "$example" "$target"
    echo "создан: ${target#"$TARGET"/}"
  fi
done

MANAGER_CFG="$TARGET/config/manager.cfg"
if grep -qE '^[[:space:]]*token[[:space:]]*=[[:space:]]*..*$' "$MANAGER_CFG"; then
  echo "токен уже задан"
else
  TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  sed -i "s/^\([[:space:]]*token[[:space:]]*=[[:space:]]*\).*/\1$TOKEN/" "$MANAGER_CFG"
  echo "токен сгенерирован и записан в config/manager.cfg"
fi

# public_host нужен для ссылки «Открыть»: без него она ведёт на 127.0.0.1
# и с других машин не работает. Берём адрес интерфейса с маршрутом по умолчанию,
# а не первый из hostname -I — там раньше docker-бриджи.
if grep -qE '^[[:space:]]*public_host[[:space:]]*=[[:space:]]*$' "$MANAGER_CFG"; then
  HOST_IP="$(ip -4 -o route get 1.1.1.1 2>/dev/null \
    | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -1 || true)"
  HOST_IP="${HOST_IP:-$(hostname -I 2>/dev/null | awk '{print $1}')}"
  if [ -n "$HOST_IP" ]; then
    sed -i "s/^\([[:space:]]*public_host[[:space:]]*=[[:space:]]*\).*/\1$HOST_IP/" "$MANAGER_CFG"
    echo "public_host заполнен: $HOST_IP"
  else
    echo "внимание: адрес хоста не определён — public_host остался пустым," >&2
    echo "          впиши IP хоста в config/manager.cfg вручную" >&2
  fi
fi

# ------------------------------------------------------- каталоги движков
# Путь до движка определяется автоматически: из WorkingDirectory установленного
# юнита, а без юнита — единственный найденный по имени. При нескольких
# кандидатах путь не угадывается, скрипт печатает список и оставляет ручную правку.
say "Каталоги движков"
( cd "$TARGET" && python3 server.py --fill-paths ) || true

# ---------------------------------------------------------------- юниты
say "Поиск существующих юнитов"
( cd "$TARGET" && python3 server.py --find-units ) || true

say "Проверка конфигов"
( cd "$TARGET" && python3 server.py --check )

say "Юниты systemd"
( cd "$TARGET" && python3 server.py --regen-units )

install_units() {
  local installed=() reused=() unit_file name
  for unit_file in "$TARGET"/systemd/*.service; do
    [ -e "$unit_file" ] || continue
    name="$(basename "$unit_file")"
    if [ -e "/etc/systemd/system/$name" ] && [ "$FORCE" != yes ]; then
      reused+=("$name")
    else
      sudo cp "$unit_file" "/etc/systemd/system/$name"
      installed+=("$name")
    fi
  done
  [ ${#installed[@]} -gt 0 ] && echo "установлены: ${installed[*]}"
  if [ ${#reused[@]} -gt 0 ]; then
    echo "существующие, не тронуты: ${reused[*]}"
    echo "  если менял конфиг — перезаписывай: bash install.sh --regen-units --force"
  fi
}

if [ "$REGEN_ONLY" = yes ]; then
  install_units
  sudo systemctl daemon-reload
  sudo systemctl restart "$MANAGER_UNIT"
  say "Юниты пересобраны, пульт перезапущен"
  exit 0
fi

install_units
sudo systemctl daemon-reload

# ---------------------------------------------------------------- sudoers
if [ "$WITH_SUDOERS" = yes ]; then
  say "sudoers"
  tmp="$(mktemp)"
  cp "$TARGET/systemd/iinferences-sudoers" "$tmp"
  if sudo visudo -cf "$tmp" >/dev/null 2>&1; then
    sudo install -m 440 "$tmp" "$SUDOERS_FILE"
    echo "установлен $SUDOERS_FILE"
  else
    echo "ОШИБКА: файл sudoers не прошёл visudo -c — не установлен" >&2
    echo "проверь вручную: sudo visudo -cf $tmp" >&2
  fi
  rm -f "$tmp"
else
  echo "sudoers пропущен (--no-sudoers)"
fi

# ---------------------------------------------------------------- запуск
say "Запуск пульта"
sudo systemctl enable --now "$MANAGER_UNIT"
sleep 2
systemctl is-active --quiet "$MANAGER_UNIT" \
  && echo "$MANAGER_UNIT: active" \
  || { echo "$MANAGER_UNIT не поднялся — смотри: journalctl -u $MANAGER_UNIT -n 50" >&2; exit 1; }

# ---------------------------------------------------------------- итог
say "Готово"
PUBLIC_HOST="$(grep -E '^[[:space:]]*public_host[[:space:]]*=' "$MANAGER_CFG" | head -1 | sed 's/^[^=]*=[[:space:]]*//' || true)"
TOKEN_VALUE="$(grep -E '^[[:space:]]*token[[:space:]]*=' "$MANAGER_CFG" | head -1 | sed 's/^[^=]*=[[:space:]]*//' || true)"

echo "пульт:      http://${PUBLIC_HOST:-127.0.0.1}:$MANAGER_PORT"
echo "настройки:  http://${PUBLIC_HOST:-127.0.0.1}:$MANAGER_PORT/settings"
echo "токен:      $TOKEN_VALUE"
echo
echo "движки:"
for cfg in "$TARGET"/config/engines/*.cfg; do
  [ -e "$cfg" ] || continue
  name="$(grep -E '^[[:space:]]*name[[:space:]]*=' "$cfg" | head -1 | sed 's/^[^=]*=[[:space:]]*//' || true)"
  port="$(grep -E '^[[:space:]]*port[[:space:]]*=' "$cfg" | head -1 | sed 's/^[^=]*=[[:space:]]*//' || true)"
  echo "  $(basename "$cfg"): ${name:-без имени} → http://${PUBLIC_HOST:-127.0.0.1}:${port:-?}"
done
echo
echo "проверка:   systemctl status $MANAGER_UNIT"
echo "логи:       journalctl -u $MANAGER_UNIT -f"
echo "движки:     НЕ включены в автозапуск — ставь галочку на странице пульта"