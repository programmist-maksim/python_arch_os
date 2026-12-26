#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_and_run.py — правит i3_python.py и сразу запускает его.
Гарантирует, что запускается именно пропатченный файл.
Использование:  python3 fix_and_run.py [путь_к_i3_python.py]
"""
import ast
import re
import shutil
import subprocess
import sys
import time
import os

def main():
    # 0. Не даём запускать от root: конфиги пользователя и DISPLAY у него
    if os.geteuid() == 0:
        print("[!!] Скрипт запущен от root. Перезапустите БЕЗ sudo:")
        print("     python3 fix_and_run.py")
        sys.exit(1)

    target = sys.argv[1] if len(sys.argv) > 1 else "i3_python.py"
    target = os.path.abspath(target)

    if not os.path.isfile(target):
        print(f"[!] Файл не найден: {target}")
        sys.exit(1)

    print(f"[*] Файл: {target}")
    print(f"[*] До правки, строка с xrdb:")
    with open(target, encoding="utf-8") as f:
        src = f.read()
    for i, line in enumerate(src.splitlines(), 1):
        if "xrdb" in line or "experimental-backends" in line or "capture_output=True" in line:
            print(f"    {i}: {line.strip()}")

    changes = []

    # 1. xrdb -> xrdb -query
    new = src.replace('run(["xrdb"])', 'run(["xrdb", "-query"])')
    if new != src:
        changes.append('run(["xrdb"]) -> run(["xrdb", "-query"])')
        src = new

    # 2. stdin=DEVNULL во всех subprocess.run внутри файла (кроме уже исправленных)
    pattern = r"subprocess\.run\(([^()]*)\)"
    def add_devnull(m):
        args = m.group(1)
        if "stdin=" in args:
            return m.group(0)
        return f"subprocess.run({args.rstrip()}, stdin=subprocess.DEVNULL)"
    new = re.sub(pattern, add_devnull, src)
    if new != src:
        changes.append("subprocess.run: добавлен stdin=subprocess.DEVNULL")
        src = new

    # 3. Убираем устаревший флаг picom --experimental-backends (picom 10+)
    new = src.replace('"--experimental-backends", ', "").replace("'--experimental-backends', ", "")
    new = new.replace(" --experimental-backends", "")
    if new != src:
        changes.append("убран флаг picom --experimental-backends")
        src = new

    if not changes:
        print("[OK] Править нечего — файл уже исправлен.")
    else:
        # Проверка синтаксиса перед записью
        try:
            ast.parse(src)
        except SyntaxError as e:
            print(f"[!!] Правка сломала бы синтаксис ({e}) — файл не изменён.")
            sys.exit(1)

        backup = f"{target}.bak.{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(target, backup)
        print(f"[+] Резервная копия: {os.path.basename(backup)}")
        with open(target, "w", encoding="utf-8") as f:
            f.write(src)
        for c in changes:
            print(f"[+] {c}")
        print("[OK] Патч применён.")

    # 4. Контроль: показываем, что теперь в файле
    print("[*] После правки:")
    with open(target, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if "xrdb" in line or "experimental-backends" in line or "DEVNULL" in line:
                print(f"    {i}: {line.strip()}")

    # 5. Запускаем установщик той же командой, что и раньше — но уже исправленный файл
    print("\n[*] Запускаю установку: python3", os.path.basename(target), "\n")
    sys.exit(subprocess.call([sys.executable, target]))

if __name__ == "__main__":
    main()
