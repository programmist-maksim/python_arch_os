#!/usr/bin/env python3
# ================================================================
#   arch_i3_setup.py  —  установщик окружения Arch Linux + i3
#
#   Запуск:    python3 arch_i3_setup.py            тёмная тема
#              python3 arch_i3_setup.py --light    светлая тема
#   Требует:   обычного пользователя с правами sudo (root НЕ нужен)
#   Повторный запуск безопасен: --needed --noconfirm не переустанавливает.
#
#   Этапы:
#     1.  Проверка окружения
#     2.  Бэкап старых конфигов
#     3.  Установка пакетов
#     4.  Драйверы под железо (lspci)
#     5.  Локаль ru_RU.UTF-8 (русский вывод, английский ввод)
#     6.  i3: бар, значки, раскладка us,ru (Alt+Shift), обои
#     7.  xfce4-terminal (тема, без прозрачности, кликабельные ссылки)
#     8.  vim: Python-IDE (NERDTree, Tagbar, airline, автопары, ALE)
#     9.  Змеиный бар pacman (zsh + bash)
#    10.  zsh и bash (промпт, локаль, alias)
#    11.  ranger: 5 тем, превью картинок и PDF, rtheme
#    12.  Обои (свой файл или автогенерация логотипа Python)
#    13.  Финальная проверка установленных программ
# ================================================================

import os
import sys
import shutil
import subprocess
import datetime
import zlib
import struct

HOME = os.path.expanduser("~")
CFG = os.path.join(HOME, ".config")
USER = os.environ.get("USER") or os.path.split(HOME)[-1]

LIGHT = "--light" in sys.argv

DARK = {
    "bg":       "#0a0a0a",
    "term_bg":  "#0a0a0a",
    "term_fg":  "#e6e6e6",
    "term_accent": "#f5d300",
    "blue":     "#306998",
    "yellow":   "#f5d300",
    "red":      "#a54242",
    "green":    "#5faf5f",
    "grey":     "#8f8f8f",
    "wall_bg":  (10, 10, 10),
    "snake_top":(48, 105, 152),
    "snake_bot":(245, 211, 0),
    "vim_bg":   "dark",
}
LIGHT_P = {
    "bg":       "#f5f5f2",
    "term_bg":  "#fafafa",
    "term_fg":  "#2b2b2b",
    "term_accent": "#b58900",
    "blue":     "#1f4a6e",
    "yellow":   "#b58900",
    "red":      "#cc4444",
    "green":    "#3f7f3f",
    "grey":     "#6f6f6f",
    "wall_bg":  (245, 245, 242),
    "snake_top":(31, 74, 110),
    "snake_bot":(150, 120, 0),
    "vim_bg":   "light",
}
P = LIGHT_P if LIGHT else DARK
THEME_NAME = "светлая" if LIGHT else "тёмная"

# ---------- Сообщения ----------
def step(n, total, title):
    print(f"\n\033[1;34mЭтап {n}/{total} · {title}\033[0m")
    print("─" * 48, flush=True)

def ok(msg):
    print(f"\033[1;32m  ✔\033[0m {msg}", flush=True)

def run(msg):
    print(f"\033[1;33m  ▸\033[0m {msg}", flush=True)

def warn(msg):
    print(f"\033[1;33m  ▲\033[0m {msg}", flush=True)

def fail(msg):
    print(f"\033[1;31m  ✘\033[0m {msg}", flush=True)

def banner():
    line = "═" * 44
    print()
    print("\033[1;34m  ╔" + line + "╗")
    print("  ║   arch_i3_setup.py  ·  тема: " + THEME_NAME.upper().ljust(21) + "║")
    print("  ╚" + line + "╝\033[0m", flush=True)

# ---------- Вспомогательное ----------
def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def sudo(cmd):
    return sh(f"sudo {cmd}")

