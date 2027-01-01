#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2027 peacemakerv2
# =====================================================================
# iinferences — разведка целевого хоста (Этап 0 плана разработки)
# Версия файла: 1.1 · 2027-01-01 15:22
#
# Последние правки:
#   1.1 · 2027-01-01 15:22 — GPL-3.0-or-later: SPDX-идентификатор и копирайт
#       добавлены в шапку файла.
#   1.0 · 2026-12-31 11:14 — первый вариант: все факты для заполнения
#       config/engines/*.cfg и docs/host-facts.md одним запуском.
#
# Назначение: только чтение. Ничего не устанавливает, не перезапускает,
# не меняет на хосте. Вывод — текст в stdout.
#
# Запуск (все варианты):
#   1) на самом хосте, из каталога проекта:
#        bash docs/host-recon.sh > host-facts.txt
#      эффект: полный отчёт в файле host-facts.txt рядом с проектом
#   2) по SSH одной строкой с Windows-машины (вход по паролю):
#        ssh user@192.168.1.72 'bash -s' < docs/host-recon.sh > host-facts.txt
#      эффект: тот же отчёт, файл создаётся на машине оператора
#   3) по SSH с ключом, отчёт и на экран, и в файл:
#        ssh -i ~/.ssh/id_ed25519 user@192.168.1.72 'bash -s' \
#          < docs/host-recon.sh | tee host-facts.txt
#   4) без перенаправления — просто посмотреть отчёт на экране:
#        bash docs/host-recon.sh
# =====================================================================

sec() { printf '\n===== %s =====\n' "$1"; }

sec "1. СИСТЕМА"
date
uname -a
echo "пользователь: $(whoami) (uid=$(id -u))"
echo "домашний каталог: $HOME"
echo "хост: $(hostname)"
uptime
free -h
df -h | head -10

sec "2. GPU"
if command -v nvidia-smi >/dev/null 2>&1; then
    nvidia-smi
else
    echo "nvidia-smi не найден"
fi

sec "3. ВЕРСИИ RUNTIME"
for c in python3 dotnet node git curl; do
    if command -v "$c" >/dev/null 2>&1; then
        printf '%-8s %s\n' "$c" "$("$c" --version 2>&1 | head -1)"
    else
        printf '%-8s НЕ УСТАНОВЛЕН\n' "$c"
    fi
done
if command -v dotnet >/dev/null 2>&1; then
    echo "--- dotnet --info (первые 25 строк) ---"
    dotnet --info 2>&1 | head -25
fi
echo "--- systemd ---"
systemctl --version 2>&1 | head -1

sec "4. ЗАНЯТЫЕ ПОРТЫ (слушающие)"
if command -v ss >/dev/null 2>&1; then
    ss -ltn 2>&1
else
    netstat -ltn 2>&1
fi
echo "--- проверка нужных нам портов (7800 пульт, 8080 Strata, 7801 SwarmUI) ---"
for p in 7800 8080 7801; do
    if (exec 3<>"/dev/tcp/127.0.0.1/$p") 2>/dev/null; then
        exec 3<&- 3>&-
        echo "порт $p: ЗАНЯТ"
    else
        echo "порт $p: свободен"
    fi
done

sec "5. ПОИСК КАТАЛОГОВ ДВИЖКОВ"
for d in /home /opt /srv /usr/local; do
    [ -d "$d" ] || continue
    find "$d" -maxdepth 4 -type d \
        \( -iname '*strata*' -o -iname '*swarmui*' -o -iname '*swarm*' \) \
        -not -path '*/node_modules/*' 2>/dev/null
done

sec "6. СОДЕРЖИМОЕ НАЙДЕННЫХ КАТАЛОГОВ"
FOUND=$(for d in /home /opt /srv /usr/local; do
    [ -d "$d" ] || continue
    find "$d" -maxdepth 4 -type d \
        \( -iname '*strata*' -o -iname '*swarmui*' -o -iname '*swarm*' \) \
        -not -path '*/node_modules/*' 2>/dev/null
done | sort -u)
if [ -z "$FOUND" ]; then
    echo "каталоги движков не найдены — укажи пути вручную"
else
    for d in $FOUND; do
        echo ""
        echo "--- $d ---"
        ls -la "$d" 2>&1 | head -40
    done
fi

sec "7. СКРИПТЫ ЗАПУСКА/ОСТАНОВКИ"
if [ -n "$FOUND" ]; then
    for d in $FOUND; do
        echo "--- $d: *.sh ---"
        find "$d" -maxdepth 2 -name '*.sh' 2>/dev/null
    done
else
    echo "нечего проверять"
fi

sec "8. CONFIG STRATA (host/port)"
if [ -n "$FOUND" ]; then
    for d in $FOUND; do
        for f in "$d"/strata-*.json; do
            [ -f "$f" ] || continue
            echo "--- $f ---"
            grep -Ei '"(host|port|host_port|api_host|web_port|listen)"' "$f" 2>&1 | head -20
        done
    done
fi
echo "--- ~/.config/fourgbvramstrata/ ---"
ls -la "$HOME/.config/fourgbvramstrata/" 2>&1 | head -20

sec "9. SYSTEMD: ЮНИТЫ И СОСТОЯНИЕ"
systemctl list-unit-files 2>&1 | grep -Ei 'strata|swarm|iinferences' || echo "нет юнитов strata/swarm/iinferences"
echo "--- запущенные сервисы ---"
systemctl list-units --type=service --state=running --no-pager 2>&1 | head -30

sec "10. ПРОЦЕССЫ ДВИЖКОВ СЕЙЧАС"
ps -eo pid,user,etime,args 2>&1 | grep -Ei 'strata|swarm|launch-linux|dotnet|ComfyUI' | grep -v grep \
    || echo "процессы движков не найдены"

sec "11. TMUX / SCREEN / RUЧНЫЙ ЗАПУСК"
tmux ls 2>&1 || echo "tmux: нет сессий или не установлен"
screen -ls 2>&1 || echo "screen: нет сессий или не установлен"
echo "--- история команд (последние 20 строк с движками) ---"
grep -Ehi 'strata|swarm|launch-linux|run-.*\.sh' "$HOME/.bash_history" 2>/dev/null | tail -20 \
    || echo "в истории нет следов запуска"

sec "12. АВТОЗАПУК СЕЙЧАС"
crontab -l 2>&1 | head -20 || echo "crontab пуст"
systemctl --user list-unit-files 2>&1 | grep -Ei 'strata|swarm|iinferences' || echo "нет user-юнитов"
ls "$HOME/.config/autostart/" 2>&1 | head -10 || echo "нет каталога autostart"

sec "13. ДАННЫЕ ДВИЖКОВ (объём)"
if [ -n "$FOUND" ]; then
    for d in $FOUND; do
        du -sh "$d" 2>/dev/null
    done
fi
du -sh "$HOME/4gbVramStrata-data" 2>/dev/null || echo "4gbVramStrata-data не найден в $HOME"

sec "ГОТОВО"
echo "Отчёт собран. Сохрани вывод в docs/host-facts.md или пришли файлом."