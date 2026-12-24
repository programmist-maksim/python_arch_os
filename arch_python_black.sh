#!/usr/bin/env bash
# ============================================================
#  ARCH · PYTHON BLACK THEME
#  Чёрно-белая минималистичная тема «Everything Black»
#  с обоями и лого в стиле Python — для Arch Linux + i3
#
#  Запуск:  chmod +x arch_python_black.sh && ./arch_python_black.sh
# ============================================================
set -euo pipefail

C='\e[36m'; G='\e[32m'; N='\e[0m'
info()  { echo -e "${C}[*]${N} $1"; }
ok()    { echo -e "${G}[✓]${N} $1"; }

if [ "$EUID" -eq 0 ]; then
    echo "Запусти от обычного пользователя — sudo скрипт попросит сам."
    exit 1
fi

# ------------------------------------------------------------
# 1. Пакеты
# ------------------------------------------------------------
info "Устанавливаю пакеты…"
sudo pacman -S --needed --noconfirm \
    feh polybar rofi picom alacritty fastfetch \
    adapta-gtk-theme papirus-icon-theme papirus-folders \
    ttf-dejavu
ok "Пакеты на месте"

# ------------------------------------------------------------
# 2. Каталоги и обои
# ------------------------------------------------------------
mkdir -p ~/.config/wallpapers ~/.config/i3 ~/.config/polybar \
         ~/.config/rofi ~/.config/alacritty ~/.config/fastfetch

WALL="$HOME/.config/wallpapers/python_black.png"
if [ -f "$WALL" ]; then
    ok "Обои найдены: $WALL"
else
    info "Сохрани картинку из чата как $WALL — без неё будет просто чёрный фон."
    feh --bg-color '#000000' >/dev/null 2>&1 || true
fi

# ------------------------------------------------------------
# 3. i3 — конфиг в стиле «всё чёрное»
# ------------------------------------------------------------
cat > ~/.config/i3/config <<'I3EOF'
# ============================================================
#  i3 · PYTHON BLACK THEME
# ============================================================
set $mod  Mod4
set $alt  Mod1

font pango:DejaVu Sans Mono 10

# --- цвета: чёрный фон, белые рамки, тонкий серый фокус ---
set $bg       #000000
set $inact    #111111
set $focused  #ffffff
set $text     #ffffff

# --- режим клавиш ---
mode "resize" {
    bindsym h resize shrink width 4 px or 4 ppt
    bindsym j resize grow height 4 px or 4 ppt
    bindsym k resize shrink height 4 px or 4 ppt
    bindsym l resize grow width 4 px or 4 ppt
    bindsym Return mode "default"
    bindsym Escape mode "default"
}

# --- окна: тонкие белые рамки, чёрные цвета ---
default_border pixel 2
default_floating_border pixel 2
for_window [class="^.*"] border pixel 2

client.focused          #ffffff #000000 #ffffff #ffffff #ffffff
client.focused_inactive #333333 #111111 #ffffff #333333 #333333
client.unfocused        #222222 #000000 #888888 #222222 #222222
client.urgent           #ffffff #ffffff #000000 #ffffff #ffffff

# --- стиль ---
gaps inner 14
gaps outer 4
smart_borders on
for_window [class="^Rofi$"] floating enable
for_window [class="Pavucontrol"] floating enable

# --- автозапуск ---
exec_always --no-startup-id feh --bg-fill ~/.config/wallpapers/python_black.png
exec_always --no-startup-id picom -b --config ~/.config/picom/picom.conf
exec_always --no-startup-id ~/.config/polybar/launch.sh
exec --no-startup-id alacritty

# --- запуски ---
bindsym $mod+Return  exec alacritty
bindsym $mod+d       exec rofi -show drun
bindsym $mod+e       exec ranger
bindsym $mod+v       exec alacritty -e vim
bindsym $mod+b       exec feh --bg-fill ~/.config/wallpapers/python_black.png

bindsym $mod+Shift+q   kill
bindsym $mod+Shift+c   reload
bindsym $mod+Shift+r   restart
bindsym $mod+Shift+e   exec "i3-nagbar -t warning -m 'Выйти из i3?' -B 'Да' 'i3-msg exit'"
bindsym $mod+r         mode "resize"

bindsym $mod+h focus left
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right
bindsym $mod+Shift+h move left
bindsym $mod+Shift+j move down
bindsym $mod+Shift+k move up
bindsym $mod+Shift+l move right
bindsym $mod+f fullscreen toggle
bindsym $mod+space   floating toggle

workspace_layout default
I3EOF

mkdir -p ~/.config/picom
cat > ~/.config/picom/picom.conf <<'PICOMEOF'
backend = "xrender";
inactive-opacity = 1.0;
active-opacity = 1.0;
frame-opacity = 1.0;
opacity-rule = [
  "100:class_g = 'Alacritty'",
  "100:class_g = 'Rofi'"
];
shadow = false;
PICOMEOF

# скрипт запуска polybar: если не запущена — стартуем
cat > ~/.config/polybar/launch.sh <<'LAUNCHEOF'
#!/usr/bin/env bash
pkill -q polybar
while pgrep -u "$USER" -x polybar >/dev/null; do sleep 0.2; done
polybar -q main &
LAUNCHEOF
chmod +x ~/.config/polybar/launch.sh
ok "Конфиг i3 готов"

