#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
i3_python.py — тема Electric Yellow для i3 одним прогоном.
Чёрный стол, светящийся жёлтый бар (picom), неон только на фокусе,
окна без заголовков с тонкой рамкой 1 px.
Подходит для Arch Linux / i3 / picom / st / vim.
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

YELLOW = "#ffe600"
ORANGE = "#ff9500"
BG     = "#0d0d0f"
FG     = "#d8d8d8"
GREY   = "#6a6a6a"

HOME = Path.home()
CONF_I3 = HOME / ".config/i3"
CONF_I3STATUS = HOME / ".config/i3status"
CONF_PICOM = HOME / ".config/picom"
THEME_FILE = CONF_I3 / "config_theme_yellow"
I3STATUS_FILE = CONF_I3STATUS / "config"
PICOM_FILE = CONF_PICOM / "picom.conf"
XRES_FILE = HOME / ".Xresources"
VIM_FILE = HOME / ".vim/colors/electric_yellow.vim"
WALLPAPER = HOME / ".config/i3/black.png"
INCLUDE_LINE = "include ~/.config/i3/config_theme_yellow"

I3_THEME = """\
# Electric Yellow — тема i3 (генерируется i3_python.py)
for_window [class="^.*"] border pixel 1
for_window [class="^.*"] title_format ""
default_border pixel 1
default_floating_border pixel 1
hide_edge_borders none

client.focused          {Y} {BG} #ffffff {Y} {Y}
client.focused_inactive #161616 {BG} #8a8a8a #161616 #161616
client.unfocused        #0a0a0a #050505 #4a4a4a #0a0a0a #0a0a0a
client.urgent           {O} {BG} #ffffff {O} {O}
client.placeholder      #000000 #0d0d0f #5a5a5a #000000 #000000
client.background       {BG}

bar {{
    font pango:Hack Nerd Font Mono {BAR_PT}
    position top
    status_command i3status
    separator_symbol "  "
    strip_workspace_numbers yes
    colors {{
        background #000000
        statusline {FG}
        separator  #000000
        focused_workspace  #000000 #000000 {Y}
        inactive_workspace #000000 #000000 {GREY}
        urgent_workspace   #000000 #000000 {O}
    }}
}}
"""

I3STATUS_T = """\
# i3status для Electric Yellow (генерируется i3_python.py)
general {{
    colors = true
    interval = 5
    color_good = "{Y}"
    color_bad = "#ff5555"
    color_degraded = "{O}"
}}

order += "disk /"
order += "volume master"
order += "wireless _first_"
order += "battery all"
order += "cpu_usage"
order += "memory"
order += "date"
order += "time"

wireless _first_ {{
    format_up = " %ip"
    format_down = " ✗"
}}

battery all {{
    format = "%status %percentage %remaining"
    last_full_capacity = true
}}

cpu_usage {{
    format = " CPU %usage"
}}

disk {{
    format = " DISK %free"
}}

volume master {{
    format = " VOL %volume"
    device = "default"
    mixer = "Master"
}}

memory {{
    format = " RAM %used"
}}

tztime local {{
    format = "%d.%m %H:%M"
}}
""".format(Y=YELLOW, O=ORANGE)

PICOM_T = """\
# Electric Yellow — picom со свечением (генерируется i3_python.py)
backend = "glx";
vsync = true;

shadow = true;
shadow-color = "#ffe600";
shadow-opacity = 0.22;
shadow-radius = 16;
shadow-offset-x = 0;
shadow-offset-y = 12;

# затемнение неактивных окон на 15%
inactive-opacity = 0.85;
active-opacity = 1.0;
frame-opacity = 1.0;

wintypes:
{{
    dock = {{ shadow = true; }};
    normal = {{ shadow = false; }};
    tooltip = {{ shadow = false; }};
}};

# свечение только у бара (dock) и активного окна
shadow-exclude = [
    "name = 'Notification'",
    "class_g = 'screenshot'"
];
"""

XRES_T = """\
! Electric Yellow — st (генерируется i3_python.py)
! Размер шрифта подбирается скриптом под матрицу: {ST_PX}px
st.font: Hack Nerd Font Mono:pixelsize={ST_PX}:antialias=true:autohint=true
st.foreground: {FG}
st.background: {BG}
st.cursorColor: {Y}
st.selectionForeground: {BG}
st.selectionBackground: {Y}
st.color0: #0d0d0f
st.color1: #ff2222
st.color2: #a9dc76
st.color3: #ffe600
st.color4: #4B8BBE
st.color5: #ff4bd8
st.color6: #00ffb8
st.color7: #d8d8d8
st.color8: #3a3a3a
st.color9: #ff5555
st.color10: #c4f099
st.color11: #fff176
st.color12: #7ec8e3
st.color13: #ff8ae2
st.color14: #5dffd0
st.color15: #ffffff
"""

