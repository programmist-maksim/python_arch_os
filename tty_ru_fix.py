#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tty_ru_fix.py — фикс кириллицы в TTY-консоли Arch Linux.

Ставит кириллический шрифт консоли (ter-122n / cyr-sun16) на текущую сессию
и закрепляет его в /etc/vconsole.conf, чтобы после перезагрузки русский
текст не превращался в квадратики. Опционально включает русскую раскладку.

Использование:
    python3 tty_ru_fix.py                 # применить (шрифт + vconsole.conf)
    python3 tty_ru_fix.py --dry-run       # показать план без изменений
    python3 tty_ru_fix.py --check         # диагностика текущего состояния
    python3 tty_ru_fix.py --ru-keymap     # + русская раскладка (правый Alt)
    python3 tty_ru_fix.py --font cyr-sun16

Скрипт нельзя запускать под root напрямую: он сам вызывает sudo,
чтобы бэкапы легли в домашнюю папку пользователя.
"""

import os
import sys
import shutil
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

# ---------------------------------------------------------------------------
# Константы
# ---------------------------------------------------------------------------

# Порядок = приоритет выбора шрифта
CANDIDATE_FONTS = [
    "ter-122n",        # terminus-font 12x22 — читабельный (пакет terminus-font)
    "ter-v32n",        # terminus, крупный (для hi-dpi)
    "cyr-sun16",       # из пакета kbd, есть в системе почти всегда
    "UniCyr_8x16",
    "latarcyrheb-sun16",
]

FONT_DIRS = [
    Path("/usr/share/kbd/consolefonts"),
    Path("/usr/share/consolefonts"),
]

VCONSOLE_CONF = Path("/etc/vconsole.conf")

BACKUP_DIR = Path.home() / ".config" / "tty_ru_fix" / "backups"
MAX_BACKUPS = 5


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def is_root() -> bool:
    return os.geteuid() == 0


def sudo_prefix() -> list:
    """Префикс команды: пустой под root, иначе sudo."""
    if is_root():
        return []
    if shutil.which("sudo") is None:
        print("[-] sudo не найден, а нужны права root")
        sys.exit(1)
    return ["sudo"]


def run(cmd: list):
    """Запускает команду, возвращает (returncode, stdout)."""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return proc.returncode, proc.stdout
    except (subprocess.TimeoutExpired, OSError):
        return 1, ""


def make_backup(path: Path) -> Path:
    """Копирует файл в бэкап-каталог с меткой времени; чистит старые копии."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"{path.name}.bak.{stamp}"
    shutil.copy2(path, dest)

    # храним только последние MAX_BACKUPS копий этого файла
    same = sorted(BACKUP_DIR.glob(f"{path.name}.bak.*"))
    for old in same[:-MAX_BACKUPS]:
        try:
            old.unlink()
        except OSError:
            pass
    return dest


def find_font_file(font: str) -> bool:
    """Проверяет, есть ли шрифт в каталогах консольных шрифтов."""
    suffixes = (".psfu.gz", ".psfu", ".psf.gz", ".psf", ".fnt.gz", ".fnt", "")
    for d in FONT_DIRS:
        if not d.is_dir():
            continue
        for suffix in suffixes:
            if (d / (font + suffix)).exists():
                return True
    return False


def available_fonts() -> list:
    """Список кириллических шрифтов, реально присутствующих в системе."""
    return [f for f in CANDIDATE_FONTS if find_font_file(f)]


