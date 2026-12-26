#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_picom.py — патч для i3_python.py: чинит запуск picom.

Что делает:
  1. Убирает устаревший флаг --experimental-backends (в picom >= 10 он убран).
  2. Переводит запуск picom на неблокирующий subprocess.Popen:
     скрипт больше не будет «висеть» на picom и сразу продолжит установку.
  3. Передаёт picom DISPLAY из окружения, чтобы он видел X-сессию пользователя.
  4. Добавляет в main() предупреждение, если скрипт запущен через sudo
     (picom от root не видит дисплей пользователя).

Скрипт идемпотентный: повторный запуск ничего не сломает.
Перед правками создаётся резервная копия.

Запуск (БЕЗ sudo):
    python3 fix_picom.py i3_python.py
"""

import re
import sys
import shutil
from datetime import datetime
from pathlib import Path

SUDO_MARKER = "# [fix_picom] предупреждение о sudo"


def make_backup(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = path.with_name(path.name + f".bak.{stamp}")
    shutil.copy2(path, backup)
    return backup


def patch_remove_old_flag(src: str, changes: list) -> str:
    new, n = re.subn(r"[ \t]*--experimental-backends\b", "", src)
    if n:
        changes.append(f"убран устаревший флаг --experimental-backends ({n} вхождение(й))")
    return new


def patch_popen_picom(src: str, changes: list) -> str:
    """Заменяет блокирующий запуск picom (run/subprocess.run) на Popen-демона."""
    popen_call = (
        'subprocess.Popen(["picom"], stdout=subprocess.DEVNULL, '
        'stderr=subprocess.DEVNULL, start_new_session=True, '
        'env={"DISPLAY": __import__("os").environ.get("DISPLAY", ":0")})'
    )
    patterns = [
        r"(?<![\w.])run\(\s*\[\s*['\"]picom['\"][^\]]*?\]\s*\)",
        r"subprocess\.run\(\s*\[\s*['\"]picom['\"][^\]]*?\]\s*(?:,[^)]*?)?\)",
    ]
    total = 0
    for pat in patterns:
        new, n = re.subn(pat, popen_call, src)
        src, total = new, total + n
    if total:
        changes.append(
            f"запуск picom переведён на неблокирующий subprocess.Popen ({total} место(а))"
        )
    return src


def patch_sudo_warning(src: str, changes: list) -> str:
    if SUDO_MARKER in src:
        return src
    warn_code = (
        f'    {SUDO_MARKER}\n'
        '    import os as _os\n'
        '    if _os.geteuid() == 0:\n'
        '        print("[!!] Скрипт запущен от root: picom не увидит ваш дисплей.")\n'
        '        print("     Перезапустите без sudo: python3 i3_python.py")\n'
    )
    new, n = re.subn(r"(def main\s*\([^)]*\)\s*:\n)", r"\1" + warn_code, src, count=1)
    if n:
        changes.append("добавлено предупреждение при запуске через sudo")
        return new
    return src


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "i3_python.py"
    path = Path(target)
    if not path.exists():
        print(f"[!] Файл {target} не найден. Запустите из папки проекта или укажите путь:")
        print(f"    python3 fix_picom.py /путь/к/i3_python.py")
        sys.exit(1)

    src = path.read_text(encoding="utf-8")
    changes: list = []

    src = patch_remove_old_flag(src, changes)
    src = patch_popen_picom(src, changes)
    src = patch_sudo_warning(src, changes)

    if not changes:
        print("[OK] Править нечего: picom уже запускается корректно или паттерны не найдены.")
        print("     Если picom всё же не стартует — пришлите i3_python.py целиком.")
        return

    backup = make_backup(path)
    path.write_text(src, encoding="utf-8")
    print(f"[i] Резервная копия: {backup.name}")
    for c in changes:
        print(f"[+] {c}")
    print("[OK] Патч применён. Теперь запустите установку БЕЗ sudo:")
    print(f"    python3 {path.name}")


if __name__ == "__main__":
    main()
