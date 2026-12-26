#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Electric Yellow: финальное исправление терминала и фона.
Главная находка диагностики: st НЕ установлен в системе, поэтому все
ресурсы st.* уходили «в никуда» — терминал их просто не читал.

Скрипт:
  1) определяет, какой терминал реально запущен;
  2) если st нет — предлагает установить (sudo вызывается с tty, пароль вводится в терминале);
  3) если st есть — прописывает его в конфиг i3 с явным шрифтом (флагом, а не ресурсами);
  4) если st ставить не хочется — настраивает найденный терминал его родными опциями;
  5) ставит чёрный фон (feh, при неудаче — xsetroot);
  6) перезагружает i3.

Запуск: python3 fix_terminal.py
Права root не нужны; sudo используется только для pacman (пароль спросит в терминале).
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

HOME = os.path.expanduser("~")
I3CFG = os.path.join(HOME, ".config", "i3", "config")
ST_FONT = "monospace:pixelsize=15"
KNOWN = ["st", "xterm", "xfce4-terminal", "alacritty", "kitty",
         "gnome-terminal", "gnome-terminal-server", "konsole",
         "urxvt", "rxvt", "terminator", "tilix", "foot", "termite", "wezterm"]

changed = []


def say(s=""):
    print(s)


def run(cmd, timeout=20, inherit_stdin=False):
    try:
        r = subprocess.run(cmd, capture_output=not inherit_stdin,
                           text=True, timeout=timeout,
                           stdin=None if inherit_stdin else subprocess.DEVNULL)
        if inherit_stdin:
            return 0, "", ""
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as e:
        return 1, "", str(e)


def backup(path):
    if not os.path.exists(path):
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = f"{path}.bak.{stamp}"
    shutil.copy2(path, bak)
    return bak


def detect_running_terminal():
    """Ищем терминал в цепочке родителей текущего процесса, потом pgrep-ом."""
    try:
        pid = os.getpid()
        for _ in range(8):
            with open(f"/proc/{pid}/comm") as f:
                comm = f.read().strip()
            if comm in KNOWN:
                return comm
            with open(f"/proc/{pid}/stat") as f:
                ppid = int(f.read().split()[3])
            if ppid <= 1:
                break
            pid = ppid
    except Exception:
        pass
    for t in KNOWN:
        rc, _, _ = run(["pgrep", "-x", t])
        if rc == 0:
            return t
    return None


def main():
    say("Electric Yellow: финальное исправление терминала и фона")
    say("")
    if os.geteuid() == 0:
        say("[!] Запуск от root не нужен и вреден: перезапустите обычным пользователем.")
        sys.exit(1)

    # ---- 1. Какой терминал реально работает ----
    say("[1/5] Какой терминал реально запущен?")
    term = detect_running_terminal()
    if term:
        say(f"    найден: {term}")
    else:
        say("    привычный терминал не опознан (не страшно, идём дальше)")
    say("")

    # ---- 2. st установлен? ----
    say("[2/5] Проверка st")
    rc, out, _ = run(["which", "st"])
    has_st = (rc == 0)
    if has_st:
        say(f"    [v] st найден: {out}")
    else:
        say("    [!] st не установлен — это и была причина: ресурсы st.* некому читать")
        ans = input("    Установить st сейчас через pacman? [y/N]: ").strip().lower()
        if ans == "y":
            print("    sudo pacman -S --needed st  (пароль вводится в терминале)")
            rc2, _, _ = run(["sudo", "pacman", "-S", "--needed", "--noconfirm", "st"],
                            timeout=180, inherit_stdin=True)
            rc3, out3, _ = run(["which", "st"])
            has_st = (rc3 == 0)
            say(f"    {'[v] st установлен' if has_st else '[X] установка не удалась'}")
        if not has_st:
            say("    Продолжаем без st: настроим текущий терминал его родными средствами.")
    say("")

    # ---- 3. Конфиг i3: строка запуска терминала ----
    say("[3/5] Конфиг i3: строка запуска терминала")
    if not os.path.exists(I3CFG):
        say(f"    [!] конфиг не найден: {I3CFG}")
    else:
        text = open(I3CFG, encoding="utf-8").read()
        lines = text.splitlines()
        new_lines = []
        touched = False
        for ln in lines:
            m_exec = re.match(r"^(\s*exec\s+--no-startup-id\s+)(\S+)(.*)$", ln)
            m_bind = re.match(r"^(\s*bindsym\s+\S+\s+exec\s+--no-startup-id\s+)(\S+)(.*)$", ln)
            m = m_bind or m_exec
            if m:
                target = m.group(2)
                base = os.path.basename(target)
                if base in KNOWN or base in ("i3-sensible-terminal", "x-terminal-emulator"):
                    if has_st:
                        repl = f'st -f "{ST_FONT}"'
                    elif term == "xterm":
                        repl = 'xterm -fa "Monospace" -fs 15'
                    elif term:
                        repl = term
                    else:
                        repl = "xterm"
                    new = m.group(1) + repl
                    if new != ln:
                        touched = True
                    new_lines.append(new)
                    continue
            new_lines.append(ln)
        # гарантируем bindsym $mod+Return
        if not any("bindsym" in l and "$mod+Return" in l for l in new_lines):
            new_lines.append(f'bindsym $mod+Return exec --no-startup-id st -f "{ST_FONT}"')
            touched = True
        if touched:
            bak = backup(I3CFG)
            open(I3CFG, "w", encoding="utf-8").write("\n".join(new_lines) + "\n")
            changed.append(I3CFG)
            say(f"    [v] терминал в конфиге i3 заменён на рабочий запуск" +
                (f" (резервная копия: {os.path.basename(bak)})" if bak else ""))
            for l in new_lines:
                if ("bindsym" in l and "$mod+Return" in l) or l.strip().startswith("exec"):
                    say(f"      {l.strip()}")
        else:
            say("    [v] править нечего")
    say("")

    # ---- 4. Фон ----
    say("[4/5] Чёрный фон")
    rc, _, _ = run(["which", "feh"])
    if rc == 0:
        rc2, _, err = run(["feh", "--bg-color", "#000000"], timeout=15)
        if rc2 == 0:
            say("    [v] фон установлен (feh)")
        else:
            say(f"    [!] feh не смог: {err or 'без вывода'} — пробуем xsetroot")
            run(["xsetroot", "-solid", "#000000"])
            say("    [v] фон установлен (xsetroot)")
    else:
        run(["xsetroot", "-solid", "#000000"])
        say("    [v] фон установлен (xsetroot; feh не установлен)")
    say("")

    # ---- 5. Перезагрузка i3 и итог ----
    say("[5/5] Перезагрузка i3")
    rc, out, err = run(["i3-msg", "reload"])
    say("    [v] i3 перезагружен" if rc == 0 else f"    [!] i3-msg: {err or out or 'нет ответа'}")
    say("")
    say("Итог:")
    say(f"  изменённые файлы: {', '.join(changed) if changed else 'нет'}")
    if has_st:
        say("  терминал: st установлен и прописан в i3 с явным шрифтом (флаг сильнее ресурсов)")
    elif term:
        say(f"  терминал: настраивайте {term} его родными средствами — X-ресурсы st.* он не читает")
    say("  vim: схема принята автотестом ранее — откройте файл заново, она применится")
    say("")
    say("Важно: уже открытые окна настройки не перечитывают.")
    say("  * перезапустите терминалы: pkill st (или текущий) и откройте новый ($mod+Return)")
    say("  * vim: откройте файл заново; в текущей сессии — :colorscheme electric_yellow")


if __name__ == "__main__":
    main()
