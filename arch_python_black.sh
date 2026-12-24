#!/usr/bin/env bash
# ============================================================
#  arch_python_black.sh  —  тема «всё чёрное» для Arch + i3
#  Python edition: лого Python в fastfetch, обои Python,
#  чёрные окна, белые акценты. Запускать ОТ ОБЫЧНОГО ПОЛЬЗОВАТЕЛЯ.
# ============================================================

set -u

if [ "$(id -u)" -eq 0 ]; then
  echo "[!] Не запускай от root — pacman сам попросит sudo."
  exit 1
fi

say()  { echo "[*] $1"; }
ok()   { echo "[+] $1"; }
warn() { echo "[!] $1"; }

# ---------- Резервная копия конфига ----------
backup() {
  if [ -e "$1" ] || [ -L "$1" ]; then
    mv "$1" "$1.bak.$(date +%s)" && warn "Старый файл $1 сохранён рядом с .bak.*"
  fi
}

# ---------- 1. Пакеты из официальных репозиториев ----------
PKGS=(feh polybar rofi picom alacritty fastfetch adapta-gtk-theme papirus-icon-theme ttf-dejavu)

say "Проверяю sudo..."
sudo -v || { warn "Нужен пароль sudo, выходим."; exit 1; }

say "Устанавливаю пакеты из официальных репозиториев..."
sudo pacman -Sy --needed --noconfirm "${PKGS[@]}" \
  || warn "Часть пакетов не встала — продолжаю, основные конфиги всё равно напишу."

# ---------- 2. AUR: yay (если нет) и papirus-folders ----------
install_yay() {
  say "Собираю yay из AUR..."
  sudo pacman -S --needed --noconfirm base-devel git >/dev/null 2>&1 || true
  local tmp
  tmp="$(mktemp -d)"
  git clone --depth 1 https://aur.archlinux.org/yay-bin.git "$tmp/yay-bin" || return 1
  (cd "$tmp/yay-bin" && makepkg -si --noconfirm) || return 1
  rm -rf "$tmp"
  return 0
}

if ! command -v yay >/dev/null 2>&1; then
  install_yay && ok "yay установлен" || warn "yay не собрался — белые папки пропустим."
fi

if command -v papirus-folders >/dev/null 2>&1; then
  ok "papirus-folders уже установлен"
elif command -v yay >/dev/null 2>&1; then
  say "Ставлю papirus-folders из AUR..."
  yay -S --needed --noconfirm papirus-folders \
    && ok "papirus-folders установлен" \
    || warn "papirus-folders не собрался — папки останутся стандартными Papirus-Dark."
else
  warn "papirus-folders пропущен (нет yay)."
fi

# ---------- 3. Папки конфигов и бэкапы ----------
mkdir -p ~/.config/i3 ~/.config/polybar ~/.config/rofi \
         ~/.config/alacritty ~/.config/fastfetch ~/.config/picom \
         ~/.config/wallpapers ~/.config/gtk-3.0 ~/.config/gtk-2.0

backup ~/.config/i3/config
backup ~/.config/polybar/config.ini
backup ~/.config/rofi/config.rasi
backup ~/.config/alacritty/alacritty.toml
backup ~/.config/fastfetch/config.jsonc
backup ~/.config/picom/picom.conf
backup ~/.config/gtk-3.0/settings.ini
backup ~/.config/gtk-2.0/gtkrc

# ---------- 4. Обои: ищем python_black.png ----------
WALLPAPER=""
for p in \
  ~/.config/wallpapers/python_black.png \
  ~/Downloads/python_black.png \
  ~/Загрузки/python_black.png \
  ~/Downloads/Python.png \
  ~/Загрузки/Python.png ; do
  if [ -f "$p" ]; then WALLPAPER="$p"; break; fi
done

