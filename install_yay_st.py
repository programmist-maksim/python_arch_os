#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
install_yay_st.py — установка AUR-хелпера (yay/paru) и терминала st,
затем настройка запуска st в конфиге i3 (Electric Yellow).

Запускать БЕЗ sudo, от обычного пользователя:
    python3 install_yay_st.py

Скрипт:
  1) проверяет окружение (root, DISPLAY, base-devel, git);
  2) ставит yay (или берёт paru/yay, если уже есть);
  3) ставит st из AUR;
  4) при неудаче собирает st напрямую из исходников suckless;
  5) применяет ~/.Xresources, прописывает st в конфиг i3,
     ставит чёрный фон и перезагружает i3.
"""

import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
I3_CONFIG = HOME / ".config" / "i3" / "config"
XRESOURCES = HOME / ".Xresources"
ST_FONT = "monospace:pixelsize=15"
BG_COLOR = "#000000"


def run(cmd, **kwargs):
    """Запуск команды с защитой от зависания на stdin."""
    kwargs.setdefault("stdin", subprocess.DEVNULL)
    kwargs.setdefault("text", True)
    return subprocess.run(cmd, **kwargs)


def out(cmd):
    try:
        r = run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        return r.stdout.strip() if r.stdout else ""
    except Exception as e:
        return f"(ошибка: {e})"


def say(msg):
    print(msg, flush=True)


def step(n, total, title):
    print(flush=True)
    say(f"[{n}/{total}] {title}")


# ---------------------------------------------------------------- проверки

def check_root():
    if os.geteuid() == 0:
        say("[!] Скрипт нельзя запускать от root (sudo). Перезапустите обычным пользователем:")
        say("    python3 install_yay_st.py")
        sys.exit(1)


def check_display():
    if not os.environ.get("DISPLAY"):
        say("[!] Переменная DISPLAY не задана.")
        say("    Запустите скрипт из терминала внутри графической сессии i3.")
        sys.exit(1)


def have(executable):
    return shutil.which(executable) is not None


def ask_install_packages(pkgs):
    """Установка пакетов через pacman с запросом пароля в терминале."""
    if not pkgs:
        return True
    say(f"    Устанавливаю пакеты: {', '.join(pkgs)}")
    r = run(["sudo", "pacman", "-S", "--needed", "--noconfirm"] + pkgs)
    return r.returncode == 0


# ---------------------------------------------------------- шаг 1: окружение

def step1_environment(total):
    step(1, total, "Окружение")
    check_root()
    check_display()
    ok = True
    if not have("git"):
        say("  [!] git не найден — устанавливаю")
        if not ask_install_packages(["git"]):
            say("  [X] git не установился")
            ok = False
    else:
        say("  [v] git на месте")
    # base-devel: проверяем по ключевому инструменту make + pacman-группе
    if not have("make"):
        say("  [!] base-devel не найден — устанавливаю (группа пакетов)")
        if not ask_install_packages(["base-devel"]):
            say("  [X] base-devel не установился")
            ok = False
    else:
        say("  [v] base-devel на месте (make найден)")
    return ok


# ---------------------------------------------------------- шаг 2: хелпер AUR

def aur_helper():
    for name in ("yay", "paru"):
        path = shutil.which(name)
        if path:
            return name, path
    return None, None


def build_aur_helper(tmp_dir):
    """Сборка yay из AUR через makepkg -si."""
    say("  [~] yay и paru не найдены — собираю yay из AUR")
    if not have("git") or not have("make"):
        say("  [X] Нет git/make для сборки хелпера")
        return None
    r = run(["git", "clone", "--depth", "1",
             "https://aur.archlinux.org/yay.git", str(tmp_dir)])
    if r.returncode != 0:
        say("  [X] Не удалось клонировать репозиторий yay (проверьте сеть)")
        return None
    r = run(["makepkg", "-si", "--noconfirm"], cwd=str(tmp_dir))
    if r.returncode != 0:
        say("  [X] makepkg -si завершился с ошибкой")
        tail = out(["tail", "-n", "15", "/dev/null"])
        return None
    name, path = aur_helper()
    if name:
        say(f"  [v] {name} собран и установлен")
        return name
    say("  [X] После сборки хелпер не найден в PATH")
    return None


def step2_helper(total, tmp_dir):
    step(2, total, "AUR-хелпер (yay/paru)")
    name, path = aur_helper()
    if name:
        say(f"  [v] найден {name}: {path}")
        return name
    name = build_aur_helper(tmp_dir)
    if not name:
        say("  [!] Хелпер недоступен — продолжим сборкой st из исходников (шаг 3б)")
    return name


# ---------------------------------------------------------- шаг 3: установка st

def st_version():
    if not have("st"):
        return None
    v = out(["st", "-v"])
    return v or "(без вывода версии)"


def install_st_from_src(src_dir):
    """Запасной путь: сборка st из официальных исходников suckless."""
    say("  [~] Сборка st из исходников suckless")
    if not have("git"):
        say("  [X] git недоступен")
        return False
    deps = ["libx11", "libxft", "freetype2", "fontconfig", "xorgproto"]
    say(f"    Зависимости сборки: {', '.join(deps)}")
    if not ask_install_packages(deps):
        say("  [!] Часть зависимостей могла не установиться — пробуем дальше")
    if src_dir.exists():
        shutil.rmtree(src_dir, ignore_errors=True)
    r = run(["git", "clone", "--depth", "1",
             "https://git.suckless.org/st", str(src_dir)])
    if r.returncode != 0:
        say("  [X] Не удалось клонировать https://git.suckless.org/st (проверьте сеть)")
        return False
    r = run(["make"], cwd=str(src_dir))
    if r.returncode != 0:
        say("  [X] make завершился с ошибкой")
        return False
    r = run(["sudo", "make", "install", "clean"], cwd=str(src_dir))
    if r.returncode != 0:
        say("  [X] sudo make install завершился с ошибкой")
        return False
    return st_version() is not None


def step3_install_st(total, helper, tmp_dir, src_dir):
    step(3, total, "Установка st")
    v = st_version()
    if v:
        say(f"  [v] st уже установлен: {v}")
        return True
    if helper:
        say(f"    Ставлю st через {helper}: {helper} -S --needed st")
        r = run([helper, "-S", "--needed", "--noconfirm", "st"])
        v = st_version()
        if v:
            say(f"  [v] st установлен: {v}")
            return True
        say("  [!] Хелпер не смог поставить st — перехожу к сборке из исходников")
    if install_st_from_src(src_dir):
        say(f"  [v] st собран из исходников: {st_version()}")
        return True
    say("  [X] st установить не удалось — конфиг i3 не трогаю")
    return False


# ---------------------------------------------------------- шаг 4: настройка

def xrdb_apply():
    if not XRESOURCES.exists():
        say("  [!] ~/.Xresources не найден — пропускаю ресурсы")
        return
    r = run(["xrdb", "-merge", str(XRESOURCES)])
    if r.returncode == 0:
        say("  [v] ресурсы применены (xrdb -merge)")
    else:
        say("  [!] xrdb -merge вернул ошибку")


def patch_i3_config():
    """Прописать st с флагом шрифта в exec и bindsym $mod+Return."""
    if not I3_CONFIG.exists():
        say("  [!] Конфиг i3 не найден: ~/.config/i3/config")
        return False
    text = I3_CONFIG.read_text(encoding="utf-8", errors="replace")
    backup = I3_CONFIG.with_name(
        I3_CONFIG.name + ".bak." + datetime.now().strftime("%Y%m%d-%H%M%S"))
    backup.write_text(text, encoding="utf-8")
    say(f"  резервная копия: {backup.name}")

    lines = text.splitlines()
    # вычистить старые exec/строки запуска st
    cleaned = []
    for ln in lines:
        stripped = ln.strip()
        if re.search(r'\bst\b', stripped) and (
                stripped.startswith("exec") or "exec" in stripped) \
                and re.search(r'(^|\s)st(\s|$)', stripped) \
                and not re.search(r'picom|i3status|feh|xsetroot|dmenu', stripped):
            continue  # старую строку запуска st убираем
        if re.match(r'bindsym\s+\$?mod\+Return', stripped):
            continue  # старый bindsym заменим своим
        cleaned.append(ln)

    st_line = f'exec --no-startup-id st -f "{ST_FONT}"'
    bind_line = f'bindsym $mod+Return exec st -f "{ST_FONT}"'
    # вставить в конец, если нет
    if not any(ST_FONT in ln for ln in cleaned):
        cleaned.append("")
        cleaned.append("# Electric Yellow: терминал st с флагом шрифта")
        cleaned.append(st_line)
        cleaned.append(bind_line)

    I3_CONFIG.write_text("\n".join(cleaned) + "\n", encoding="utf-8")

    # валидация конфига
    check = run(["i3", "-C", "-c", str(I3_CONFIG)],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if check.returncode != 0 and check.stderr:
        say("  [!] i3 -C нашёл замечания в конфиге:")
        for ln in (check.stderr or "").splitlines()[:5]:
            print("      " + ln, flush=True)
    else:
        say("  [v] конфиг i3 валиден (i3 -C)")
    say(f"  [v] st прописан: {st_line}")
    say(f"  [v] привязка: {bind_line}")
    return True


def set_background():
    if have("feh"):
        r = run(["feh", "--bg-color", BG_COLOR])
        if r.returncode == 0:
            say(f"  [v] фон установлен (feh --bg-color {BG_COLOR})")
            return
    if have("xsetroot"):
        r = run(["xsetroot", "-solid", BG_COLOR])
        if r.returncode == 0:
            say(f"  [v] фон установлен (xsetroot -solid {BG_COLOR})")
            return
    say("  [!] фон установить не удалось (feh и xsetroot молчат)")


def reload_i3():
    r = run(["i3-msg", "reload"])
    if r.returncode == 0:
        say("  [v] i3 перезагружен (i3-msg reload)")
    else:
        say("  [!] i3-msg reload вернул ошибку")


def step4_setup(total, st_ok):
    step(4, total, "Настройка: ресурсы, i3, фон")
    if st_ok:
        xrdb_apply()
        patch_i3_config()
    set_background()
    reload_i3()


# ---------------------------------------------------------------- main

def main():
    total = 4
    print("Electric Yellow: установка yay и st + настройка терминала", flush=True)
    tmp_dir = HOME / "yay-src"
    src_dir = HOME / "st-src"

    ok1 = step1_environment(total)
    helper = step2_helper(total, tmp_dir) if ok1 else None
    st_ok = step3_install_st(total, helper, tmp_dir, src_dir) if ok1 else False
    step4_setup(total, st_ok)

    print(flush=True)
    say("[4/4 Итог]")
    if st_ok:
        say("  st установлен и прописан в конфиг i3.")
        say("  Перезапустите окна:")
        say("    * закройте старые терминалы ($mod+Shift+Q)")
        say("    * откройте новый: $mod+Return — это будет st -f \"" + ST_FONT + "\"")
        say("    * vim откройте заново — схема electric_yellow уже принята")
    else:
        say("  st НЕ установлен. Пришлите вывод выше — скажу, что добавить.")
    changed = [str(I3_CONFIG)] if st_ok else []
    say("изменённые файлы: " + (", ".join(changed) if changed else "нет"))


if __name__ == "__main__":
    main()
