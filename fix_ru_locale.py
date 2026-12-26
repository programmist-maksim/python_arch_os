#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_ru_locale.py — русификация терминала на Arch Linux одним запуском.

Что делает:
  * проверяет и при необходимости устанавливает русскую локаль ru_RU.UTF-8
    (раскомментирует строку в /etc/locale.gen и запускает locale-gen);
  * прописывает LANG=ru_RU.UTF-8 в /etc/locale.conf (с бэкапом);
  * добавляет экспорт локали и UTF-8 в ~/.zshrc текущего пользователя и /root/.zshrc
    (блок между маркерами FIX_RU_LOCALE, повторный запуск ничего не дублирует);
  * проверяет кодировку окружения (locale, locale charmap) и следит,
    чтобы терминал работал в UTF-8;
  * опционально ставит шрифты с кириллицей (--install-fonts) и русские man-страницы
    (--man-ru);
  * бэкапит все правленые файлы с меткой времени (хранятся последние 5);
  * умеет --dry-run (только показать план) и --check (показать текущее состояние).

Запускать под обычным пользователем; sudo скрипт вызовет сам там, где нужно.
Под root запускать не надо — скрипт сам пройдётся и по root-части.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# ----------------------------------------------------------------------------
# Константы
# ----------------------------------------------------------------------------

MARK_BEGIN = "# >>> fix_ru_locale >>>"
MARK_END = "# <<< fix_ru_locale <<<"

BACKUP_DIR = Path.home() / ".config" / "fix_ru_locale" / "backups"
KEEP_BACKUPS = 5

LOCALE = "ru_RU.UTF-8"
LOCALE_LANG = "ru_RU.UTF-8"
FALLBACK_LANG = "en_US.UTF-8"

# Шрифты с кириллицей, которые ставим по --install-fonts
FONT_PACKAGES = ["ttf-dejavu", "ttf-liberation", "terminus-font"]

# Русские man-страницы
MAN_PACKAGE = "man-pages-ru"

LOCALE_BLOCK = f"""
{MARK_BEGIN}
# Русификация терминала (добавлено fix_ru_locale.py)
export LANG={LOCALE_LANG}
export LC_CTYPE={LOCALE_LANG}
export LC_MESSAGES={LOCALE_LANG}
export LESSCHARSET=utf-8
# Гарантируем UTF-8 даже при смене оболочки/ssh
if command -v locale >/dev/null 2>&1; then
    if [[ $(locale charmap 2>/dev/null) != "UTF-8" ]]; then
        export LC_ALL={LOCALE_LANG}
    fi
fi
{MARK_END}
"""

# ----------------------------------------------------------------------------
# Утилиты
# ----------------------------------------------------------------------------


def log(msg: str, level: str = "info") -> None:
    prefix = {"info": "[*]", "ok": "[+]", "warn": "[!]", "err": "[x]"}
    print(f"{prefix.get(level, '[*]')} {msg}", flush=True)


