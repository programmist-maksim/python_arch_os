#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_bashrc.py — чинит ~/.bashrc после arch_i3_setup.py.

Что делает:
  1. Делает бэкап ~/.bashrc -> ~/.bashrc.bak-<дата-время>
  2. Удаляет сломанный блок "# --- tema Python ..." (от строки маркера до конца)
  3. Записывает этот блок заново — с корректными кавычками в PROMPT_COMMAND
  4. Восстанавливает ~/.config/snake_bar.awk, если его нет
  5. Проверяет итог через bash -n и откатывается на бэкап при ошибке

Запуск:  python3 fix_bashrc.py
         python3 fix_bashrc.py --check   (только проверить, ничего не менять)
"""

import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
BASHRC = HOME / ".bashrc"
AWK = HOME / ".config" / "snake_bar.awk"
MARKER = "tema Python"          # начало блока от arch_i3_setup.py
SNAKE_TAG = "arch_i3_setup.py"  # чтобы трогать только свой блок

# Блок, который скрипт добавляет в .bashrc (кавычки в PROMPT_COMMAND теперь целые)
BLOCK = r"""# --- tema Python (dobavleno arch_i3_setup.py) ---
export LANG=ru_RU.UTF-8
export LC_MESSAGES=ru_RU.UTF-8
alias pacs='sudo pacman'
snake_bar() { awk -f "$HOME/.config/snake_bar.awk"; return ${PIPESTATUS[0]} ; }
pacman() { command sudo pacman "$@" && snake_bar; }
PROMPT_COMMAND='PS1="\[\e[38;5;27m\]\w\[\e[0m\] \[\e[38;5;220m\]❯\[\e[0m\] "'
"""

# snake_bar.awk — анимация прогресса: ( 3/12) [######------------] 50%
AWK_SCRIPT = r"""# --- snake_bar.awk: змейка-прогресс для pacman (arch_i3_setup.py) ---
BEGIN {
    steps = 20
    total = -1
    done  = 0
}
/^\[[0-9]+\/[0-9]+\]/ {
    line = substr($0, 2)
    split(line, a, "/")
    done  = a[1] + 0
    total = a[2] + 0
    pct  = (total > 0) ? int(100 * done / total) : 0
    fill = int(steps * pct / 100)
    bar = ""
    for (i = 0; i < steps; i++) bar = bar (i < fill ? "#" : "-")
    printf "\r\033[1;33m(%2d/%d) [%s] %3d%%\033[0m ", done, total, bar, pct
    fflush()
}
/(error|ошибка|ОШИБКА|failed|сбой)/ {
    printf "\n\033[1;31m✘ %s\033[0m\n", $0
    fflush()
}
END {
    if (total < 0) total = done
    if (total > 0 && done >= total)
        printf "\r\033[1;32m✔ Готово: пакетов обработано: %d\033[0m          \n", total
    else if (total > 0)
        printf "\n\033[1;31m✘ Прервано на %d из %d\033[0m\n", done, total
    else
        printf "\n"
    fflush()
}
"""

C_Y = "\033[1;33m"  # жёлтый
C_G = "\033[1;32m"  # зелёный
C_R = "\033[1;31m"  # красный
C_B = "\033[1;36m"  # голубой
C_0 = "\033[0m"

CHECK_ONLY = "--check" in sys.argv


def say(color, text):
    print(f"{color}{text}{C_0}")


def main():
    say(C_B, "=== fix_bashrc.py — починка ~/.bashrc ===")

    # 1. Читаем текущий .bashrc
    if BASHRC.exists():
        text = BASHRC.read_text(encoding="utf-8", errors="replace")
    else:
        text = "# ~/.bashrc\n\n[[ $- != *i* ]] && return\n\n"
        say(C_Y, "~/.bashrc не найден — создам с нуля.")

    # 2. Бэкап
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = HOME / f".bashrc.bak-{stamp}"
    if not CHECK_ONLY:
        if BASHRC.exists():
            shutil.copy2(BASHRC, backup)
            say(C_Y, f"Бэкап: {backup}")

    # 3. Вырезаем сломанный блок от маркера до конца файла
    lines = text.splitlines()
    cut_at = None
    for i, line in enumerate(lines):
        if MARKER in line:
            cut_at = i
            break
    if cut_at is not None:
        kept = "\n".join(lines[:cut_at]).rstrip("\n")
        say(C_Y, f"Удалён сломанный блок: строки {cut_at + 1}-{len(lines)} файла.")
    else:
        kept = text.rstrip("\n")
        say(C_Y, "Блок от arch_i3_setup.py не найден — просто добавлю его заново.")

    new_text = (kept + "\n\n" + BLOCK) if kept.strip() else BLOCK

    # 4. snake_bar.awk — восстановить, если нет
    awk_ok = AWK.exists() and AWK.stat().st_size > 0
    if not awk_ok and not CHECK_ONLY:
        AWK.parent.mkdir(parents=True, exist_ok=True)
        AWK.write_text(AWK_SCRIPT, encoding="utf-8")
        AWK.chmod(0o644)
        say(C_Y, f"Восстановлен {AWK}")
    elif awk_ok:
        say(C_G, f"{AWK} на месте — не трогаю.")
    else:
        say(C_Y, f"[check] {AWK} отсутствует — будет восстановлен без --check.")

    if CHECK_ONLY:
        r = subprocess.run(["bash", "-n", str(BASHRC)], capture_output=True, text=True)
        if r.returncode == 0:
            say(C_G, "OK: текущий ~/.bashrc синтаксически корректен.")
        else:
            say(C_R, "Ошибка синтаксиса ~/.bashrc:")
            print(r.stderr.strip())
        return

    # 5. Пишем новый .bashrc
    BASHRC.write_text(new_text, encoding="utf-8")
    BASHRC.chmod(0o644)

    # 6. Валидация с откатом
    r = subprocess.run(["bash", "-n", str(BASHRC)], capture_output=True, text=True)
    if r.returncode == 0:
        say(C_G, "OK: bash -n не нашёл ошибок — ~/.bashrc починен.")
        print()
        print("Дальше:")
        print("  1) exit            - выйти из сессии")
        print("  2) войти заново    - ошибка при входе исчезнет, промпт станет синим с жёлтой стрелкой")
        print("  3) startx          - запустить i3")
    else:
        say(C_R, "Что-то не так даже после правки - откатываюсь на бэкап.")
        shutil.copy2(backup, BASHRC)
        print(r.stderr.strip())
        say(C_R, f"Исходный файл сохранён в {backup}. Пришлите его мне.")


if __name__ == "__main__":
    main()