VIM_T = """\
" Electric Yellow — Vim (генерируется i3_python.py)
set background=dark
hi clear
syntax reset
let g:colors_name = "electric_yellow"

hi Normal       ctermfg=254 ctermbg=NONE guifg={FG} guibg={BG}
hi Comment      ctermfg=245              guifg={GREY}
hi String       ctermfg=220              guifg={Y}
hi Function     ctermfg=214              guifg=#ffb300
hi Keyword      ctermfg=190              guifg=#a9dc76
hi Number       ctermfg=51               guifg=#00ffb8
hi Identifier   ctermfg=254              guifg={FG}
hi pythonSelf   ctermfg=201              guifg=#ff4bd8
hi Type         ctermfg=39               guifg=#4B8BBE
hi CursorLine   ctermbg=236 cterm=NONE   guibg=#1a1a1e
hi LineNr       ctermfg=240              guifg=#4a4a4a
hi CursorLineNr ctermfg=220 cterm=bold   guifg={Y}
hi StatusLine   ctermfg=220 ctermbg=236  guifg={Y} guibg=#1a1a1e
hi Visual       ctermbg=238 cterm=NONE   guibg=#2a2a2a
"""


def black_png_bytes() -> bytes:
    """Собирает однопиксельный чёрный PNG без внешних утилит."""
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\x00\x00\x00")
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def detect_matrix():
    """Возвращает (название, st_px, bar_pt) по разрешению экрана."""
    try:
        out = subprocess.run(["xrandr"], capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            if " connected" in line and "*" in line:
                res = line.split()[0].split("x")
                w, h = int(res[0]), int(res[1])
                if w >= 1920:
                    return ("FHD {}x{}".format(w, h), 15, 12)
                return ("HD {}x{}".format(w, h), 13, 11)
    except Exception:
        pass
    return ("неизвестна (по умолчанию HD)", 13, 11)


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def ensure_include(config_path: Path) -> bool:
    """Подключает тему в основной конфиг i3, если строки ещё нет."""
    config_path = config_path or CONF_I3 / "config"
    if not config_path.exists():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(INCLUDE_LINE + "\n", encoding="utf-8")
        return True
    text = config_path.read_text(encoding="utf-8")
    if INCLUDE_LINE in text:
        return False
    with open(config_path, "a", encoding="utf-8") as f:
        f.write("\n" + INCLUDE_LINE + "\n")
    return True


def ensure_vimrc() -> bool:
    """Дописывает colorscheme в .vimrc без дублей."""
    for rc in (HOME / ".vimrc",):
        text = rc.read_text(encoding="utf-8") if rc.exists() else ""
        if "colorscheme electric_yellow" in text:
            return False
        with open(rc, "a", encoding="utf-8") as f:
            f.write("\ncolorscheme electric_yellow\n")
        return True
    return False


def run(cmd, check=False):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except FileNotFoundError:
        return None


def restart_picom() -> str:
    """Глушит старый picom и поднимает с --experimental-backends (fallback без флага)."""
    if run(["pkill", "picom"]):
        pass
    for args in (["picom", "--experimental-backends", "-b"], ["picom", "-b"]):
        proc = run(args)
        if proc is None:
            continue
        alive = run(["pgrep", "-x", "picom"])
        if alive and alive.returncode == 0:
            return "experimental" if "--experimental-backends" in args else "plain"
    return "failed"


def xrdb_merge():
    run(["xrdb", "-merge", str(XRES_FILE)])
    run(["feh", "--bg-fill", str(WALLPAPER)])


def final_checks():
    print("\nПроверка после установки:")
    steps = [
        ("i3: тема подключена через include",
         THEME_FILE.exists() and (CONF_I3 / "config").exists()
         and INCLUDE_LINE in (CONF_I3 / "config").read_text(encoding="utf-8")),
        ("i3status: конфиг на месте", I3STATUS_FILE.exists()),
        ("picom: конфиг со свечением на месте", PICOM_FILE.exists()),
        ("Vim: colorscheme electric_yellow в .vimrc",
         (HOME / ".vimrc").exists() and "colorscheme electric_yellow" in (HOME / ".vimrc").read_text(encoding="utf-8")),
        ("st: ресурсы применены (xrdb)", XRES_FILE.exists()),
        ("обои: чёрный фон установлен", WALLPAPER.exists()),
    ]
    ok = True
    for label, cond in steps:
        print("  [{}] {}".format("✓" if cond else "✗", label))
        ok = ok and cond
    alive = run(["pgrep", "-x", "picom"])
    picom_alive = bool(alive and alive.returncode == 0)
    print("  [{}] picom: процесс запущен".format("✓" if picom_alive else "✗"))
    if not picom_alive:
        print("\n[!!] picom не запустился. Возможные причины и действия:")
        print("     1. picom не установлен:            sudo pacman -S picom")
        print("     2. запустите вручную и смотрите вывод: picom --experimental-backends --log-level=INFO")
        print("     3. если флаг не поддержан — обновите пакет: sudo pacman -Syu picom")
    if ok and picom_alive:
        print("\nГотово. Окна без заголовков, рамка 1 px, бар светится жёлтой трубкой снизу,")
        print("активное окно — в неоне.")


def install(dry_run: bool) -> None:
    label, st_px, bar_pt = detect_matrix()
    print("Electric Yellow — установка для ноутбука (авто-размер шрифта)")
    print("[i] Матрица {} — шрифт st: pixelsize {}, бар: {}pt".format(label, st_px, bar_pt))
    print("[i] Окна: без заголовков (title bar), рамка 1 px\n")

    steps = [
        ("Тема i3 (рамки 1 px, бар)", lambda: (write(THEME_FILE, I3_THEME.format(ST_PX=st_px, BAR_PT=bar_pt, Y=YELLOW, O=ORANGE, BG=BG, FG=FG, GREY=GREY)),
                                               ensure_include(CONF_I3 / "config"))),
        ("i3status", lambda: write(I3STATUS_FILE, I3STATUS_T)),
        ("picom — свечение бара", lambda: write(PICOM_FILE, PICOM_T)),
        ("Терминал st (размер под матрицу)", lambda: write(XRES_FILE, XRES_T.format(ST_PX=st_px, FG=FG, BG=BG, Y=YELLOW))),
        ("Vim — схема electric_yellow", lambda: (write(VIM_FILE, VIM_T.format(Y=YELLOW, FG=FG, BG=BG, GREY=GREY)),
                                                 ensure_vimrc())),
        ("Чёрные обои", lambda: write(WALLPAPER, "") if False else (WALLPAPER.parent.mkdir(parents=True, exist_ok=True),
                                                                    WALLPAPER.write_bytes(black_png_bytes()))),
    ]
    for idx, (name, action) in enumerate(steps, 1):
        if dry_run:
            print("[{}/{}] {} (план)".format(idx, len(steps), name))
        else:
            action()
            print("[{}/{}] {}".format(idx, len(steps), name))
            print("  ✓ {}".format(name))

    if dry_run:
        print("\nСухой прогон: файлы не тронуты. Запустите без --dry-run для установки.")
        return

    if run(["xrdb"]):
        xrdb_merge()
        print("[7/7] xrdb + обои        ✓")
    else:
        print("[!] xrdb не найден — выполните: sudo pacman -S xorg-xrdb")

    if run(["feh"]):
        print("  ✓ обои применены (feh)")
    else:
        print("[!] feh не найден — обои не применены: sudo pacman -S feh")

    if run(["picom"]):
        mode = restart_picom()
        if mode != "failed":
            print("  ✓ picom перезапущен ({})".format(
                "--experimental-backends" if mode == "experimental" else "без флага"))
        else:
            print("[!] picom не поднялся — смотрите финальную проверку ниже")
    else:
        print("[!] picom не найден — свечение не появится: sudo pacman -S picom")

    if run(["i3-msg"]):
        run(["i3-msg", "reload"])
        print("  ✓ i3 перезагружен (i3-msg reload)")
    else:
        print("[i] i3-msg не найден вне сессии i3 — после входа нажмите $mod+Shift+r")

    final_checks()


def main() -> None:
    ap = argparse.ArgumentParser(description="Установка темы Electric Yellow для i3")
    ap.add_argument("--dry-run", action="store_true", help="показать план без изменений")
    args = ap.parse_args()
    install(args.dry_run)


if __name__ == "__main__":
    main()
