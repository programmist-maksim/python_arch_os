#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Electric Yellow: установка st и настройка терминала.
Запуск: python3 fix_st.py  (без sudo; пароль спросит pacman сам)
"""

import os
import re
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
I3_CONFIG = os.path.join(HOME, ".config", "i3", "config")
XRES = os.path.join(HOME, ".Xresources")
FONT = "monospace:pixelsize=15"
ST_LAUNCH = f'st -f "{FONT}"'

ok = lambda s: print(f"  [\u2713] {s}")
warn = lambda s: print(f"  [!] {s}")


def run_quiet(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10,
                           stdin=subprocess.DEVNULL)
        return r.returncode == 0, r.stdout.strip()
    except Exception:
        return False, ""


def current_terminal_hint():
    """Печатает цепочку процессов до текущего терминала — чисто информация."""
    pid = os.getppid()
    chain = []
    for _ in range(4):
        okc, out = run_quiet(["ps", "-o", "comm=", "-p", str(pid)])
        if not okc or not out:
            break
        chain.append(out)
        okc, out = run_quiet(["ps", "-o", "ppid=", "-p", str(pid)])
        if not okc or not out:
            break
        pid = out.strip()
    if chain:
        print(f"  Терминал, в котором вы сейчас работаете: {' <- '.join(chain)}")
        if "st" not in " ".join(chain):
            print("  Это НЕ st — именно поэтому прошлые настройки st не имели эффекта.")


def is_st_exec(line):
    """True только если строка exec/exec_always запускает именно st."""
    m = re.match(r"\s*(exec|exec_always)\b(.*)$", line)
    if not m:
        return False
    toks = [t for t in m.group(2).split() if t != "--no-startup-id"]
    return bool(toks) and toks[0] == "st"


def patch_i3_config():
    if not os.path.exists(I3_CONFIG):
        warn(f"конфиг i3 не найден: {I3_CONFIG}")
        return False

    ts = time.strftime("%Y%m%d-%H%M%S")
    backup = f"{I3_CONFIG}.bak.{ts}"
    shutil.copy2(I3_CONFIG, backup)
    ok(f"резервная копия: {os.path.basename(backup)}")

    with open(I3_CONFIG, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()

    # индексы строк bindsym ...+Return: заменяем только последнюю, остальные убираем
    bind_idx = [i for i, ln in enumerate(lines)
                if re.search(r"bindsym\s+\S+\+Return", ln)]
    keep_bind = bind_idx[-1] if bind_idx else None

    new, dropped, has_bind = [], 0, False
    for i, ln in enumerate(lines):
        if re.search(r"bindsym\s+\S+\+Return", ln):
            if i != keep_bind:
                continue  # дубль строки $mod+Return убираем
            ln = f"bindsym $mod+Return exec --no-startup-id {ST_LAUNCH}"
            has_bind = True
        elif is_st_exec(ln):
            dropped += 1
            continue  # старые exec st удаляем, чтоб не плодить
        new.append(ln)

    if not has_bind:
        new.append(f"bindsym $mod+Return exec --no-startup-id {ST_LAUNCH}")
    if not any(is_st_exec(l) for l in new):
        new.append(f"exec --no-startup-id {ST_LAUNCH}")

    with open(I3_CONFIG, "w", encoding="utf-8") as f:
        f.write("\n".join(new) + "\n")

    ok(f"$mod+Return теперь открывает st с шрифтом {FONT}")
    if dropped:
        ok(f"удалено старых строк запуска st: {dropped}")
    ok("автозапуск st прописан в конфиг i3")

    okc, _ = run_quiet(["i3", "-C", "-c", I3_CONFIG])
    if okc:
        ok("конфиг i3 валиден (i3 -C)")
    return True


def main():
    if os.geteuid() == 0:
        print("Запускайте без sudo: python3 fix_st.py")
        sys.exit(1)

    print("Electric Yellow: терминал st — установка и настройка\n")
    print("[1/4] Что запущено сейчас")
    current_terminal_hint()

    print("\n[2/4] Установка st")
    if shutil.which("st"):
        ok("st уже установлен")
    else:
        print("  Пакет есть в официальных репозиториях Arch — ставим через pacman.")
        rc = subprocess.call(["sudo", "pacman", "-S", "--needed", "st"])
        if rc != 0 or not shutil.which("st"):
            warn("не удалось установить st автоматически.")
            print("  Попробуйте вручную: sudo pacman -S st")
            print("  Если pacman ответит «не найден», нужен репозиторий extra:")
            print("  проверьте [extra] в /etc/pacman.conf (обычно включён по умолчанию).")
            sys.exit(1)
        ok("st установлен")

    print("\n[3/4] Применение X-ресурсов st (цвета из .Xresources)")
    if os.path.exists(XRES):
        okc, _ = run_quiet(["xrdb", "-merge", XRES])
        if okc:
            ok("ресурсы применены (xrdb -merge)")
        else:
            warn("xrdb -merge не отработал")
    else:
        warn(f"{XRES} не найден — цвета возьмутся из сборки st по умолчанию")

    print("\n[4/4] Конфиг i3")
    if not patch_i3_config():
        sys.exit(1)

    okc, out = run_quiet(["i3-msg", "reload"])
    if okc:
        ok("i3 перезагружен (i3-msg reload)")

    print("\nГотово. Что дальше:")
    print("  1. Закройте старые окна терминала вручную ($mod+Shift+Q) —")
    print("     они не st, и ресурсы к ним неприменимы.")
    print("  2. Откройте новый терминал: $mod+Return — это будет st с шрифтом 15px.")
    print("  3. Vim уже настроен: просто откройте файл заново.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nПрервано.")