# ------------------------------------------------------------
# 4. Polybar — тонкая чёрная полоса, как на скриншоте
# ------------------------------------------------------------
cat > ~/.config/polybar/config.ini <<'PBEOF'
[bar/main]
width        = 100%
height       = 34
background   = #000000
foreground   = #ffffff
font-0       = DejaVu Sans Mono:size=10;2
padding-left = 2
padding-right= 2
module-margin= 2
modules-left   = i3
modules-center = clock
modules-right  = cpu memory temp

[module/i3]
type = internal/i3
format = <label-state>
label-focused = %index% · %name%
label-focused-foreground = #ffffff
label-unfocused = %index% · %name%
label-unfocused-foreground = #555555

[module/clock]
type = internal/date
interval = 1
time = %H:%M
date = %a %d %b
date-foreground = #ffffff
time-foreground = #ffffff
format = <label>
label = %date%  %time%

[module/cpu]
type = internal/cpu
interval = 2
format = CPU <label>
label = %percentage:2%%

[module/memory]
type = internal/memory
interval = 2
format = MEM <label>
label = %percentage_used%%

[module/temp]
type = internal/temperature
thermal-zone = 0
interval = 3
base-temperature = 30
warn-temperature = 80
format = <label>
label = %temperature-c%°
PBEOF
ok "Polybar настроена"

# ------------------------------------------------------------
# 5. Rofi — чёрный лончер
# ------------------------------------------------------------
cat > ~/.config/rofi/config.rasi <<'ROFIEOF'
configuration {
    modi: "drun,run,window";
    show-icons: true;
    font: "DejaVu Sans Mono 12";
    display-drun: "Apps";
    display-run: "Run";
}
* {
    background-color: #000000;
    foreground-color: #ffffff;
    text-color: #ffffff;
    border-color: #ffffff;
}
window  { border: 2px; padding: 20px; width: 640px; }
inputbar { padding: 10px; }
listview { lines: 8; padding: 6px; }
element selected { background-color: #ffffff; text-color: #000000; }
ROFIEOF
ok "Rofi в чёрном"

# ------------------------------------------------------------
# 6. Alacritty — чёрный терминал
# ------------------------------------------------------------
cat > ~/.config/alacritty/alacritty.toml <<'ALAEOF'
[window]
opacity = 0.92
padding = { x = 10, y = 10 }

[colors]
[colors.primary]
background = "#000000"
foreground = "#ffffff"

[colors.cursor]
text = "#000000"
cursor = "#ffffff"

[colors.selection]
text = "#000000"
background = "#ffffff"

[colors.normal]
black   = "#000000"
red     = "#ff5555"
green   = "#a6e22e"
yellow  = "#f1fa8c"
blue    = "#66d9ef"
magenta = "#ae81ff"
cyan    = "#66d9ef"
white   = "#f8f8f2"

[colors.bright]
black   = "#555555"
white   = "#ffffff"

[font]
size = 10.5

[font.normal]
family = "DejaVu Sans Mono"
ALAEOF
ok "Терминал перекрашен"

# ------------------------------------------------------------
# 7. fastfetch — лого Python вместо арчевого
# ------------------------------------------------------------
cat > ~/.config/fastfetch/config.jsonc <<'FFEOF'
{
  "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
  "logo": {
    "type": "builtin",
    "source": "python",
    "padding": { "top": 1, "right": 4 }
  },
  "display": {
    "color": { "keys": "white", "title": "white" },
    "separator": "  "
  },
  "modules": [
    "break",
    { "type": "title", "key": "OS", "format": "{pretty-name} {version-id}" },
    { "type": "kernel", "key": "Kernel" },
    { "type": "uptime", "key": "Uptime" },
    { "type": "shell", "key": "Shell" },
    { "type": "wm", "key": "WM" },
    { "type": "terminal", "key": "Terminal" },
    { "type": "cpu", "key": "CPU", "showPeCoreCount": true },
    { "type": "gpu", "key": "GPU" },
    { "type": "memory", "key": "Memory" },
    "break"
  ]
}
FFEOF
ok "Лого сменено на Python (fastfetch)"

# ------------------------------------------------------------
# 8. GTK-тема и иконки — чёрные окна, белые иконки папок
# ------------------------------------------------------------
mkdir -p ~/.config/gtk-3.0
cat > ~/.config/gtk-3.0/settings.ini <<'GTKEOF'
[Settings]
gtk-theme-name = Adapta-Nokto-Eta-Maia
gtk-icon-theme-name = Papirus-Dark
gtk-font-name = DejaVu Sans 10
gtk-application-prefer-dark-theme = true
GTKEOF
cat > ~/.gtkrc-2.0 <<'GTK2EOF'
gtk-theme-name = "Adapta-Nokto-Eta-Maia"
gtk-icon-theme-name = "Papirus-Dark"
gtk-font-name = "DejaVu Sans 10"
GTK2EOF

# белые иконки папок — как на скриншоте «Nunix-White»
papirus-folders -C --color white --theme Papirus-Dark >/dev/null 2>&1 || true
ok "GTK-тема и иконки: Adapta-Nokto + белые папки Papirus"

# ------------------------------------------------------------
# Финиш
# ------------------------------------------------------------
echo
ok "Тема установлена! Перезагрузи i3: $mod+Shift+r"
echo "   - обои: сохрани картинку из чата как ~/.config/wallpapers/python_black.png"
echo "   - если обоев нет — фон просто чёрный, всё равно по стилю"
echo "   - лого Python в терминале: fastfetch"
