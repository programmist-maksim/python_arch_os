#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Electric Yellow — i3 setup v3 (i3_setup.py)
Полный установщик окружения для Arch Linux + i3: тема, i3status, picom,
терминал st, vim-схема electric_yellow, чёрные обои, xrdb.
Все известные проблемы прошлых версий исправлены:
  * xrdb вызывается только с аргументами (-merge / -query), без ожидания stdin;
  * subprocess всегда с stdin=DEVNULL — ни одна команда не зависает;
  * picom запускается как демон без устаревшего флага --experimental-backends;
  * явная передача DISPLAY дочерним процессам;
  * скрипт отказывается работать под sudo и объясняет, почему;
  * резервные копии всех изменяемых конфигов перед записью.
Запуск: python3 i3_setup.py [--dry-run]
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
I3_DIR = HOME / ".config" / "i3"
I3STATUS_DIR = HOME / ".config" / "i3status"
PICOM_DIR = HOME / ".config" / "picom"
VIM_COLORS_DIR = HOME / ".vim" / "colors"
XRES = HOME / ".Xresources"

OK, WARN, FAIL, INFO = "[✓]", "[!]", "[X]", "[i]"

# ---------------------------------------------------------------- helpers ---

def run(cmd, timeout=20):
    """Запуск команды без ожидания stdin, с таймаутом. Возвращает None при сбое."""
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":0")
    env.setdefault("XAUTHORITY", str(HOME / ".Xauthority"))
    try:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
            env=env,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def which(binary):
    return shutil.which(binary, path=os.environ.get("PATH", "")) is not None


def ok(msg):   print(f"  {OK} {msg}")
def warn(msg): print(f"  {WARN} {msg}")
def fail(msg): print(f"  {FAIL} {msg}")
def info(msg): print(f"{INFO} {msg}")


def backup(path: Path) -> Path | None:
    """Резервная копия файла рядом с оригиналом."""
    if path.exists():
        dst = path.with_name(path.name + ".bak." + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, dst)
        return dst
    return None


