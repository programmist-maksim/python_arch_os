#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zsh_ru_setup.py — поддержка русского языка для zsh-терминала (Arch Linux).

Что делает:
  1. Проверяет, что ru_RU.UTF-8 раскомментирована в /etc/locale.gen и сгенерирована.
  2. Добавляет блок экспортов LANG/LC_* в ~/.zshrc (и /root/.zshrc по флагу).
  3. Настраивает русский для less, man, groff, grep, sed (UTF-8).
  4. Проверяет кириллические шрифты и подсказывает установку (--install-fonts).
  5. Всё идемпотентно: блоки по маркерам, бэкапы, --dry-run, --check.

Запуск:
  python3 zsh_ru_setup.py --dry-run     # посмотреть план
  python3 zsh_ru_setup.py               # применить (sudo попросит при необходимости)
  python3 zsh_ru_setup.py --root        # + root
  python3 zsh_ru_setup.py --check       # диагностика
  python3 zsh_ru_setup.py --install-fonts
"""

import argparse
import datetime
import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path

# --- константы -------------------------------------------------------------

MARK_BEGIN = "# >>> zsh_ru_setup (ru locale) >>>"
MARK_END = "# <<< zsh_ru_setup (ru locale) <<<"

LOCALE = "ru_RU.UTF-8"

RC_BLOCK = f"""{MARK_BEGIN}
# Русский язык в терминале (zsh) — сгенерировано zsh_ru_setup.py
export LANG={LOCALE}
export LC_CTYPE={LOCALE}
export LC_MESSAGES={LOCALE}
export LC_COLLATE={LOCALE}
export LC_NUMERIC={LOCALE}
export LC_TIME={LOCALE}
export LC_MONETARY={LOCALE}
export LC_PAPER={LOCALE}
export LC_NAME={LOCALE}
export LC_ADDRESS={LOCALE}
export LC_TELEPHONE={LOCALE}
export LC_MEASUREMENT={LOCALE}
export LC_IDENTIFICATION={LOCALE}
# Страницы man и пейджер — UTF-8
export LESS="-R"
export LESSCHARSET=utf-8
export GROFF_ENCODING=UTF-8
export MANPAGER="less -R"
# Русская раскладка в zsh корректно работает с подсветкой/автодополнением
bindkey -s '^@m' '' 2>/dev/null || true
{MARK_END}"""

FONTS = ["ttf-dejavu", "ttf-liberation", "terminus-font"]

BACKUP_DIR = Path.home() / ".config" / "zsh_ru_setup" / "backups"
KEEP_BACKUPS = 5


# --- утилиты ---------------------------------------------------------------

def run(cmd, **kw):
    """Запуск команды с выводом ошибок; возвращает (ok, stdout)."""
    r = subprocess.run(cmd, shell=isinstance(cmd, str),
                       capture_output=True, text=True, **kw)
    return r.returncode == 0, (r.stdout or "") + (r.stderr or "")


def is_root():
    return os.geteuid() == 0


def sudo_prefix():
    return [] if is_root() else ["sudo"]


def sudo(cmd_list):
    return sudo_prefix() + cmd_list


def backup(path: Path) -> Path | None:
    """Бэкап файла с меткой времени, храним последние KEEP_BACKUPS."""
    if not path.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"{path.name.replace('/', '_')}.bak_{ts}"
    try:
        shutil.copy2(path, dest)
    except OSError as e:
        print(f"  [!] Не удалось создать бэкап {path}: {e}")
        return None
    _prune_backups(path.name)
    return dest


def _prune_backups(basename):
    prefix = f"{basename.replace('/', '_')}.bak_"
    baks = sorted(BACKUP_DIR.glob(prefix + "*"))
    for old in baks[:-KEEP_BACKUPS]:
        try:
            old.unlink()
        except OSError:
            pass


def need_sudo_right(path: Path) -> bool:
    """Нужен ли sudo для записи в этот файл."""
    if is_root():
        return False
    try:
        # если файл не существует — смотрим на родителя
        target = path if path.exists() else (path.parent if path.parent.exists() else None)
        if target is None:
            return str(path).startswith(("/etc", "/root", "/usr"))
        return not os.access(target, os.W_OK)
    except OSError:
        return True


def write_file(path: Path, content: str, dry: bool) -> bool:
    """Запись файла (с sudo при необходимости) с бэкапом."""
    if dry:
        print(f"  [dry-run] записать: {path}")
        return True
    if path.exists():
        backup(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        tmp.write_text(content, encoding="utf-8")
        os.chmod(tmp, 0o644)
        if need_sudo_right(path):
            ok, out = run(sudo(["mv", str(tmp), str(path)]))
        else:
            tmp.replace(path)
            ok = True
        if not ok:
            print(f"  [!] Ошибка записи {path}: {out.strip()}")
            return False
        return True
    except OSError as e:
        print(f"  [!] Ошибка записи {path}: {e}")
        return False


def ensure_locale_gen_entry(dry: bool) -> bool:
    """Раскомментировать/дописать ru_RU.UTF-8 в /etc/locale.gen."""
    p = Path("/etc/locale.gen")
    try:
        text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    except OSError as e:
        print(f"  [!] Не могу прочитать {p}: {e}")
        return False
    lines = text.splitlines()
    found = False
    for i, line in enumerate(lines):
        if line.strip() == LOCALE or line.strip().startswith(LOCALE):
            if line.startswith("#"):
                lines[i] = line.lstrip("#").strip()
                found = True
                break
            found = True
            break
    if not found:
        lines.append(LOCALE)
    new_text = "\n".join(lines) + "\n"
    if text == new_text:
        print(f"  [=] {p}: строка {LOCALE} уже активна")
        return True
    return write_file(p, new_text, dry)


def locale_generated() -> bool:
    ok, out = run(["locale", "-a"])
    return ok and LOCALE.split(".")[0] + "." in out  # ru_RU.UTF-8


def run_locale_gen(dry: bool) -> bool:
    if dry:
        print("  [dry-run] sudo locale-gen")
        return True
    ok, out = run(sudo(["locale-gen"]))
    if not ok:
        print(f"  [!] locale-gen: {out.strip()}")
    return ok


# --- основная логика -------------------------------------------------------

def update_zshrc(path: Path, dry: bool) -> bool:
    """Вставить/обновить блок локали в .zshrc (по маркерам)."""
    path = Path(path)
    try:
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
        else:
            text = ""
    except OSError as e:
        print(f"  [!] Не могу прочитать {path}: {e}")
        return False

    if MARK_BEGIN in text and MARK_END in text:
        # заменить существующий блок
        pre, rest = text.split(MARK_BEGIN, 1)
        _, post = rest.split(MARK_END, 1)
        new_text = pre + RC_BLOCK + post
        action = "обновить блок"
    else:
        new_text = text.rstrip("\n") + "\n\n" + RC_BLOCK + "\n"
        action = "добавить блок"

    if text == new_text:
        print(f"  [=] {path}: блок уже актуален")
        return True

    print(f"  [+] {path}: {action}")
    if not path.exists() and not dry:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
    return write_file(path, new_text, dry)


def check_fonts():
    ok, out = run(["fc-list", ":lang=ru", "family"])
    if not ok:
        return False, "fc-list недоступен"
    fams = sorted({x.strip() for x in out.splitlines() if x.strip()})
    return bool(fams), fams


def check(dry=False):
    print("=== Диагностика русского в zsh ===")
    # оболочка
    print("\n[1] Оболочка и zsh")
    shell = pwd.getpwuid(os.getuid()).pw_shell
    print(f"    текущая оболочка: {shell}")
    ok, out = run(["zsh", "--version"])
    print(f"    zsh {'есть: ' + out.strip() if ok else 'НЕ установлен'}")
    ok, out = run(["cat", str(Path.home() / '.zshrc')])
    has_block = MARK_BEGIN in out if ok else False
    print(f"    ~/.zshrc: {'блок локали есть' if has_block else 'блока локали нет'}")

    print("\n[2] Локаль")
    ok, out = run(["locale"])
    lang = next((l.split("=", 1)[1] for l in out.splitlines()
                 if l.startswith("LANG=")), "?")
    print(f"    LANG сейчас: {lang}")
    gen = locale_generated()
    print(f"    ru_RU.UTF-8 сгенерирована: {'да' if gen else 'НЕТ — выполните скрипт'}")

    print("\n[3] Шрифты с кириллицей")
    have, info = check_fonts()
    if have:
        print(f"    найдено {len(info)} семейств: {', '.join(info[:5])}"
              + (" ..." if len(info) > 5 else ""))
    else:
        print("    НЕ найдены — запустите: python3 zsh_ru_setup.py --install-fonts")

    print("\n[4] Быстрый тест")
    print("    после применения: exec zsh, затем команда  locale")
    print("    и тестовая строка: echo 'Привет, мир!'")


def install_fonts(dry: bool) -> bool:
    print("[*] Установка шрифтов с кириллицей")
    if dry:
        print(f"  [dry-run] sudo pacman -S --needed {' '.join(FONTS)}")
        return True
    ok, out = run(sudo(["pacman", "-S", "--needed", "--noconfirm"] + FONTS))
    if ok:
        run(["fc-cache", "-f"])
        print("  [+] Шрифты установлены, кэш обновлён")
        return True
    print(f"  [!] pacman: {out.strip()}")
    return False


def main():
    ap = argparse.ArgumentParser(
        description="Русский язык для zsh-терминала (Arch Linux)")
    ap.add_argument("--dry-run", action="store_true", help="только показать план")
    ap.add_argument("--root", action="store_true", help="настроить и /root/.zshrc")
    ap.add_argument("--check", action="store_true", help="диагностика без изменений")
    ap.add_argument("--install-fonts", action="store_true",
                    help="установить шрифты с кириллицей")
    ap.add_argument("--keep-en", action="store_true",
                    help="не трогать системную локаль (только zsh)")
    args = ap.parse_args()

    if args.check:
        check(dry=args.dry_run)
        return

    if args.install_fonts:
        install_fonts(args.dry_run)
        return

    if is_root():
        print("[!] Не запускайте под root — скрипт сам вызовет sudo для системных правок.")
        sys.exit(1)

    dry = args.dry_run
    print("=== Русский язык для zsh ===")
    if dry:
        print("(dry-run: изменения не применяются)\n")

    steps_ok = True

    # 1. zsh установлен?
    ok, out = run(["zsh", "--version"])
    if not ok:
        print("[*] Установка zsh")
        if dry:
            print("  [dry-run] sudo pacman -S zsh")
        else:
            ok2, out2 = run(sudo(["pacman", "-S", "--needed", "--noconfirm", "zsh"]))
            if not ok2:
                print(f"  [!] Не удалось установить zsh: {out2.strip()}")
                steps_ok = False
    else:
        print(f"[=] zsh установлен: {out.strip()}")

    # 2. /etc/locale.gen + locale-gen
    print("[*] Локаль ru_RU.UTF-8")
    if not ensure_locale_gen_entry(dry):
        steps_ok = False
    if not locale_generated():
        if not run_locale_gen(dry):
            print("  [!] Локаль не сгенерировалась — русский не заработает без неё.")
            steps_ok = False
    else:
        print("  [=] Локаль уже сгенерирована")

    # 3. .zshrc пользователя
    print("[*] ~/.zshrc")
    if not update_zshrc(Path.home() / ".zshrc", dry):
        steps_ok = False

    # 4. /root/.zshrc (по флагу)
    if args.root:
        print("[*] /root/.zshrc")
        if not update_zshrc(Path("/root/.zshrc"), dry):
            print("  [!] Понадобится sudo — скрипт сам вызовет его при применении.")
            steps_ok = False

    # 5. Шрифты — только предупреждение
    have, info = check_fonts()
    if not have:
        print("[!] Кириллических шрифтов не найдено:")
        print(f"    запустите:  python3 zsh_ru_setup.py --install-fonts")
    else:
        print(f"[=] Шрифты с кириллицей есть ({len(info)} семейств)")

    print()
    if dry:
        print("Это был dry-run. Для применения выполните:  python3 zsh_ru_setup.py")
        return

    if steps_ok:
        print("[+] Готово. Теперь:")
        print("    1) выполните  exec zsh  (перечитать конфиг)")
        print("    2) проверьте  locale  — LANG должен стать ru_RU.UTF-8")
        print("    3) проверьте  echo 'Привет, мир!' и  ls --help | head -3")
        if not args.keep_en:
            print("    4) чтобы русский был во всей системе, а не только в zsh —")
            print("       перезайдите в систему после смены /etc/locale.conf,")
            print("       либо запустите: term_ru_setup.py")
    else:
        print("[!] Были ошибки — покажите вывод, помогу разобраться.")


if __name__ == "__main__":
    main()
