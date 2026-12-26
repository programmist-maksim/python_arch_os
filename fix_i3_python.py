#!/usr/bin/env python3
"""Патч для i3_python.py — исправляет зависание на xrdb.

Что делает:
1. run(["xrdb"]) -> run(["xrdb", "-query"])
   (xrdb без аргументов читает stdin и не завершается — отсюда TimeoutExpired)
2. В вызов subprocess.run внутри run() добавлен stdin=subprocess.DEVNULL,
   чтобы ни одна команда не могла повиснуть в ожидании ввода.

Резервная копия создаётся автоматически. Запуск повторно безопасен.
"""
import re
import shutil
import sys
import datetime
import pathlib


def main():
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "i3_python.py")
    if not path.exists():
        print(f"[!] Файл не найден: {path.resolve()}")
        sys.exit(1)

    src = path.read_text(encoding="utf-8")
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(path.name + ".bak." + stamp)
    shutil.copy2(path, backup)
    print(f"[i] Резервная копия: {backup.name}")

    changed = []

    # 1. xrdb -> xrdb -query
    pat_xrdb = re.compile(r'run\(\s*\[\s*"xrdb"\s*,?\s*"-query"?\s*\]\s*\)')
    # только если ещё не исправлено
    pat_xrdb_old = re.compile(r'run\(\s*\[\s*"xrdb"\s*\]\s*\)')
    src, n1 = pat_xrdb_old.subn('run(["xrdb", "-query"])', src)
    if n1:
        changed.append(f'run(["xrdb"]) -> run(["xrdb", "-query"]) — {n1} замена(ы)')

    # 2. stdin=subprocess.DEVNULL в вызове subprocess.run внутри run()
    pat_sub = re.compile(
        r'subprocess\.run\(\s*cmd,\s*capture_output=True,\s*text=True,'
        r'\s*timeout=(\d+)\s*\)'
    )

    def add_devnull(m):
        timeout = m.group(1)
        return (
            "subprocess.run(cmd, capture_output=True, text=True, "
            f"timeout={timeout}, stdin=subprocess.DEVNULL)"
        )

    src, n2 = pat_sub.subn(add_devnull, src)
    if n2:
        changed.append("в subprocess.run добавлен stdin=subprocess.DEVNULL — %d замена(ы)" % n2)

    if not changed:
        print("[!] Ничего не изменено: паттерны не найдены или уже исправлено.")
        print("    Проверьте строку с run([\"xrdb\"]) и вызов subprocess.run в run().")
        sys.exit(0)

    path.write_text(src, encoding="utf-8")
    for c in changed:
        print(f"[+] {c}")
    print("[OK] Патч применён. Теперь запустите скрипт установки заново.")


if __name__ == "__main__":
    main()
