#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_st_mirror.py — установка st через зеркала (dl.suckless.org недоступен),
затем настройка i3, X-ресурсов и фона.

Запускать БЕЗ sudo: python3 fix_st_mirror.py
"""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

YELLOW = "\033[0;33m"
GREEN = "\033[0;32m"
RED = "\033[0;31m"
CYAN = "\033[0;36m"
NC = "\033[0m"

HOME = Path.home()
ST_SRC = HOME / "st-src"
I3_CONFIG = HOME / ".config" / "i3" / "config"
XRESOURCES = HOME / ".Xresources"

changed_files = []

# Зеркала st: первое — зеркало репозитория suckless на GitHub,
# второе — оригинал (на случай, если сеть восстановится).
ST_GIT_SOURCES = [
    "https://github.com/ton/st",
    "https://git.suckless.org/st",
]

ST_FONT_FLAG = 'st -f "monospace:pixelsize=15"'


def run(cmd, check=True, capture=False):
    """Запуск команды с DEVNULL-stdin: ничего не повиснет на вводе."""
    if isinstance(cmd, str):
        cmd = cmd.split()
    try:
        res = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            text=True,
        )
        if check and res.returncode != 0:
            return None
        return res
    except FileNotFoundError:
        return None


def out(msg):
    print(msg, flush=True)


def ok(msg):
    out(f"  [{GREEN}v{NC}] {msg}")


def warn(msg):
    out(f"  [{YELLOW}!{NC}] {msg}")


def fail(msg):
    out(f"  [{RED}X{NC}] {msg}")


def step(n, total, title):
    out(f"\n[{CYAN}{n}/{total}{NC}] {title}")


def ensure_not_root():
    if os.geteuid() == 0:
        fail("Запуск от root запрещён: конфиги получат неверные владельца.")
        out("     Перезапустите обычным пользователем: python3 fix_st_mirror.py")
        sys.exit(1)


def backup(path: Path):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = path.with_name(path.name + f".bak.{stamp}")
    if path.exists():
        shutil.copy2(path, bak)
        out(f"     резервная копия: {bak.name}")
    return bak


def have_deps():
    """Зависимости сборки: git, make, gcc, pkg-config."""
    need = ["git", "make", "gcc", "pkg-config"]
    missing = [n for n in need if shutil.which(n) is None]
    return (not missing), missing


def clone_st():
    """Пытаемся склонировать st по очереди из всех источников."""
    if ST_SRC.exists():
        ok(f"Папка {ST_SRC} уже есть, использую её")
        return True
    for src in ST_GIT_SOURCES:
        out(f"     пробую: {src}")
        if run(f"git clone --depth 1 {src} {ST_SRC}", check=False) is not None:
            ok(f"склонировано из {src}")
            return True
    return False


def build_st():
    """make clean install с sudo — пароль спросит sudo в терминале."""
    if not (ST_SRC / "Makefile").exists():
        return False
    out("     собираю: make clean install")
    res = run(["sudo", "make", "-C", str(ST_SRC), "clean", "install"], check=False)
    if res is None or res.returncode != 0:
        fail("make install не прошёл — смотрите вывод выше")
        return False
    return True


def st_installed():
    if shutil.which("st"):
        return shutil.which("st")
    for extra in ("/usr/local/bin/st", "/usr/bin/st"):
        if os.path.exists(extra):
            return extra
    return None


def install_terminfo():
    st_path = st_installed()
    if not st_path:
        return
    info = ST_SRC / "st.info"
    if info.exists():
        run(["tic", "-sx", str(info)], check=False)
        ok("terminfo st установлен (tic -sx st.info)")


def patch_i3_config(st_path):
    """Правим только строки терминала: exec st и bindsym $mod+Return."""
    if not I3_CONFIG.exists():
        warn("конфиг i3 не найден, настройку запуска пропускаю")
        return
    backup(I3_CONFIG)
    text = I3_CONFIG.read_text(encoding="utf-8", errors="replace")

    line_exec = f"exec --no-startup-id {ST_FONT_FLAG}"
    line_bind = f"bindsym $mod+Return exec --no-startup-id {ST_FONT_FLAG}"

    lines = text.splitlines()
    kept = []
    for ln in lines:
        low = ln.strip().lower()
        if low.startswith("exec") and re.search(r"\bst\b", ln) and "picom" not in ln:
            continue
        if "bindsym" in ln and "$mod+return" in low.replace(" ", "") and re.search(r"\bst\b", ln):
            continue
        kept.append(ln)

    new_text = "\n".join(kept).rstrip() + "\n"
    if line_exec not in new_text:
        new_text += f"{line_exec}\n"
    if line_bind not in new_text:
        new_text += f"{line_bind}\n"

    I3_CONFIG.write_text(new_text, encoding="utf-8")
    changed_files.append(str(I3_CONFIG))

    if run(["i3", "-C", "-c", str(I3_CONFIG)], check=False) is not None:
        ok("конфиг i3 проверен (i3 -C) и записан")
    else:
        warn("i3 -C не смог проверить конфиг — проверьте строки exec st вручную")


def apply_xresources():
    if not XRESOURCES.exists():
        warn(f"{XRESOURCES} не найден — цвета st пропущены")
        return
    if run(["xrdb", "-merge", str(XRESOURCES)], check=False) is None:
        warn("xrdb -merge не прошёл")
        return
    ok("ресурсы применены (xrdb -merge)")


def set_background():
    """Чёрный фон: xsetroot — надёжно, без зависимостей и без --bg-color."""
    if run(["xsetroot", "-solid", "#000000"], check=False) is not None:
        ok("фон установлен (xsetroot -solid #000000)")
    else:
        warn("xsetroot не сработал — фон пропущен")


def reload_i3():
    if run(["i3-msg", "reload"], check=False) is not None:
        ok("i3 перезагружен (i3-msg reload)")


def main():
    out("Electric Yellow: st через зеркала suckless\n")
    ensure_not_root()

    total = 5

    step(1, total, "Зависимости сборки")
    have, missing = have_deps()
    if not have:
        out(f"     не хватает: {', '.join(missing)}")
        out("     ставлю: sudo pacman -S --needed base-devel git")
        run(["sudo", "pacman", "-S", "--needed", "--noconfirm", "base-devel", "git"], check=False)
    else:
        ok("git, make, gcc, pkg-config на месте")

    step(2, total, "Клонирование st (зеркала)")
    if not clone_st():
        fail("Не удалось склонировать ни одно из зеркал:")
        for s in ST_GIT_SOURCES:
            out(f"     - {s}")
        out("     Проверьте сеть (ping github.com) — и пришлите вывод скрипта.")
        sys.exit(1)

    step(3, total, "Сборка st")
    if not build_st():
        fail("st собрать не удалось — конфиг i3 не трогаю")
        out("     Пришлите вывод make — скажу, какой пакет добавить.")
        sys.exit(1)
    st_path = st_installed()
    if st_path:
        ok(f"st установлен: {st_path}")
        res = run([st_path, "-v"], capture=True, check=False)
        if res and res.stdout:
            out(f"     версия: {res.stdout.strip()}")
        install_terminfo()
    else:
        fail("бинарник st не найден в PATH после установки")
        sys.exit(1)

    step(4, total, "Настройка i3 и ресурсов")
    patch_i3_config(st_path)
    apply_xresources()
    set_background()

    step(5, total, "Перезагрузка i3")
    reload_i3()

    out("\n[Итог]")
    if changed_files:
        out("  изменённые файлы:")
        for f in changed_files:
            out(f"   - {f}")
    else:
        out("  изменённые файлы: нет")
    out("  st установлен — закройте старые терминалы и откройте новый ($mod+Return).")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        out("\nПрервано пользователем.")
        sys.exit(130)