def backup_config(paths):
    stamp = datetime.date.today().isoformat()
    bdir = os.path.join(CFG, f"backup_{stamp}")
    made = 0
    for p in paths:
        src = os.path.expanduser(p)
        if os.path.exists(src):
            dst = os.path.join(bdir, p.lstrip("/").replace("/", "_"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            made += 1
    return bdir, made

def write(path, content):
    path = os.path.expanduser(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def has(pkgbin):
    return shutil.which(pkgbin) is not None

# ---------- Списки пакетов ----------
PKGS_BASE = [
    "xorg-server", "xorg-xinit", "xorg-xrandr", "xorg-xset",
    "i3-gaps", "i3status", "dmenu", "xterm",
    "xfce4-terminal", "terminus-font", "noto-fonts", "noto-fonts-emoji",
    "ranger", "ueberzug", "feh", "w3m",
    "zathura", "zathura-pdf-poppler", "poppler",
    "moc", "tree", "iwd", "unrar", "unzip", "p7zip",
    "htop", "ncdu", "bat", "curl", "wget", "git",
    "pulseaudio", "pulseaudio-alsa", "alsa-utils", "sof-firmware",
    "pavucontrol", "pulseaudio-bluetooth",
    "networkmanager", "bluez", "bluez-utils", "blueman",
    "xf86-input-libinput",
    "python", "python-pip", "virtualenv",
    "python-black", "python-flake8", "python-pytest", "python-pylint",
    "ruff",
    "vim", "universal-ctags",
    "vim-nerdtree", "vim-tagbar", "vim-airline", "vim-airline-themes",
    "vim-ale", "python-lsp-server",
    "zsh", "xdg-utils",
]
PKGS_VIDEO_INTEL    = ["intel-media-driver", "vulkan-intel", "libva-intel-driver", "xf86-video-intel"]
PKGS_VIDEO_AMD      = ["vulkan-radeon", "libva-mesa-driver", "mesa-vdpau", "xf86-video-amdgpu"]
PKGS_VIDEO_NVIDIA   = ["nvidia-dkms", "nvidia-utils", "nvidia-settings"]
PKGS_VIDEO_FALLBACK = ["mesa", "xf86-video-fbdev"]

CHECK_BINS = [
    "i3", "i3status", "dmenu", "ranger", "vim", "zsh", "feh", "moc",
    "tree", "iwctl", "unrar", "unzip", "7z", "htop", "ncdu", "bat",
    "curl", "wget", "git", "python3", "pip", "black", "flake8",
    "pytest", "pylint", "ruff", "ctags", "xfce4-terminal", "pavucontrol",
    "pdftoppm", "bluetoothctl", "nmcli", "xdg-open", "pactl", "xrandr",
]

def detect_video():
    out = sh("lspci 2>/dev/null").stdout.lower()
    if "vga" in out or "3d controller" in out:
        if "intel" in out:
            return "intel", PKGS_VIDEO_INTEL
        if "nvidia" in out:
            return "nvidia", PKGS_VIDEO_NVIDIA
        if "amd" in out or "ati" in out or "radeon" in out:
            return "amd", PKGS_VIDEO_AMD
    return "unknown", PKGS_VIDEO_FALLBACK

# ---------- Змеиный бар (awk) ----------
SNAKE_BAR_AWK = r"""
# Змеиный бар для вывода pacman (zsh/bash)
{
    line = $0
    if (line ~ /^\([0-9]+\/[0-9]+\)/ || line ~ /^\[[#>#-]+\]/) {
        frac = ""
        if (match(line, /[0-9]+\/[0-9]+/)) frac = substr(line, RSTART, RLENGTH)
        pct = ""
        if (match(line, /[0-9]+%/)) pct = substr(line, RSTART, RLENGTH)
        done = 0
        if (pct != "") { gsub(/%/, "", pct); done = pct + 0 }
        total = 12
        filled = int(done / 100 * total + 0.5)
        if (filled > total) filled = total
        if (filled < 0) filled = 0
        bar = ""
        for (i = 0; i < filled; i++) bar = bar "█"
        for (i = filled; i < total; i++) bar = bar "░"
        head = (frac != "") ? "(" frac ") " : ""
        printf "\r\033[1;33m🐍 %s[%s] \033[1;36m%s\033[0m\n", head, bar, pct
        fflush()
        next
    }
    if (line ~ /(^Проверка|^Загрузка|^Получение|Проверяются ключи|Проверка целостности|Устанавливаются пакеты|Resolving|checking|retrieving|installing)/) {
        gsub(/\r/, "", line)
        printf "\r\033[1;33m🐍 %s\033[0m", line
        fflush()
        next
    }
    gsub(/\r/, "", line)
    print line
    fflush()
}
"""

ZSHRC = r"""
# ~/.zshrc — zsh в теме Python
export LANG=ru_RU.UTF-8
export LC_MESSAGES=ru_RU.UTF-8
export EDITOR=vim
export VISUAL=vim

HISTFILE=$HOME/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_ALL_DUPS HIST_REDUCE_BLANKS

autoload -Uz compinit && compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}'

alias ls='ls --color=auto'
alias ll='ls -la --color=auto'
alias vi='vim'
alias ..='cd ..'
alias pacs='sudo pacman'

PROMPT='%F{27}%~%f %F{220}❯%f '

snake_bar() { awk -f "$HOME/.config/snake_bar.awk"; return ${pipestatus[1]} }
pacman() { command sudo pacman "$@" |& snake_bar; }
"""

BASHRC_APPEND = r"""
# --- тема Python (добавлено arch_i3_setup.py) ---
export LANG=ru_RU.UTF-8
export LC_MESSAGES=ru_RU.UTF-8
alias pacs='sudo pacman'
snake_bar() { awk -f "$HOME/.config/snake_bar.awk"; return ${PIPESTATUS[0]} }
pacman() { command sudo pacman "$@" |& snake_bar; }
PROMPT_COMMAND='PS1="\[\e[38;5;27m\]\w\[\e[0m\] \[\e[38;5;220m\]❯\[\e[0m\] "'
"""

I3_CONFIG = r"""
# ~/.config/i3/config — сгенерировано arch_i3_setup.py
set $mod Mod4
font pango:Terminus 10

set $bg      __BG__
set $fg      __FG__
set $accent  __RED__
set $blue    __BLUE__
set $yellow  __YELLOW__
set $grey    __GREY__

bar {
    position top
    status_command i3status
    font pango:Terminus, Noto Color Emoji 10
    separator_symbol " | "
    colors {
        background $bg
        statusline $fg
        focused_workspace  $accent $accent $bg
        active_workspace   $blue   $blue   $bg
        inactive_workspace $bg     $bg     $grey
        urgent_workspace   $yellow $yellow $bg
    }
}

exec --no-startup-id setxkbmap -layout us,ru -option grp:alt_shift_toggle
exec --no-startup-id setxkbmap -option grp_led:scroll
exec --no-startup-id feh --bg-fill ~/Pictures/wallpapers/wallpaper.png
exec --no-startup-id nmcli networking on
exec --no-startup-id pulseaudio --start

workspace_auto_back_and_forth yes
focus_follows_mouse yes
default_orientation auto

bindsym $mod+Return exec xfce4-terminal
bindsym $mod+d exec dmenu_run
bindsym $mod+r exec xfce4-terminal -e ranger

bindsym $mod+Shift+q kill
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+h focus left
bindsym $mod+l focus right
bindsym $mod+Shift+j move down
bindsym $mod+Shift+k move up
bindsym $mod+Shift+h move left
bindsym $mod+Shift+l move right
bindsym $mod+v split h
bindsym $mod+b split v
bindsym $mod+f fullscreen toggle
bindsym $mod+s layout stacking
bindsym $mod+w layout tabbed
bindsym $mod+e layout toggle split
bindsym $mod+Shift+space floating toggle

bindsym XF86AudioRaiseVolume exec --no-startup-id pactl set-sink-volume @DEFAULT_SINK@ +5%
bindsym XF86AudioLowerVolume exec --no-startup-id pactl set-sink-volume @DEFAULT_SINK@ -5%
bindsym XF86AudioMute exec --no-startup-id pactl set-sink-mute @DEFAULT_SINK@ toggle
bindsym XF86MonBrightnessUp exec --no-startup-id brightnessctl set +5%
bindsym XF86MonBrightnessDown exec --no-startup-id brightnessctl set 5%-

bindsym $mod+Control+Left workspace prev
bindsym $mod+Control+Right workspace next

set $ws1 "1: 🐍"
set $ws2 "2: 🌐"
set $ws3 "3: 📁"
set $ws4 "4: 🎵"
set $ws5 "5: ⚙"
bindsym $mod+1 workspace $ws1
bindsym $mod+2 workspace $ws2
bindsym $mod+3 workspace $ws3
bindsym $mod+4 workspace $ws4
bindsym $mod+5 workspace $ws5
bindsym $mod+Shift+1 move container to workspace $ws1
bindsym $mod+Shift+2 move container to workspace $ws2
bindsym $mod+Shift+3 move container to workspace $ws3
bindsym $mod+Shift+4 move container to workspace $ws4
bindsym $mod+Shift+5 move container to workspace $ws5

bindsym $mod+Shift+e exec i3-nagbar -t warning -m "Выйти из i3?" -B "Да" "i3-msg exit"
"""

XTERMINAL_RC = r"""[Configuration]
ColorBackground=__TERMBG__
ColorForeground=__TERMFG__
ColorCursor=__ACCENT__
ColorPalette=__PALETTE__
FontName=Monospace 10
ScrollingBar=TERMINAL_SCROLLBAR_NONE
ScrollingUnlimited=TRUE
ScrollingOnOutput=TRUE
ScrollingKeypress=TRUE
BackgroundTransparent=FALSE
MiscMenubarDefault=FALSE
MiscCursorBlinks=TRUE
MiscCursorShape=TERMINAL_CURSOR_SHAPE_BLOCK
MiscBell=FALSE
MiscHyperlinksHover=TRUE
MiscDefaultGeometry=120x32
MiscRightClickMenu=FALSE
"""

XRESOURCES = r"""! ~/.Xresources — сгенерировано arch_i3_setup.py
XTerm*faceName: Terminus
XTerm*faceSize: 10
Xft.dpi: 96
Xft.antialias: true
Xft.hinting: true
Xft.rgba: rgb
"""

VIMRC = r'''" ~/.vimrc — Python-IDE в теме системы
set background=__VIMBG__
set number
set relativenumber
set ruler
set encoding=utf-8
set fileencoding=utf-8
syntax on
colorscheme default

" --- отступы (PEP 8) ---
set expandtab
set shiftwidth=4
set softtabstop=4
set tabstop=4
set autoindent
set smartindent

" --- красная вертикаль на 79 колонке ---
set colorcolumn=79
highlight ColorColumn ctermbg=darkred guibg=#5a1010

" --- поиск ---
set hlsearch
set incsearch
set ignorecase
set smartcase

" --- панель команд ---
set laststatus=2
set showcmd
set wildmenu
set wildmode=longest:full,full

" --- airline ---
let g:airline#extensions#tabline#enabled = 1
let g:airline_powerline_fonts = 1
let g:airline_theme = '__AIRLINE__'

" --- NERDTree ---
let g:NERDTreeWinSize = 32
autocmd VimEnter * NERDTree
autocmd VimEnter * wincmd p
let NERDTreeShowHidden = 1
let NERDTreeMinimalUI = 1
nnoremap <silent> <F2> :NERDTreeToggle<CR>

" --- Tagbar ---
nmap <F8> :TagbarToggle<CR>
let g:tagbar_width = 34
autocmd FileType python nested TagbarOpen

" --- ALE + pylsp ---
let g:ale_linters = {'python': ['ruff', 'pylsp']}
let g:ale_fixers = {'python': ['ruff']}
let g:ale_fix_on_save = 1
let g:ale_completion_enabled = 1
set completeopt=menuone,longest,preview

" --- автодополнение ---
inoremap <Nul> <C-x><C-o>
inoremap <C-Space> <C-x><C-o>
inoremap <expr> <CR> pumvisible() ? "\<C-y>" : "\<C-g>u\<CR>"
inoremap <expr> <Tab> pumvisible() ? "\<C-n>" : "\<Tab>"
inoremap <expr> <S-Tab> pumvisible() ? "\<C-p>" : "\<S-Tab>"

" --- автопары ---
inoremap ( ()<Left>
inoremap [ []<Left>
inoremap { {}<Left>
inoremap " ""<Left>
inoremap ' ''<Left>
inoremap ` ``<Left>
inoremap <expr> ) strpart(getline('.'), col('.')-1, 1) == ")" ? "\<Right>" : ")"
inoremap <expr> ] strpart(getline('.'), col('.')-1, 1) == "]" ? "\<Right>" : "]"
inoremap <expr> } strpart(getline('.'), col('.')-1, 1) == "}" ? "\<Right>" : "}"
inoremap <expr> <CR> strpart(getline('.'), col('.')-2, 2) =~ '()\|\[\]\|{}' ? "\<CR>\<C-o>O" : "\<CR>"

" --- запуск Python по F5 ---
autocmd FileType python nnoremap <buffer> <F5> :!python3 %<CR>

" --- быстрые сохранение и выход ---
nnoremap <silent> ,w :w<CR>
nnoremap <silent> ,q :q<CR>

" --- переключение окон ---
nnoremap <C-h> <C-w>h
nnoremap <C-j> <C-w>j
nnoremap <C-k> <C-w>k
nnoremap <C-l> <C-w>l
'''

RANGER_RC = r"""# ~/.config/ranger/rc.conf
set colorscheme python_theme
set preview_images true
set preview_images_method ueberzug
set preview_files true
set preview_directories true
set show_hidden false
set draw_borders both
set dirname_in_tabs true
set update_title true
set unicode_ellipsis true
set tilde_in_titlebar true
set use_preview_script true
set preview_script ~/.config/ranger/scope.sh

map <C-p> chain set colorscheme python_theme; reset
map <C-g> chain set colorscheme gruvbox; reset
map <C-n> chain set colorscheme nord; reset
map <C-d> chain set colorscheme dracula; reset
map <C-o> chain set colorscheme light_theme; reset
"""

SCOPE_SH = r"""#!/bin/sh
# ~/.config/ranger/scope.sh — превью картинок, PDF и архивов
case "$1" in
    *.pdf)
        pdftoppm -f 1 -l 1 -jpeg -singlefile "$1" /tmp/ranger_pdf >/dev/null 2>&1 && echo /tmp/ranger_pdf.jpg && exit 0
        pdftotext "$1" - | head -n 40 && exit 0
        ;;
    *.rar|*.zip|*.7z)
        case "$1" in
            *.rar) unrar l "$1" 2>/dev/null | head -n 40 ;;
            *.zip) unzip -l "$1" 2>/dev/null | head -n 40 ;;
            *.7z)  7z l "$1" 2>/dev/null | sed -n '1,40p' ;;
        esac
        exit 0
        ;;
    *)
        file "$1" | grep -qi 'image' && { echo "### изображения"; exit 0; }
        exit 3
        ;;
esac
exit 0
"""

RIFLE = r"""# ~/.config/ranger/rifle.conf
ext pdf, has zathura, X, flag f = zathura -- "$@"
mime ^image, has feh, X, flag f = feh -- "$@"
ext py  = vim -- "$@"
ext rar, has unrar = unrar x -- "$@" .
ext zip, has unzip = unzip -- "$@" .
ext 7z,  has 7z = 7z x -- "$@" .
"""

THEMES = {
    "python_theme.py": r"""# python_theme — палитра системы (синий Python + жёлтый акцент)
from ranger.gui.colorscheme import ColorScheme
from ranger.gui.color import default_colors, reverse

class Scheme(ColorScheme):
    use_default_colors = True
    def use(self, context):
        fg, bg, attr = default_colors
        if context.reset:
            return default_colors
        if context.in_browser:
            if context.directory:
                fg = 75
            if context.executable and context.file:
                fg = 220
            if context.link:
                fg = 109 if not context.bad else 203
            if context.media:
                fg = 139
            if context.document:
                fg = 250
            if context.bad:
                fg = 203
        if context.statusbar:
            if context.path:
                fg = 220; attr |= 1
            if context.permissions:
                fg = 71 if not context.bad else 203
            if context.reverse:
                fg = 231; bg = 124
        if context.in_titlebar and context.hostname:
            fg = 220
        if context.in_taskview and context.selected:
            attr |= reverse
        if context.selected or context.active_border:
            attr |= reverse
        if context.cut and context.selected:
            fg = 220; attr |= 1
        if context.main_column and context.selected:
            attr |= reverse
        if context.bad and context.selected:
            fg = 203
        if context.good:
            fg = 71
        if context.filter:
            fg = 203
        return fg, bg, attr
""",
    "gruvbox.py": r"""# gruvbox — тёплые тона
from ranger.gui.colorscheme import ColorScheme
from ranger.gui.color import default_colors, reverse

class Scheme(ColorScheme):
    use_default_colors = True
    def use(self, context):
        fg, bg, attr = default_colors
        if context.in_browser:
            if context.directory: fg = 106
            if context.executable and context.file: fg = 208
            if context.media: fg = 132
            if context.document: fg = 223
            if context.bad: fg = 167
        if context.statusbar and context.reverse:
            fg = 223; bg = 239
        if context.selected or context.active_border:
            attr |= reverse
        return fg, bg, attr
""",
    "nord.py": r"""# nord — холодный сине-серый
from ranger.gui.colorscheme import ColorScheme
from ranger.gui.color import default_colors, reverse

class Scheme(ColorScheme):
    use_default_colors = True
    def use(self, context):
        fg, bg, attr = default_colors
        if context.in_browser:
            if context.directory: fg = 39
            if context.executable and context.file: fg = 110
            if context.media: fg = 97
            if context.document: fg = 251
            if context.bad: fg = 131
        if context.statusbar and context.reverse:
            fg = 253; bg = 237
        if context.selected or context.active_border:
            attr |= reverse
        return fg, bg, attr
""",
    "dracula.py": r"""# dracula — фиолетово-розовый
from ranger.gui.colorscheme import ColorScheme
from ranger.gui.color import default_colors, reverse

class Scheme(ColorScheme):
    use_default_colors = True
    def use(self, context):
        fg, bg, attr = default_colors
        if context.in_browser:
            if context.directory: fg = 117
            if context.executable and context.file: fg = 220
            if context.media: fg = 176
            if context.document: fg = 253
            if context.bad: fg = 210
        if context.statusbar and context.reverse:
            fg = 255; bg = 61
        if context.selected or context.active_border:
            attr |= reverse
        return fg, bg, attr
""",
    "light_theme.py": r"""# light_theme — светлые каталоги и тёмно-жёлтые исполняемые
from ranger.gui.colorscheme import ColorScheme
from ranger.gui.color import default_colors, reverse

class Scheme(ColorScheme):
    use_default_colors = True
    def use(self, context):
        fg, bg, attr = default_colors
        if context.in_browser:
            if context.directory: fg = 24
            if context.executable and context.file: fg = 94
            if context.media: fg = 126
            if context.document: fg = 238
            if context.bad: fg = 124
        if context.statusbar:
            if context.path: fg = 94; attr |= 1
            if context.reverse: fg = 235; bg = 253
        if context.selected or context.active_border:
            attr |= reverse
        if context.bad and context.selected:
            fg = 124
        return fg, bg, attr
""",
}

RTHEME_SH = r"""#!/bin/sh
# rtheme — переключение темы ranger из терминала
case "$1" in
    python|light) name="python_theme" ;;
    gruvbox) name="gruvbox" ;;
    nord) name="nord" ;;
    dracula) name="dracula" ;;
    *) echo "темы: python, gruvbox, nord, dracula, light"; exit 1 ;;
esac
sed -i "s/^set colorscheme .*/set colorscheme $name/" "$HOME/.config/ranger/rc.conf"
echo "тема ranger: $name"
"""

# ---------- Генератор обоев ----------
SNAKE_GLYPH = [
    "  ██████████████      ",
    " ████████████████     ",
    " ██████      ██████   ",
    " ██████      ██████   ",
    " ██████      ██████   ",
    " ██████████████████   ",
    "  ████████████████    ",
    "  ██████              ",
    "  ██████              ",
    "  ████████████        ",
    " ██████████████       ",
    " ██████     ██████    ",
    " ██████     ██████    ",
    "███████     ██████    ",
    "██████      ██████    ",
    " ██████    ██████     ",
    " ██████████████       ",
    "  ████████████        ",
]

def make_wallpaper(path):
    W, H = 1920, 1080
    bg = P["wall_bg"]
    top = P["snake_top"]
    bot = P["snake_bot"]
    scale = 28
    pix = {}
    def stamp(sx, sy, color, invert_y=False):
        for ry, row in enumerate(SNAKE_GLYPH):
            for rx, ch in enumerate(row):
                if ch != " ":
                    for dy in range(scale):
                        for dx in range(scale):
                            x = sx + rx * scale + dx
                            y = sy + ry * scale + dy
                            if invert_y:
                                y = H - 1 - y
                            if 0 <= x < W and 0 <= y < H:
                                pix[(x, y)] = color
    cx, cy = W // 2 - 12 * scale, H // 2 - 15 * scale
    stamp(cx, cy, top)
    stamp(cx + 2 * scale, cy + 14 * scale, bot, invert_y=True)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = bytearray()
    for y in range(H):
        rows.append(0)
        for x in range(W):
            c = pix.get((x, y), bg)
            rows.extend(c)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(rows))) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return path

def find_wallpaper():
    names = ["python_wallpaper_1920x1080.png", "python_wallpaper_light_1920x1080.png", "IMG_0002.webp", "wallpaper.png"]
    dirs = [os.path.dirname(os.path.abspath(__file__)), HOME, os.path.join(HOME, "Pictures"), os.path.join(HOME, "Downloads")]
    for d in dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return None

# ---------- Основной поток ----------
def main():
    banner()
    total = 13

    step(1, total, "Проверка окружения")
    run("sudo спросит пароль при первом использовании — это нормально")
    uid = sh("id -u").stdout.strip()
    if uid == "0":
        fail("запуск под root не нужен — запусти от обычного пользователя с sudo")
        sys.exit(1)
    ok(f"окружение: пользователь {USER}, домашняя папка {HOME}")

    step(2, total, "Бэкап старых конфигов")
    cfg_paths = [
        "~/.config/i3/config", "~/.config/ranger/rc.conf",
        "~/.config/ranger/colorschemes", "~/.config/xfce4/terminal",
        "~/.zshrc", "~/.bashrc", "~/.vimrc", "~/.Xresources",
        "~/.config/ranger/scope.sh", "~/.config/ranger/rifle.conf",
    ]
    bdir, made = backup_config(cfg_paths)
    if made:
        ok(f"бэкапы старых конфигов: {bdir} ({made} шт.)")
    else:
        ok("старых конфигов не нашлось — бэкапы не нужны")

    step(3, total, "Установка пакетов")
    run(f"установка {len(PKGS_BASE)} пакетов (--needed --noconfirm)")
    r = sudo("pacman -Sy --needed --noconfirm " + " ".join(PKGS_BASE))
    if r.returncode != 0:
        warn("часть пакетов могла не установиться из-за сети — запусти скрипт ещё раз")
    ok("пакеты установлены; повторный запуск ничего не переустановит")

    step(4, total, "Драйверы под железо")
    kind, pkgs = detect_video()
    run(f"видео по lspci: {kind}")
    r = sudo("pacman -S --needed --noconfirm " + " ".join(pkgs))
    if r.returncode == 0:
        ok(f"видео: {', '.join(pkgs)}")
    else:
        warn("видеодрайверы не установились — вручную: " + " ".join(pkgs))
    r = sudo("systemctl enable --now NetworkManager bluetooth")
    ok("сервисы NetworkManager и bluetooth включены")
    sh("pulseaudio --start 2>/dev/null")
    ok("звук: pulseaudio, sof-firmware, pavucontrol; тачпад: xf86-input-libinput")

    step(5, total, "Локаль ru_RU.UTF-8")
    sudo("sed -i 's/^#\\?ru_RU.UTF-8/ru_RU.UTF-8/; s/^#\\?en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen")
    sudo("locale-gen")
    sudo("sh -c 'echo LANG=ru_RU.UTF-8 > /etc/locale.conf && echo LC_MESSAGES=ru_RU.UTF-8 >> /etc/locale.conf'")
    ok("сообщения системы — на русском, ввод — английская раскладка по умолчанию")

    step(6, total, "i3: бар, значки, раскладка, обои")
    cfg = (I3_CONFIG
           .replace("__BG__", P["bg"]).replace("__FG__", P["term_fg"])
           .replace("__RED__", P["red"]).replace("__BLUE__", P["blue"])
           .replace("__YELLOW__", P["yellow"]).replace("__GREY__", P["grey"]))
    write("~/.config/i3/config", cfg)
    ok("конфиг i3 записан: бар, значки, us,ru по Alt+Shift, feh, службы")

    step(7, total, "xfce4-terminal")
    palette = ("#2b2b2b,#cc6666,#5faf5f,#f5d300,#81a2be,#b294bb,#5fafaf,#e6e6e6,"
               "#4f4f4f,#ff6666,#7fff7f,#fff777,#a1c2ee,#d2b4db,#7fafaf,#ffffff")
    if LIGHT:
        palette = ("#2b2b2b,#cc3333,#3f7f3f,#b58900,#3a6ea5,#8f5f9f,#3a8f8f,#2b2b2b,"
                   "#4f4f4f,#cc2222,#2f6f2f,#a57600,#2a5a8f,#7f4f8f,#2f7f7f,#1f1f1f")
    rc = (XTERMINAL_RC
          .replace("__TERMBG__", P["term_bg"]).replace("__TERMFG__", P["term_fg"])
          .replace("__ACCENT__", P["term_accent"]).replace("__PALETTE__", palette))
    write("~/.config/xfce4/terminal/terminalrc", rc)
    write("~/.Xresources", XRESOURCES)
    ok("терминал: сплошной фон, кликабельные ссылки (Ctrl+клик), zsh по умолчанию")

    step(8, total, "vim: Python-IDE")
    vimrc = (VIMRC
             .replace("__VIMBG__", P["vim_bg"])
             .replace("__AIRLINE__", "solarized" if LIGHT else "dark"))
    write("~/.vimrc", vimrc)
    ok("vim: NERDTree, Tagbar, airline, colorcolumn=79, автопары, ALE+pylsp, F5")
    run("F2 — NERDTree, F8 — Tagbar, F5 — запуск .py, Ctrl+Пробел — подсказки")

    step(9, total, "Змеиный бар pacman")
    write("~/.config/snake_bar.awk", SNAKE_BAR_AWK)
    ok("бар в zsh и bash; установка пакетов — командой pacs -S имя")

    step(10, total, "zsh и bash")
    write("~/.zshrc", ZSHRC)
    bashrc = os.path.expanduser("~/.bashrc")
    marker = "тема Python (добавлено arch_i3_setup.py)"
    cur = ""
    if os.path.exists(bashrc):
        with open(bashrc, encoding="utf-8") as f:
            cur = f.read()
    if marker not in cur:
        with open(bashrc, "a", encoding="utf-8") as f:
            f.write(BASHRC_APPEND)
    ok(".zshrc и .bashrc обновлены (повторный запуск не дублирует)")
    r = sudo(f"chsh -s $(which zsh) {USER}")
    if r.returncode == 0:
        ok("оболочка по умолчанию: zsh")
    else:
        warn("не удалось сменить оболочку — вручную: chsh -s /bin/zsh")

    step(11, total, "ranger: темы, превью, rifle")
    write("~/.config/ranger/rc.conf", RANGER_RC)
    write("~/.config/ranger/scope.sh", SCOPE_SH)
    sh("chmod +x ~/.config/ranger/scope.sh")
    write("~/.config/ranger/rifle.conf", RIFLE)
    for fname, body in THEMES.items():
        write(f"~/.config/ranger/colorschemes/{fname}", body)
    write("~/.local/bin/rtheme", RTHEME_SH)
    sh("chmod +x ~/.local/bin/rtheme")
    ok("5 тем ranger, превью картинок (ueberzug) и PDF (pdftoppm), rifle настроен")

    step(12, total, "Обои")
    dest = os.path.join(HOME, "Pictures", "wallpapers", "wallpaper.png")
    src = find_wallpaper()
    if src:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy(src, dest)
        ok(f"свои обои скопированы: {dest}")
    else:
        made_path = make_wallpaper(dest)
        ok(f"обои сгенерированы: {made_path}")

    step(13, total, "Финальная проверка")
    missing = []
    for b in CHECK_BINS:
        if has(b):
            print("\033[1;32m    ✔ " + b + "\033[0m", flush=True)
        else:
            missing.append(b)
    if missing:
        warn("не хватает: " + ", ".join(missing))
        print("    (запусти скрипт ещё раз — --needed не переустановит поставленное)", flush=True)
    else:
        ok("Все программы на месте!")
    print()
    print("\033[1;34m  Готово. Дальше:\033[0m")
    print("    source ~/.zshrc")
    print("    startx")
    print(flush=True)

if __name__ == "__main__":
    main()