if [ -n "$WALLPAPER" ] && [ "$WALLPAPER" != "$HOME/.config/wallpapers/python_black.png" ]; then
  cp -f "$WALLPAPER" ~/.config/wallpapers/python_black.png
  WALLPAPER="$HOME/.config/wallpapers/python_black.png"
fi

cat > ~/.config/i3/set_wallpaper.sh <<'EOF'
#!/usr/bin/env bash
W="$HOME/.config/wallpapers/python_black.png"
if [ -f "$W" ]; then
  feh --bg-fill "$W"
else
  feh --bg-color "#000000" --no-fehbg
fi
EOF
chmod +x ~/.config/i3/set_wallpaper.sh

# ---------- 5. Конфиг i3 ----------
cat > ~/.config/i3/config <<'EOF'
set $mod Mod4
font pango:DejaVu Sans 9

gaps inner 12
gaps outer 4

default_border pixel 2
default_floating_border pixel 2

# Чёрный стиль: белая рамка у активного окна
client.focused          #ffffff #000000 #ffffff #ffffff #ffffff
client.focused_inactive #555555 #000000 #aaaaaa #555555
client.unfocused        #333333 #000000 #aaaaaa #333333
client.urgent           #ffff00 #000000 #ffff00 #ffff00

# i3bar скрыт — работает polybar
bar {
  mode invisible
}

bindsym $mod+Return exec alacritty
bindsym $mod+d exec rofi -show drun
bindsym $mod+Shift+q kill
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec "i3-nagbar -t warning -m 'Выйти из i3?' -B 'Да' 'i3-msg exit'"

bindsym $mod+h focus left
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right

bindsym $mod+a focus parent
bindsym $mod+v split toggle
bindsym $mod+f fullscreen toggle
bindsym $mod+Space floating toggle

bindsym $mod+1 workspace 1
bindsym $mod+2 workspace 2
bindsym $mod+3 workspace 3
bindsym $mod+4 workspace 4
bindsym $mod+5 workspace 5

# Автозапуск
exec_always --no-startup-id ~/.config/i3/set_wallpaper.sh
exec_always --no-startup-id picom -b
exec_always --no-startup-id ~/.config/polybar/launch.sh
EOF
ok "Конфиг i3 готов"

# ---------- 6. Polybar ----------
cat > ~/.config/polybar/launch.sh <<'EOF'
#!/usr/bin/env bash
killall -q polybar
while pgrep -u "$UID" -x polybar >/dev/null 2>&1; do sleep 0.2; done
polybar main 2>/dev/null &
EOF
chmod +x ~/.config/polybar/launch.sh

cat > ~/.config/polybar/config.ini <<'EOF'
[bar/main]
width = 100%
height = 24
background = #000000
foreground = #ffffff
font-0 = DejaVu Sans Mono:size=9;1
modules-left = i3
modules-center = date
modules-right = cpu memory temperature
padding-left = 2
padding-right = 2
module-margin = 2
line-size = 2
line-color = #ffffff

[module/i3]
type = internal/i3
pin-workspaces = true
label-focused = %index%
label-focused-background = #ffffff
label-focused-foreground = #000000
label-unfocused = %index%
label-unfocused-foreground = #ffffff
label-urgent = %index%
label-urgent-foreground = #ffff00

[module/date]
type = internal/date
interval = 30
date = %a %d %b
time = %H:%M
label = %date%  %time%

[module/cpu]
type = internal/cpu
interval = 2
label = CPU %percentage%%

[module/memory]
type = internal/memory
interval = 2
label = MEM %percentage_used%%

[module/temperature]
type = internal/temperature
thermal-zone = 0
interval = 5
label = %temperature-c%
EOF
ok "Polybar готов"

# ---------- 7. Rofi ----------
cat > ~/.config/rofi/config.rasi <<'EOF'
configuration {
  modi: "drun,run,window";
  show-icons: true;
}

* {
  background-color: rgba ( 0, 0, 0, 95 % );
  text-color: #ffffff;
  border-color: #ffffff;
}