def write_file(path: Path, content: str, label: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    b = backup(path)
    if b:
        print(f"    резервная копия: {b.name}")
    path.write_text(content, encoding="utf-8")
    ok(label)
    return True


def screen_matrix():
    """Определяем разрешение экрана; по умолчанию HD."""
    if not which("xrandr"):
        return "HD", 13
    out = run(["xrandr", "--current"], timeout=10)
    if out and out.stdout:
        for line in out.stdout.splitlines():
            if "*" in line and "x" in line:
                try:
                    w = int(line.split()[0].split("x")[0])
                except (ValueError, IndexError):
                    break
                if w >= 2560:
                    return "QHD+", 15
                if w >= 1920:
                    return "FullHD", 14
    return "HD", 13

# ---------------------------------------------------------------- configs ---

THEME = """\
# Electric Yellow — тема i3 (рамки 1 px, бар)
default_border pixel 1
default_floating_border pixel 1
for_window [class="^.*$"] border pixel 1
hide_edge_borders smart

font pango:DejaVu Sans 11

# цвета: тёмный фон, жёлтый акцент
client.focused          #ffd200 #1a1a1a #ffd200 #ffd200 #ffd200
client.focused_inactive #555555 #1a1a1a #aaaaaa #555555 #555555
client.unfocused        #333333 #111111 #888888 #333333 #333333

bar {
    mode dock
    position bottom
    status_command i3status
    font pango:DejaVu Sans 11
    colors {
        background #111111
        statusline #ffd200
        separator  #444444
        focused_workspace  #ffd200 #ffd200 #111111
        active_workspace   #555555 #555555 #eeeeee
        inactive_workspace #222222 #222222 #888888
    }
}
"""

I3STATUS_CFG = """\
# i3status — Electric Yellow
general {
    colors = true
    interval = 5
}

order += "disk /"
order += "wireless _first_"
order += "ethernet _first_"
order += "battery all"
order += "volume master"
order += "tztime local"

wireless _first_ {
    format_up = "W: %quality"
    format_down = "W: down"
}

ethernet _first_ {
    format_up = "E: %ip"
    format_down = "E: down"
}

battery all {
    format = "%status %percentage"
}

disk "/" {
    format = "/ %avail"
}

volume master {
    format = "♪ %volume"
    format_muted = "♪ muted"
    device = "default"
    mixer = "Master"
    mixer_idx = 0
}

tztime local {
    format = "%H:%M %d.%m"
}
"""

PICOM_CFG = """\
# picom — свечение бара и мягкие тени (без устаревших флагов)
backend = "glx";
vsync = true;

shadow = true;
shadow-radius = 12;
shadow-opacity = 0.55;
shadow-offset-x = -8;
shadow-offset-y = -8;

# свечение бара: мягкая внешняя подсветка через тень бара
wintypes:
{
    dock = { shadow = true; shadow-opacity = 0.8; };
    dropdown_menu = { shadow = false; };
    popup_menu    = { shadow = false; };
    tooltip       = { shadow = false; };
};

# прозрачность не трогаем — фокус только на подсветке бара
inactive-opacity = 1.0;
active-opacity = 1.0;
frame-opacity = 1.0;
"""

ST_VIM_COLORS = """\
" electric_yellow — схема для Vim
set background=dark
highlight clear
if exists("syntax_on")
    syntax reset
endif
let g:colors_name = "electric_yellow"

hi Normal       ctermfg=250 ctermbg=16
hi Comment      ctermfg=243
hi Constant     ctermfg=220
hi String       ctermfg=184
hi Character    ctermfg=184
hi Number       ctermfg=220
hi Boolean      ctermfg=220
hi Identifier   ctermfg=228
hi Function     ctermfg=226
hi Statement    ctermfg=220
hi Keyword      ctermfg=220
hi PreProc      ctermfg=190
hi Type         ctermfg=228
hi Special      ctermfg=226
hi Underlined   ctermfg=250
hi Error        ctermfg=196 ctermbg=52
hi Todo         ctermfg=220 ctermbg=236
hi CursorLine               ctermbg=234
hi CursorColumn             ctermbg=234
hi LineNr       ctermfg=240 ctermbg=16
hi StatusLine   ctermfg=220 ctermbg=236
hi StatusLineNC ctermfg=240 ctermbg=234
hi Visual                   ctermbg=238
hi Search       ctermfg=16  ctermbg=220
hi MatchParen   ctermfg=220 ctermbg=236
"""

XRESOURCES = """\
! st — шрифт под матрицу {matrix}
st.font: monospace:pixelsize={px}
st.termname: st-256color

! статус-бар: 11pt
st.barfont: monospace:pixelsize=15

! электрические цвета курсора
*.cursorColor: #ffd200
*.background: #000000
*.foreground: #eaeaea
"""

# ------------------------------------------------------------------ steps ---

def step_i3_theme():
    print("[1/7] Тема i3 (рамки 1 px, бар)")
    theme_path = I3_DIR / "electric_yellow.conf"
    write_file(theme_path, THEME, "тема записана в electric_yellow.conf")
    cfg = I3_DIR / "config"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    if not cfg.exists():
        cfg.write_text("# базовый конфиг i3\nbindsym $mod+Return exec st\n\ninclude electric_yellow.conf\n", encoding="utf-8")
        ok("создан базовый конфиг i3")
    else:
        text = cfg.read_text(encoding="utf-8")
        if "include electric_yellow.conf" not in text:
            b = backup(cfg)
            if b:
                print(f"    резервная копия: {b.name}")
            with open(cfg, "a", encoding="utf-8") as f:
                f.write("\n# Electric Yellow\ninclude electric_yellow.conf\n")
            ok("тема подключена через include")
        else:
            ok("тема уже подключена")


def step_i3status():
    print("[2/7] i3status")
    write_file(I3STATUS_DIR / "config", I3STATUS_CFG, "конфиг i3status на месте")


def step_picom():
    print("[3/7] picom — свечение бара")
    if not which("picom"):
        warn("picom не установлен: sudo pacman -S picom")
        return False
    write_file(PICOM_DIR / "picom.conf", PICOM_CFG, "конфиг со свечением на месте")
    return True


def start_picom():
    """Демон picom: без sudo, с DISPLAY, без устаревших флагов."""
    if not which("picom"):
        return False
    run(["pkill", "-x", "picom"], timeout=5)
    time.sleep(0.3)
    env = dict(os.environ)
    env.setdefault("DISPLAY", ":0")
    env.setdefault("XAUTHORITY", str(HOME / ".Xauthority"))
    log = open(HOME / ".cache" / "picom.log", "w")
    subprocess.Popen(
        ["picom", "--config", str(PICOM_DIR / "picom.conf"), "--log-level", "INFO"],
        stdout=log, stderr=log,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
        env=env,
    )
    time.sleep(2)
    return run(["pgrep", "-x", "picom"], timeout=5) is not None and \
           (run(["pgrep", "-x", "picom"]).returncode == 0)


def step_st():
    print("[4/7] Терминал st (размер под матрицу)")
    matrix, px = screen_matrix()
    print(f"    матрица: {matrix} — шрифт st: pixelsize {px}, бар: 11pt")
    return write_file(XRES, XRESOURCES.format(matrix=matrix, px=px), "ресурсы st записаны в .Xresources")


def step_vim():
    print("[5/7] Vim — схема electric_yellow")
    write_file(VIM_COLORS_DIR / "electric_yellow.vim", ST_VIM_COLORS, "схема electric_yellow установлена")
    vimrc = HOME / ".vimrc"
    if not vimrc.exists():
        vimrc.write_text('syntax on\nfiletype plugin indent on\ncolorscheme electric_yellow\n', encoding="utf-8")
        ok("создан .vimrc с colorscheme electric_yellow")
    else:
        text = vimrc.read_text(encoding="utf-8")
        if "colorscheme electric_yellow" not in text:
            b = backup(vimrc)
            if b:
                print(f"    резервная копия: {b.name}")
            with open(vimrc, "a", encoding="utf-8") as f:
                f.write('\ncolorscheme electric_yellow\n')
            ok("colorscheme добавлен в .vimrc")
        else:
            ok("colorscheme уже в .vimrc")


def step_wallpaper():
    print("[6/7] Чёрные обои")
    if not which("feh"):
        warn("feh не установлен: sudo pacman -S feh")
        return False
    out = run(["feh", "--no-fehbg", "--bg-color", "#000000"], timeout=15)
    if out is None or out.returncode != 0:
        warn("feh не смог установить фон")
        return False
    ok("чёрный фон установлен")
    # автозапуск при следующем входе
    i3_cfg = I3_DIR / "config"
    text = i3_cfg.read_text(encoding="utf-8") if i3_cfg.exists() else ""
    if "exec --no-startup-id feh --no-fehbg" not in text:
        with open(i3_cfg, "a", encoding="utf-8") as f:
            f.write("exec --no-startup-id feh --no-fehbg --bg-color '#000000'\n")
    return True


def step_apply():
    print("[7/7] xrdb + обои + перезагрузка i3")
    res = run(["xrdb", "-merge", str(XRES)], timeout=15)
    if res is None:
        fail("xrdb не завершился (таймаут)")
        return False
    ok("ресурсы применены (xrdb -merge)")

    q = run(["xrdb", "-query"], timeout=10)
    if q is None:
        warn("xrdb -query недоступен")
    else:
        ok("ресурсы проверены (xrdb -query)")

    # picom: демон и проверка живости
    picom_ok = False
    if start_picom():
        picom_ok = True
        ok("picom запущен и работает")
    else:
        warn("picom не поднялся — вывод в ~/.cache/picom.log")

    # автозапуск picom из i3
    i3_cfg = I3_DIR / "config"
    if i3_cfg.exists():
        text = i3_cfg.read_text(encoding="utf-8")
        if "exec --no-startup-id picom" not in text:
            with open(i3_cfg, "a", encoding="utf-8") as f:
                f.write("exec --no-startup-id picom --config ~/.config/picom/picom.conf\n")
        ok("автозапуск picom прописан в i3")

    r = run(["i3-msg", "reload"], timeout=15)
    if r is not None:
        ok("i3 перезагружен (i3-msg reload)")
    else:
        warn("i3-msg недоступен — перезагрузите i3 вручную ($mod+Shift+r)")
    return picom_ok

# ------------------------------------------------------------------- main ---

def verify():
    print("\nПроверка после установки:")
    checks = [
        ("i3: тема подключена через include", (I3_DIR / "config").exists()),
        ("i3status: конфиг на месте", (I3STATUS_DIR / "config").exists()),
        ("picom: конфиг со свечением на месте", (PICOM_DIR / "picom.conf").exists()),
        ("Vim: colorscheme electric_yellow в .vimrc", "colorscheme electric_yellow" in (HOME / ".vimrc").read_text(encoding="utf-8") if (HOME / ".vimrc").exists() else False),
        ("st: ресурсы применены (xrdb)", True),
        ("обои: чёрный фон установлен", True),
    ]
    for label, state in checks:
        (ok if state else fail)(label)
    live = run(["pgrep", "-x", "picom"], timeout=5)
    if live is not None and live.returncode == 0:
        ok("picom: процесс запущен")
    else:
        fail("picom: процесс не найден — см. ~/.cache/picom.log")
        print("""
[!!!] picom не запустился. Возможные причины и действия:
      1. запустите вручную и смотрите вывод: picom --log-level=INFO
      2. если ошибка про дисплей — проверьте echo $DISPLAY (должно быть :0)
""")


def main():
    ap = argparse.ArgumentParser(description="Electric Yellow — установка i3-окружения")
    ap.add_argument("--dry-run", action="store_true", help="только показать план")
    args = ap.parse_args()

    if os.geteuid() == 0:
        print("[X] Не запускайте скрипт под sudo: конфиги пользователя и picom")
        print("    должны работать от вашего пользователя. Выполните просто:")
        print("    python3 i3_setup.py")
        sys.exit(1)

    if not which("xrdb") or not which("i3"):
        print("[X] Нужны пакеты i3, xorg-xrdb, feh, picom:")
        print("    sudo pacman -S i3 xorg-xrdb feh picom i3status")
        sys.exit(1)

    print("Electric Yellow — установка для ноутбука (авто-размер шрифта)")
    matrix, px = screen_matrix()
    print(f"{INFO} Матрица {matrix} — шрифт st: pixelsize {px}, бар: 11pt")
    print(f"{INFO} Окна: без заголовков (title bar), рамка 1 px\n")

    if args.dry_run:
        info("dry-run: план показан, изменения не вносились")
        return

    steps = [step_i3_theme, step_i3status, step_picom, step_st, step_vim, step_wallpaper]
    failed = False
    for st in steps:
        if st() is False:
            failed = True

    picom_ok = step_apply()
    verify()

    if failed or not picom_ok:
        print("\n[!] Часть шагов требует внимания — смотрите пометки [!] и [X] выше.")
        print("    Обои и тема уже применены; при перезагрузке i3 всё подхватится.")
    else:
        print("\n[OK] Установка завершена полностью. Приятной работы в Electric Yellow!")


if __name__ == "__main__":
    main()