def current_vconsole_font() -> str:
    """Читает FONT= из /etc/vconsole.conf, если файл есть."""
    if not VCONSOLE_CONF.exists():
        return "(файла нет)"
    try:
        for line in VCONSOLE_CONF.read_text().splitlines():
            line = line.strip()
            if line.startswith("FONT="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return "(не задан)"


def write_vconsole(font: str, ru_keymap: bool, dry_run: bool) -> bool:
    """Обновляет /etc/vconsole.conf: FONT=..., опционально KEYMAP=ru."""
    lines = []
    if VCONSOLE_CONF.exists():
        lines = VCONSOLE_CONF.read_text().splitlines()

    new_lines = []
    font_set = False
    keymap_set = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("FONT="):
            new_lines.append('FONT="' + font + '"')
            font_set = True
        elif stripped.startswith("KEYMAP=") and ru_keymap:
            new_lines.append('KEYMAP="ru"')
            keymap_set = True
        else:
            new_lines.append(line)
    if not font_set:
        new_lines.append('FONT="' + font + '"')
    if ru_keymap and not keymap_set:
        new_lines.append('KEYMAP="ru"')

    if dry_run:
        print("[dry-run] Записал бы в /etc/vconsole.conf:")
        for line in new_lines:
            print("    " + line)
        return True

    if VCONSOLE_CONF.exists():
        bak = make_backup(VCONSOLE_CONF)
        print(f"[+] Бэкап: {bak}")

    try:
        tmp = "/tmp/.vconsole.conf.tty_ru_fix"
        Path(tmp).write_text("\n".join(new_lines) + "\n")
        rc, _ = run(sudo_prefix() + ["cp", tmp, str(VCONSOLE_CONF)])
        Path(tmp).unlink(missing_ok=True)
        if rc != 0:
            print("[-] Не удалось записать /etc/vconsole.conf (нужен sudo)")
            return False
    except OSError as e:
        print(f"[-] Ошибка записи: {e}")
        return False

    note = f"[+] В /etc/vconsole.conf записано: FONT={font}"
    if ru_keymap:
        note += ", KEYMAP=ru"
    print(note)
    return True


def apply_font(font: str, dry_run: bool) -> bool:
    """Применяет шрифт к текущей консоли через setfont."""
    if dry_run:
        print(f"[dry-run] Выполнил бы: setfont {font}")
        return True
    rc, _ = run(sudo_prefix() + ["setfont", font])
    if rc != 0:
        print(f"[-] setfont {font} не сработал (код {rc})")
        return False
    print(f"[+] Шрифт применён к текущей консоли: {font}")
    return True


def apply_keymap(dry_run: bool) -> bool:
    """Загружает русскую раскладку в текущую консоль."""
    if dry_run:
        print("[dry-run] Выполнил бы: loadkeys ru")
        return True
    rc, _ = run(sudo_prefix() + ["loadkeys", "ru"])
    if rc != 0:
        print("[-] loadkeys ru не сработал")
        return False
    print("[+] Русская раскладка загружена (латиница — через правый Alt)")
    return True


# ---------------------------------------------------------------------------
# Режимы работы
# ---------------------------------------------------------------------------

def do_check() -> int:
    print("=== Диагностика кириллицы в TTY ===")
    print()
    exists = "есть" if VCONSOLE_CONF.exists() else "НЕТ"
    print(f"[1] Файл /etc/vconsole.conf: {exists}")
    print(f"    Текущий FONT= {current_vconsole_font()}")
    print()
    avail = available_fonts()
    if avail:
        fonts_line = ", ".join(avail)
    else:
        fonts_line = "НЕ НАЙДЕНЫ"
    print(f"[2] Кириллические шрифты в системе: {fonts_line}")
    if not avail:
        print("    Установите пакет: sudo pacman -S terminus-font kbd")
    print()
    rc, out = run(["/bin/sh", "-c", "fgconsole 2>/dev/null"])
    if rc == 0 and out.strip():
        console = "tty" + out.strip()
    else:
        console = "не определена (вероятно, графическая сессия — это нормально)"
    print(f"[3] Текущая консоль: {console}")
    return 0


def pick_font(requested: str):
    """Возвращает шрифт: запрошенный, если есть в системе, иначе фолбэк."""
    if find_font_file(requested):
        return requested, False
    avail = available_fonts()
    if not avail:
        return None, False
    return avail[0], True


def do_dry_run(args) -> int:
    print("=== План действий (без изменений) ===")
    font, fallback = pick_font(args.font)
    if font is None:
        print("[-] Кириллических шрифтов нет. Установите: sudo pacman -S terminus-font")
        return 1
    if fallback:
        print(f"[!] Запрошенный шрифт {args.font} не найден, будет взят {font}")
    print(f"[1] setfont {font} — применить шрифт к текущей консоли")
    vconsole_note = '[2] /etc/vconsole.conf — записать FONT="' + font + '"'
    if args.ru_keymap:
        vconsole_note += ', KEYMAP="ru"'
    print(vconsole_note)
    if args.ru_keymap:
        print("[3] loadkeys ru — включить русскую раскладку")
    print("[4] Бэкап старого vconsole.conf в", BACKUP_DIR)
    return 0


def do_apply(args) -> int:
    font, fallback = pick_font(args.font)
    if font is None:
        print("[-] Кириллический шрифт не найден в системе.")
        print("    Установите: sudo pacman -S terminus-font kbd")
        return 1
    if fallback:
        print(f"[!] Шрифт {args.font} не найден, использую {font}")

    ok = apply_font(font, args.dry_run)
    ok = write_vconsole(font, args.ru_keymap, args.dry_run) and ok
    if args.ru_keymap:
        ok = apply_keymap(args.dry_run) and ok

    if ok:
        print()
        print("=== Готово ===")
        print("Проверка прямо сейчас:  echo 'Привет, мир!'")
        print("После перезагрузки шрифт сохранится (vconsole.conf).")
        if args.ru_keymap:
            print("Русская раскладка: правый Alt. Вернуть латиницу: sudo loadkeys us")
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        prog="tty_ru_fix.py",
        description="Фикс кириллицы в TTY-консоли Arch Linux",
    )
    parser.add_argument("--dry-run", action="store_true",
                        help="показать план, ничего не менять")
    parser.add_argument("--check", action="store_true",
                        help="диагностика текущего состояния")
    parser.add_argument("--ru-keymap", action="store_true",
                        help="включить русскую раскладку (переключение — правый Alt)")
    parser.add_argument("--font", default="ter-122n",
                        help="шрифт консоли (по умолчанию ter-122n)")
    args = parser.parse_args()

    # Защита от запуска под root: бэкапы должны лежать в домашней папке юзера
    if is_root() and not args.check and not args.dry_run:
        print("[-] Не запускайте скрипт под root напрямую.")
        print("    Запустите под пользователем: python3 tty_ru_fix.py")
        print("    (sudo скрипт вызовет сам, где нужно)")
        return 1

    if args.check:
        return do_check()
    if args.dry_run:
        return do_dry_run(args)
    return do_apply(args)


if __name__ == "__main__":
    sys.exit(main())