window {
  border: 2px;
  padding: 8px;
}

inputbar {
  padding: 6px;
  border: 0px 0px 2px 0px;
}

element selected {
  background-color: #ffffff;
  text-color: #000000;
}
EOF
ok "Rofi готов"

# ---------- 8. Alacritty ----------
cat > ~/.config/alacritty/alacritty.toml <<'EOF'
[colors.primary]
background = "#000000"
foreground = "#ffffff"

[colors.normal]
black = "#000000"
white = "#ffffff"

[colors.bright]
black = "#555555"
white = "#ffffff"

[window]
opacity = 0.95

[font]
size = 11.0
EOF
ok "Alacritty готов"

# ---------- 9. Picom ----------
cat > ~/.config/picom/picom.conf <<'EOF'
backend = "xrender";
vsync = true;
EOF
ok "Picom готов"

# ---------- 10. fastfetch с лого Python ----------
cat > ~/.config/fastfetch/config.jsonc <<'EOF'
{
  "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
  "logo": {
    "type": "data",
    "source": "  ____        _   _\n |  _ \\ _   _| |_| |__\n | |_) | | | | __| '_ \\\n |  __/| |_| | |_| | | |\n |_|    \\__,_|\\__|_| |_|\n"
  },
  "display": {
    "color": {
      "keys": "white",
      "title": "white"
    },
    "separator": "  "
  },
  "modules": [
    "title",
    "separator",
    "os",
    "host",
    "kernel",
    "uptime",
    "packages",
    "shell",
    "terminal",
    "cpu",
    "gpu",
    "memory",
    "colors"
  ]
}
EOF
ok "fastfetch готов (лого Python)"

# ---------- 11. GTK: тёмная тема и белые папки ----------
cat > ~/.config/gtk-3.0/settings.ini <<'EOF'
[Settings]
gtk-theme-name=Adapta-Nokto-Eta-Maia
gtk-icon-theme-name=Papirus-Dark
gtk-font-name=DejaVu Sans 10
gtk-application-prefer-dark-theme=true
EOF

cat > ~/.config/gtk-2.0/gtkrc <<'EOF'
gtk-theme-name="Adapta-Nokto-Eta-Maia"
gtk-icon-theme-name="Papirus-Dark"
gtk-font-name="DejaVu Sans 10"
EOF

gsettings set org.gnome.desktop.interface gtk-theme "Adapta-Nokto-Eta-Maia" 2>/dev/null || true
gsettings set org.gnome.desktop.interface icon-theme "Papirus-Dark" 2>/dev/null || true
gsettings set org.gnome.desktop.interface color-scheme "prefer-dark" 2>/dev/null || true
ok "GTK-тема: Adapta-Nokto-Eta-Maia + Papirus-Dark"

# ---------- 12. Белые папки (если papirus-folders есть) ----------
if command -v papirus-folders >/dev/null 2>&1; then
  say "Перекрашиваю папки в белый..."
  papirus-folders -C papirus-white --theme Papirus-Dark \
    && ok "Папки перекрашены в белый" \
    || warn "Не удалось перекрасить папки — не критично."
fi

# ---------- 13. Итог ----------
echo ""
echo "=============================================="
ok "Готово! Всё чёрное + Python установлен."
echo "----------------------------------------------"
if [ -f ~/.config/wallpapers/python_black.png ]; then
  ok "Обои Python найдены и применятся."
else
  warn "Обои python_black.png не найдены — фон будет чисто чёрным."
  echo "    Положи картинку сюда: ~/.config/wallpapers/python_black.png"
fi
echo "----------------------------------------------"
echo "Перезапусти i3:  $mod + Shift + r"
echo "Терминал:        $mod + Return   (alacritty)"
echo "Лаунчер:         $mod + d        (rofi)"
echo "Проверка лого:   fastfetch"
echo "=============================================="
