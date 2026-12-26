#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_i3_config.py — всё в одном: находит и чинит проблемы конфига i3.

Что делает:
  1) комментирует дубликаты bindsym (одна клавиша назначена дважды);
  2) комментирует битые title_format: пустой "" и критерий [id="..."];
  3) бэкапит конфиг с меткой времени;
  4) проверяет конфиг через `i3 -C`;
  5) перечитывает конфиг (i3-msg reload) и перезапускает st,
     чтобы новый терминал поднялся со шрифтом из exec-строки.

Запуск:
  python3 fix_i3_config.py                 # конфиг ~/.config/i3/config
  python3 fix_i3_config.py /путь/к/конфигу # свой путь
  python3 fix_i3_config.py --dry           # только показать, ничего не менять
  python3 fix_i3_config.py --no-restart    # починить, но не трогать st и reload

Обратный откат: конфиг лежит рядом с суффиксом .bak.ГГГГММДД_ЧЧММСС
"""

import argparse
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# ---------- Правила поиска проблем ----------

MOD_ALIASES = {
    "$mod": "mod4", "$mod3": "mod3", "$alt": "mod1",
    "$win": "mod4", "$super": "mod4", "$ctrl": "control", "$shift": "shift",
}

BINDSYM_RE = re.compile(
    r"^(?P<indent>\s*)bindsym\s+(?P<flags>(?:--\S+\s+)*)(?P<key>\S+)\s+(?P<cmd>.+?)\s*$"
)

# title_format без аргумента или с рантаймовым критерием [id="..."]
BAD_TITLE_RE = re.compile(r'title_format\s*(?:""|id="\d+")')


def key_identity(key: str) -> str:
    """$mod+Shift+Return -> mod4+return+shift: порядок модификаторов не важен."""
    parts = [p for p in key.split("+") if p]
    mods, keysym = parts[:-1], parts[-1]
    mods = [MOD_ALIASES.get(m.lower(), m.lower()) for m in mods]
    return "+".join(sorted(set(mods))) + "+" + keysym.lower()


# ---------- Основная логика ----------

def fix(config: Path, dry: bool) -> bool:
    original = config.read_text(encoding="utf-8").splitlines()
    fixed, seen, changed = [], {}, False

    for lineno, line in enumerate(original, 1):
        stripped = line.strip()

        # 1) битый title_format — пустая строка или критерий [id="..."]
        if BAD_TITLE_RE.search(stripped) and not stripped.startswith("#"):
            fixed.append(f"# FIX: {line}")
            changed = True
            print(f"[title_format] строка {lineno}: закомментирована")
            continue

        # 2) дубль bindsym — одна и та же клавиша во второй раз
        m = BINDSYM_RE.match(stripped)
        if m and not stripped.startswith("#"):
            ident = (m.group("flags").strip(), key_identity(m.group("key")))
            if ident in seen:
                fixed.append(f"# FIX: {line}  (дубль строки {seen[ident]})")
                changed = True
                print(f"[bindsym]      строка {lineno}: дубль {m.group('key')} — закомментирован")
                continue
            seen[ident] = lineno

        fixed.append(line)

    if not changed:
        print("Проблемных строк не найдено — конфиг чистый.")
        return False

    if dry:
        print("(dry-run: файл не изменён)")
        return True

    backup = config.with_name(config.name + f".bak.{datetime.now():%Y%m%d_%H%M%S}")
    shutil.copy2(config, backup)
    print(f"\nБэкап: {backup}")
    config.write_text("\n".join(fixed) + "\n", encoding="utf-8")
    print(f"Исправленный конфиг записан: {config}")
    return True


def check(config: Path) -> bool:
    if not shutil.which("i3"):
        print("i3 не найден в PATH — проверь вручную: i3 -C -c ~/.config/i3/config")
        return True
    r = subprocess.run(["i3", "-C", "-c", str(config)], capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if r.returncode == 0:
        print("Проверка i3 -C: чисто ✅")
        return True
    print(f"Проверка i3 -C нашла проблемы:\n{out}")
    return False


def reload_and_restart() -> None:
    def run(cmd):
        try:
            subprocess.run(cmd, check=False, capture_output=True)
        except FileNotFoundError:
            pass

    run(["i3-msg", "reload"])
    print("i3 перечитал конфиг (reload).")
    run(["pkill", "-x", "st"])
    print("st перезапущен — открой терминал через $mod+Return.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Чинит дубли bindsym и битые title_format в конфиге i3")
    ap.add_argument("config", nargs="?", default=None, help="путь к конфигу (по умолчанию ~/.config/i3/config)")
    ap.add_argument("--dry", action="store_true", help="только показать проблемы, не менять файл")
    ap.add_argument("--no-restart", action="store_true", help="не делать reload и не перезапускать st")
    args = ap.parse_args()

    path = Path(args.config).expanduser() if args.config else Path.home() / ".config/i3/config"
    if not path.exists():
        sys.exit(f"Файл не найден: {path}")

    fixed = fix(path, dry=args.dry)
    if args.dry:
        return

    if fixed and not check(path):
        print("\nПосле правки остались ошибки — смотри вывод выше.")
        sys.exit(1)

    if fixed and not args.no_restart:
        reload_and_restart()


if __name__ == "__main__":
    main()