def run(cmd, *, as_root: bool = False, check: bool = True, capture: bool = True):
    """Запуск команды; при as_root автоматически добавляется sudo."""
    if as_root and os.geteuid() != 0:
        cmd = ["sudo", *cmd]
    if capture:
        return subprocess.run(
            cmd, check=check, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    return subprocess.run(cmd, check=check)


def cmd_exists(name: str) -> bool:
    return shutil.which(name) is not None


def backup_file(path: Path) -> Path | None:
    """Бэкап с меткой времени; хранит последние KEEP_BACKUPS копий."""
    if not path.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"{path.name.replace('/', '_')}.bak_{stamp}"
    shutil.copy2(path, dest)
    # подчистить старые бэкапы этого же файла
    siblings = sorted(
        BACKUP_DIR.glob(f"{path.name.replace('/', '_')}.bak_*")
    )
    for old in siblings[:-KEEP_BACKUPS]:
        old.unlink(missing_ok=True)
    return dest


def is_root() -> bool:
    return os.geteuid() == 0


def parse_args():
    p = argparse.ArgumentParser(
        description="Русификация терминала на Arch Linux (локаль, кодировка, шрифты)."
    )
    p.add_argument("--dry-run", action="store_true",
                   help="показать план действий, ничего не менять")
    p.add_argument("--check", action="store_true",
                   help="показать текущее состояние и выйти")
    p.add_argument("--no-root", action="store_true",
                   help="не трогать конфигурацию root")
    p.add_argument("--install-fonts", action="store_true",
                   help="установить шрифты с кириллицей (ttf-dejavu и др.)")
    p.add_argument("--man-ru", action="store_true",
                   help="установить русские man-страницы (man-pages-ru)")
    p.add_argument("--keep-en", action="store_true",
                   help="не менять /etc/locale.conf (оставить en_US.UTF-8), "
                        "русская локаль будет задана только в ~/.zshrc")
    return p.parse_args()


# ----------------------------------------------------------------------------
# Диагностика
# ----------------------------------------------------------------------------


def check_state() -> dict:
    state = {}

    # Системная локаль
    r = run(["locale", "-a"], check=False)
    state["ru_generated"] = bool(
        r.returncode == 0 and re.search(r"ru_RU\.utf8|ru_RU\.UTF-8", r.stdout)
    )

    # Текущее окружение
    r = run(["locale"], check=False)
    state["env"] = r.stdout if r.returncode == 0 else ""

    # Кодировка
    r = run(["locale", "charmap"], check=False)
    state["charmap"] = r.stdout.strip() if r.returncode == 0 else "?"

    # locale.conf
    conf = Path("/etc/locale.conf")
    state["locale_conf"] = conf.read_text().strip() if conf.exists() else "(нет файла)"

    # locale.gen: раскомментирована ли ru_RU
    gen = Path("/etc/locale.gen")
    if gen.exists():
        state["locale_gen_has_ru"] = bool(
            re.search(r"^\s*ru_RU\.UTF-8\s+UTF-8\s*$", gen.read_text(), re.M)
        )
    else:
        state["locale_gen_has_ru"] = False

    # Шрифты с кириллицей
    state["fonts"] = []
    if cmd_exists("fc-list"):
        r = run(["fc-list", ":lang=ru", "family"], check=False)
        if r.returncode == 0:
            state["fonts"] = sorted(set(r.stdout.strip().splitlines()))[:8]

    # zshrc: есть ли уже наш блок
    for who, path in (("user", Path.home() / ".zshrc"),
                      ("root", Path("/root/.zshrc"))):
        try:
            state[f"{who}_zshrc_block"] = MARK_BEGIN in path.read_text()
        except (PermissionError, FileNotFoundError):
            state[f"{who}_zshrc_block"] = None  # нет доступа или нет файла

    state["is_root"] = is_root()
    return state


def print_state(s: dict) -> None:
    log("Текущее состояние:", "info")
    print(f"  Локаль ru_RU.UTF-8 сгенерирована : {'да' if s['ru_generated'] else 'НЕТ'}")
    print(f"  Текущая кодировка (charmap)      : {s['charmap']}")
    print(f"  LANG в окружении                 : "
          f"{[l for l in s['env'].splitlines() if l.startswith('LANG=')] or 'не задан'}")
    print(f"  /etc/locale.conf                 : {s['locale_conf']}")
    print(f"  ru_RU.UTF-8 в /etc/locale.gen    : {'да' if s['locale_gen_has_ru'] else 'НЕТ'}")
    if s["fonts"]:
        print(f"  Шрифты с кириллицей              : {', '.join(s['fonts'])}")
    else:
        print("  Шрифты с кириллицей              : не найдены (fc-list пуст)")
    for who in ("user", "root"):
        v = s.get(f"{who}_zshrc_block")
        label = "да" if v else ("НЕТ" if v is False else "нет доступа")
        print(f"  Блок локали в {who:<4} ~/.zshrc       : {label}")


# ----------------------------------------------------------------------------
# Действия
# ----------------------------------------------------------------------------


def ensure_locale_gen_entry(dry: bool) -> bool:
    """Раскомментировать ru_RU.UTF-8 UTF-8 в /etc/locale.gen. True — если меняли."""
    path = Path("/etc/locale.gen")
    if not path.exists():
        log("/etc/locale.gen не найден — glibc установлен?", "err")
        return False
    text = path.read_text()
    if re.search(r"^\s*ru_RU\.UTF-8\s+UTF-8\s*$", text, re.M):
        log(f"{LOCALE} уже раскомментирован в /etc/locale.gen")
        return False
    if dry:
        log(f"dry-run: раскомментировал бы {LOCALE} UTF-8 в /etc/locale.gen")
        return True
    backup_file(path)
    new_text, n = re.subn(
        r"^#\s*ru_RU\.UTF-8\s+UTF-8\s*$",
        f"{LOCALE} UTF-8",
        text,
        flags=re.M,
    )
    if n == 0:
        # строки не было — дописываем в конец
        if not new_text.endswith("\n"):
            new_text += "\n"
        new_text += f"{LOCALE} UTF-8\n"
    # пишем через sudo tee, чтобы не зависеть от прав
    p = subprocess.run(
        ["sudo", "tee", str(path)],
        input=new_text, text=True, stdout=subprocess.DEVNULL, check=True,
    )
    log(f"В /etc/locale.gen включён {LOCALE} UTF-8", "ok")
    return True


def run_locale_gen(dry: bool) -> None:
    r = run(["locale", "-a"], check=False)
    if r.returncode == 0 and re.search(r"ru_RU\.utf8|ru_RU\.UTF-8", r.stdout):
        log("Локаль ru_RU.UTF-8 уже сгенерирована")
        return
    if dry:
        log("dry-run: выполнил бы 'sudo locale-gen'")
        return
    log("Генерирую локали (locale-gen)…")
    run(["locale-gen"], as_root=True, check=True)
    log("Локали сгенерированы", "ok")


def write_locale_conf(keep_en: bool, dry: bool) -> None:
    if keep_en:
        log("--keep-en: /etc/locale.conf не трогаю")
        return
    path = Path("/etc/locale.conf")
    wanted = f"LANG={LOCALE_LANG}\n"
    current = path.read_text() if path.exists() else ""
    if f"LANG={LOCALE_LANG}" in current:
        log("/etc/locale.conf уже указывает на ru_RU.UTF-8")
        return
    if dry:
        log(f"dry-run: записал бы LANG={LOCALE_LANG} в /etc/locale.conf")
        return
    backup_file(path) if path.exists() else None
    subprocess.run(["sudo", "tee", str(path)], input=wanted,
                   text=True, stdout=subprocess.DEVNULL, check=True)
    log(f"/etc/locale.conf: LANG={LOCALE_LANG}", "ok")


def patch_zshrc(path: Path, label: str, dry: bool, as_root: bool = False) -> None:
    """Добавить/обновить блок локали в zshrc."""
    try:
        text = path.read_text()
        exists = True
    except (PermissionError, FileNotFoundError):
        exists = False
        text = ""
        if label == "root":
            # у root конфига может не быть — создадим минимальный
            if dry:
                log(f"dry-run: создал бы {path} с блоком локали")
                return
            text = "# .zshrc для root\n"

    if MARK_BEGIN in text:
        # блок уже есть — обновляем содержимое между маркерами на актуальное
        block_body = LOCALE_BLOCK.strip()
        pattern = re.compile(
            re.escape(MARK_BEGIN) + r".*?" + re.escape(MARK_END), re.S
        )
        new_text = pattern.sub(block_body, text)
        if new_text == text:
            log(f"{label}: блок локали уже актуален")
            return
        if dry:
            log(f"dry-run: обновил бы блок локали в {path}")
            return
        backup_file(path)
        if as_root:
            subprocess.run(["sudo", "tee", str(path)], input=new_text,
                           text=True, stdout=subprocess.DEVNULL, check=True)
        else:
            path.write_text(new_text)
        log(f"{label}: блок локали обновлён", "ok")
        return

    if dry:
        log(f"dry-run: добавил бы блок локали в {path}")
        return
    if exists:
        backup_file(path)
    new_text = text.rstrip("\n") + "\n\n" + LOCALE_BLOCK.strip() + "\n"
    if as_root:
        subprocess.run(["sudo", "tee", str(path)], input=new_text,
                       text=True, stdout=subprocess.DEVNULL, check=True)
    else:
        path.write_text(new_text)
    log(f"{label}: блок локали добавлен в {path}", "ok")


def install_packages(pkgs: list[str], purpose: str, dry: bool) -> None:
    missing = []
    for pkg in pkgs:
        r = run(["pacman", "-Qi", pkg], check=False)
        if r.returncode != 0:
            missing.append(pkg)
    if not missing:
        log(f"{purpose}: всё уже установлено")
        return
    if dry:
        log(f"dry-run: установил бы {', '.join(missing)} ({purpose})")
        return
    log(f"Устанавливаю {', '.join(missing)} ({purpose})…")
    run(["pacman", "-S", "--needed", "--noconfirm", *missing],
        as_root=True, check=False, capture=False)
    log(f"{purpose}: готово", "ok")


def verify() -> None:
    log("Проверка результата:", "info")
    r = run(["locale", "charmap"], check=False)
    charmap = r.stdout.strip() if r.returncode == 0 else "?"
    ok_charmap = charmap == "UTF-8"
    print(f"  locale charmap → {charmap} "
          + ("(UTF-8, ок)" if ok_charmap else "(не UTF-8 — перезапустите оболочку: exec zsh)"))
    r = run(["locale", "-a"], check=False)
    ru = bool(r.returncode == 0 and re.search(r"ru_RU", r.stdout))
    print(f"  ru_RU.UTF-8 в списке локалей → {'да' if ru else 'НЕТ'}")
    print(f"  Тест кириллицы: Привет, мир! — если читается, всё в порядке.")
    if not ok_charmap:
        log("Кодировка всё ещё не UTF-8: выполните 'exec zsh' или перезапустите терминал",
            "warn")


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------


def main() -> int:
    args = parse_args()

    if is_root():
        log("Запуск от root не нужен: sudo скрипт вызовет сам там, где требуется.", "err")
        return 1
    if not cmd_exists("sudo"):
        log("sudo не найден — установите его или запускайте действия вручную.", "err")
        return 1

    state = check_state()
    print_state(state)

    if args.check:
        return 0

    print()
    if args.dry_run:
        log("Режим dry-run: ниже — план действий, изменения не вносятся.", "info")

    changed = False

    # 1. locale.gen
    if ensure_locale_gen_entry(args.dry_run):
        changed = True
    # 2. locale-gen
    run_locale_gen(args.dry_run)
    # 3. locale.conf
    write_locale_conf(args.keep_en, args.dry_run)
    # 4. zshrc пользователя
    patch_zshrc(Path.home() / ".zshrc", "user", args.dry_run)
    # 5. zshrc root
    if not args.no_root:
        patch_zshrc(Path("/root/.zshrc"), "root", args.dry_run, as_root=True)
    # 6. шрифты
    if args.install_fonts:
        install_packages(FONT_PACKAGES, "шрифты с кириллицей", args.dry_run)
    else:
        if not state["fonts"]:
            log("Шрифтов с кириллицей не найдено — при кракозябрах запустите "
                "с --install-fonts (или pacman -S ttf-dejavu terminus-font)", "warn")
    # 7. man-страницы по-русски
    if args.man_ru:
        install_packages([MAN_PACKAGE], "русские man-страницы", args.dry_run)

    if not changed and not args.dry_run:
        log("Существенных изменений не потребовалось — уже настроено.", "ok")

    print()
    verify()
    print()
    log("Если часть настроек не применилась сразу — выполните 'exec zsh' "
        "или перезапустите терминал (настройки окружения читаются при старте оболочки).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
