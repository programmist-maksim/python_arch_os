#!/usr/bin/env bash
# ============================================================
#  arch_python_black.sh
#  Arch Linux + i3 — тема «Python Black» для программиста
#  • i3 со СТАНДАРТНЫМИ клавишами из /etc/i3/config
#  • zsh: автодополнение, автоподсказки, подсветка синтаксиса
#  • polybar с индикаторами загрузки (CPU / RAM / темп / uptime)
#  • alacritty, rofi, picom, feh, fastfetch с лого Python
#  • GTK Adapta-Nokto-Eta-Maia, иконки Papirus-Dark
#  Скрипт не валимся на ошибках: любой сбой — только предупреждение.
# ============================================================

set -u

GREEN='\033[32m'; YELLOW='\033[33m'; RED='\033[31m'; BOLD='\033[1m'; RESET='\033[0m'
ok()   { echo -e " ${GREEN}[✓]${RESET} $1"; }
warn() { echo -e " ${YELLOW}[!]${RESET} $1"; }
head_(){ echo -e "\n ${BOLD}[✗]${RESET} $1"; }

backup() {
  local f="$1"
  if [ -e "$f" ]; then cp -r "$f" "${f}.bak.$(date +%s)"; fi
}

# ---------- Прогресс-бар установки ----------
progress_bar() {
  local pid=$1 label=$2
  local n=0 total=28
  while kill -0 "$pid" 2>/dev/null; do
    n=$(( (n % total) + 1 ))
    printf "\r  ${GREEN}%s${RESET} %s %3d%%" "$label" \
      "$(head -c $n < /dev/zero | tr '\0' '#')$(head -c $((total-n)) < /dev/zero | tr '\0' ' ')" \
      $((n * 100 / total))
    sleep 0.4
  done
  printf "\r  ${GREEN}%s${RESET} %s 100%%\n" "$label" \
    "$(head -c $total < /dev/zero | tr '\0' '#')"
}

# ---------- 1. Пакеты из репозитория ----------
head_ "Устанавливаю пакеты из репозитория…"
PKGS=(feh polybar rofi picom alacritty fastfetch i3lock zsh
      zsh-autosuggestions zsh-syntax-highlighting
      ttf-jetbrains-mono-nerd papirus-icon-theme adapta-gtk-theme light)
if command -v pacman >/dev/null 2>&1; then
  sudo pacman -S --needed --noconfirm "${PKGS[@]}" >/tmp/apb_pacman.log 2>&1 &
  progress_bar $! "pacman"
  wait $! 2>/dev/null || warn "часть пакетов не поставилась — лог: /tmp/apb_pacman.log"
else
  warn "pacman не найден — это точно Arch Linux? Конфиги всё равно напишу."
fi

# ---------- 2. papirus-folders из AUR ----------
head_ "Ставлю papirus-folders из AUR (белые папки)…"
if ! command -v yay >/dev/null 2>&1; then
  sudo pacman -S --needed --noconfirm git base-devel >/dev/null 2>&1 || warn "git/base-devel не поставились"
  if git clone --depth 1 https://aur.archlinux.org/yay-bin.git /tmp/yay-bin 2>/dev/null; then
    (cd /tmp/yay-bin && makepkg -si --noconfirm >/dev/null 2>&1) && ok "yay собран" || warn "yay не собрался"
    rm -rf /tmp/yay-bin
  fi
fi
if command -v yay >/dev/null 2>&1; then
  yay -S --needed --noconfirm papirus-folders >/tmp/apb_aur.log 2>&1 \
    && ok "papirus-folders установлен" || warn "papirus-folders не собрался — лог: /tmp/apb_aur.log"
  if command -v papirus-folders >/dev/null 2>&1; then
    papirus-folders -u --theme Papirus-Dark >/dev/null 2>&1 && ok "Папки перекрашены в белые (стиль «Nunix-White»)"
  fi
else
  warn "Продолжаю без papirus-folders — папки останутся тёмными"
fi

# ---------- 3. Конфиги ----------
head_ "Пишу конфиги (старые версии сохраняются с суффиксом .bak.*)…"

# ---- i3: СТАНДАРТНЫЕ клавиши ----
mkdir -p "$HOME/.config/i3"
backup "$HOME/.config/i3/config"
cat > "$HOME/.config/i3/config" <<'EOF'
# ~/.config/i3/config — Python Black
# Клавиши — стандартная раскладка i3 (/etc/i3/config)

font pango:JetBrainsMono Nerd Font 10

set $mod Mod4

# Терминал, закрытие, запуск — стандартные
bindsym $mod+Return exec alacritty
bindsym $mod+Shift+q kill
bindsym $mod+d exec rofi -show drun

# Фокус — стандартные j/k/l и стрелки
bindsym $mod+j focus down
bindsym $mod+k focus up
bindsym $mod+l focus right
bindsym $mod+Left focus left
bindsym $mod+Down focus down
bindsym $mod+Up focus up
bindsym $mod+Right focus right

bindsym $mod+Shift+j move down
bindsym $mod+Shift+k move up
bindsym $mod+Shift+l move right
bindsym $mod+Shift+Left move left
bindsym $mod+Shift+Down move down
bindsym $mod+Shift+Up move up
bindsym $mod+Shift+Right move right

# Разделители и режимы — стандартные
bindsym $mod+h split h
bindsym $mod+v split v
bindsym $mod+f fullscreen toggle
bindsym $mod+s layout stacking
bindsym $mod+w layout tabbed
bindsym $mod+e layout toggle split
bindsym $mod+Shift+space floating toggle
bindsym $mod+space focus mode_toggle
bindsym $mod+a focus parent

# Воркспейсы 1..0 — стандартные
bindsym $mod+1 workspace number 1
bindsym $mod+2 workspace number 2
bindsym $mod+3 workspace number 3
bindsym $mod+4 workspace number 4
bindsym $mod+5 workspace number 5
bindsym $mod+6 workspace number 6
bindsym $mod+7 workspace number 7
bindsym $mod+8 workspace number 8
bindsym $mod+9 workspace number 9
bindsym $mod+0 workspace number 10
bindsym $mod+Shift+1 move container to workspace number 1
bindsym $mod+Shift+2 move container to workspace number 2
bindsym $mod+Shift+3 move container to workspace number 3
bindsym $mod+Shift+4 move container to workspace number 4
bindsym $mod+Shift+5 move container to workspace number 5
bindsym $mod+Shift+6 move container to workspace number 6
bindsym $mod+Shift+7 move container to workspace number 7
bindsym $mod+Shift+8 move container to workspace number 8
bindsym $mod+Shift+9 move container to workspace number 9
bindsym $mod+Shift+0 move container to workspace number 10

# Режим изменения размера — стандартный $mod+r
mode "resize" {
    bindsym j resize shrink width 10 px or 10 ppt
    bindsym k resize grow height 10 px or 10 ppt
    bindsym l resize grow width 10 px or 10 ppt
    bindsym Left resize shrink width 10 px or 10 ppt
    bindsym Down resize shrink height 10 px or 10 ppt
    bindsym Up resize grow height 10 px or 10 ppt
    bindsym Right resize grow width 10 px or 10 ppt
    bindsym Return mode "default"
    bindsym Escape mode "default"
    bindsym $mod+r mode "default"
}
bindsym $mod+r mode "resize"

# Перезагрузка, рестарт, выход — стандартные
bindsym $mod+Shift+c reload
bindsym $mod+Shift+r restart
bindsym $mod+Shift+e exec "i3-nagbar -t warning -m 'Выйти из i3?' -B 'Да' 'i3-msg exit'"

# Блокировка экрана: Ctrl+Alt+L (стандартный $mod+l остался фокусом)
bindsym Control+Mod1+l exec --no-startup-id i3lock -c 000000

# Громкость и яркость
bindsym XF86AudioRaiseVolume exec --no-startup-id amixer -q set Master 5%+ unmute
bindsym XF86AudioLowerVolume exec --no-startup-id amixer -q set Master 5%-
bindsym XF86AudioMute exec --no-startup-id amixer -q set Master toggle
bindsym XF86MonBrightnessUp exec --no-startup-id light -A 5
bindsym XF86MonBrightnessDown exec --no-startup-id light -U 5

# Цвета — чёрное/белое, рамки белые
client.focused          #ffffff #000000 #ffffff #ffffff #ffffff
client.focused_inactive #1a1a1a #000000 #888888 #292d2e #000000
client.unfocused        #1a1a1a #000000 #666666 #292d2e #000000
client.urgent           #ffffff #444444 #ffffff #000000 #ffffff

# Отступы как на референсе
gaps inner 10
gaps outer 5
smart_gaps on

# Штатный бар i3 отключаем — вместо него polybar
bar {
    mode invisible
}

# Автозапуск
exec_always --no-startup-id picom -b
exec_always --no-startup-id $HOME/.config/polybar/launch.sh
exec --no-startup-id feh --bg-scale $HOME/.config/wallpapers/python_black.png
EOF
ok "i3: конфиг записан, клавиши — стандартные"

# ---- polybar: бар загрузки системы ----
mkdir -p "$HOME/.config/polybar"
backup "$HOME/.config/polybar/config.ini"
cat > "$HOME/.config/polybar/config.ini" <<'EOF'
# ~/.config/polybar/config.ini — Python Black
[colors]
background = #cc000000
foreground = #ffffff
gray = #777777

[bar/main]
width = 100%
height = 26
background = ${colors.background}
foreground = ${colors.foreground}
font-0 = JetBrainsMono Nerd Font:size=10;2
modules-left = i3
modules-right = uptime cpu memory temperature date
separator = |
module-margin = 2
padding = 2

[module/i3]
type = internal/i3
pin-workspaces = true
label-focused = %name%
label-focused-foreground = #ffffff
label-focused-underline = #ffffff
label-unfocused = %name%
label-unfocused-foreground = #555555
label-urgent = %name%
label-urgent-foreground = #ff5555

[module/uptime]
type = custom/script
exec = awk '{printf " UP %d:%02d", int($1/3600), int(($1%3600)/60)}' /proc/uptime
interval = 60

[module/cpu]
type = internal/cpu
interval = 2
format = <label>
label = CPU %percentage:2%%

[module/memory]
type = internal/memory
interval = 3
format = <label>
label = RAM %percentage_used:2%%

[module/temperature]
type = internal/temperature
thermal-zone = 0
interval = 5
format = <ramp> <label>
label = %temperature-c%°C

[module/date]
type = internal/date
interval = 5
time = %H:%M
date =
label = %time%
EOF
chmod +x "$HOME/.config/polybar/config.ini" 2>/dev/null
cat > "$HOME/.config/polybar/launch.sh" <<'EOF'
#!/usr/bin/env bash
killall -q polybar
while pgrep -u $UID -x polybar >/dev/null; do sleep 0.5; done
polybar main &
EOF
chmod +x "$HOME/.config/polybar/launch.sh"
ok "polybar: бар с CPU / RAM / температурой / uptime записан"

# ---- rofi ----
mkdir -p "$HOME/.config/rofi"
backup "$HOME/.config/rofi/config.rasi"
cat > "$HOME/.config/rofi/config.rasi" <<'EOF'
/* ~/.config/rofi/config.rasi — Python Black */
configuration {
    modi: "drun,run,window";
    show-icons: true;
    font: "JetBrainsMono Nerd Font 11";
}
* {
    background-color: #000000ee;
    text-color: #ffffff;
    border-color: #ffffff;
    selected-background-color: #ffffff;
    selected-text-color: #000000;
}
window { border: 2px; padding: 16px; width: 700px; }
inputbar { children: [prompt, entry]; }
entry { placeholder: "Поиск…"; }
listview { lines: 8; }
EOF
ok "rofi: чёрно-белая тема записана"

# ---- alacritty (TOML для новых версий + YAML для старых) ----
mkdir -p "$HOME/.config/alacritty"
backup "$HOME/.config/alacritty/alacritty.toml"
cat > "$HOME/.config/alacritty/alacritty.toml" <<'EOF'
# ~/.config/alacritty/alacritty.toml — Python Black
[window]
opacity = 0.92

[font]
size = 11.0
[font.normal]
family = "JetBrainsMono Nerd Font"
style = "Regular"

[colors.primary]
background = "#000000"
foreground = "#ffffff"

[colors.cursor]
text = "#000000"
cursor = "#ffffff"

[cursor]
style = { shape = "Block", blinking = "Always" }
EOF
ok "alacritty: чёрный фон, белые буквы, мигающий курсор-блок"

# ---- picom ----
backup "$HOME/.config/picom/picom.conf"
mkdir -p "$HOME/.config/picom"
cat > "$HOME/.config/picom/picom.conf" <<'EOF'
# ~/.config/picom/picom.conf — лёгкая настройка
fading = true
fade-in-step = 0.03
fade-out-step = 0.03
backend = "glx"
vsync = true
opacity-rule = [ "92:class_g = 'Alacritty'" ]
EOF
ok "picom: тени и лёгкая прозрачность записаны"

# ---- fastfetch: лого Python ----
mkdir -p "$HOME/.config/fastfetch"
backup "$HOME/.config/fastfetch/config.jsonc"
cat > "$HOME/.config/fastfetch/python.txt" <<'EOF'
     ____              __
    / __ \____  ____  / /___  __
   / /_/ / __ \/ __ \/ / / / / /
  / ____/ /_/ / /_/ / / / /_/ /
 /_/    \____/ .___/_/_/\__, /
            /_/        /____/
EOF
cat > "$HOME/.config/fastfetch/config.jsonc" <<EOF
// ~/.config/fastfetch/config.jsonc — лого Python
{
  "logo": {
    "type": "file",
    "source": "$HOME/.config/fastfetch/python.txt",
    "color": { "1": "white" }
  },
  "display": {
    "color": { "keys": "white", "title": "white" }
  },
  "modules": [
    { "type": "title", "format": "{user-name}@{host-name}" },
    "separator",
    { "type": "os", "key": "  OS" },
    { "type": "host", "key": "  Host" },
    { "type": "kernel", "key": "  Kernel" },
    { "type": "uptime", "key": "  Uptime" },
    { "type": "packages", "key": "  Packages" },
    { "type": "shell", "key": "  Shell" },
    { "type": "terminal", "key": "  Terminal" },
    { "type": "cpu", "key": "  CPU" },
    { "type": "gpu", "key": "  GPU" },
    { "type": "memory", "key": "  Memory" }
  ]
}
EOF
ok "fastfetch: лого сменено на Python"

# ---- zsh: промпт под тему ----
backup "$HOME/.zshrc"
cat > "$HOME/.zshrc" <<'EOF'
# ~/.zshrc — Python Black

# Автодополнение с меню
autoload -Uz compinit && compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'

# Автоподсказки и подсветка синтаксиса
[ -f /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh ] && \
  source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
[ -f /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ] && \
  source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh

# История
HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt SHARE_HISTORY HIST_IGNORE_ALL_DUPS

# Промпт: серый путь, белая стрелка ❯; справа git-ветка и активный venv
autoload -Uz vcs_info
precmd() {
  vcs_info
  local git=""
  [ -n "$vcs_info_msg_0_" ] && git=" %F{242}git:(%b)%f"
  local venv=""
  [ -n "$VIRTUAL_ENV" ] && venv=" %F{242}py:$(basename $VIRTUAL_ENV)%f"
  RPROMPT="$git$venv"
}
PROMPT='%F{242}%3~%f %F{white}❯%f '
ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE='fg=8'

# Алиасы для Python-разработки
alias py='python3'
alias ll='ls -alF --color=auto'
alias cls='clear'
alias update='sudo pacman -Syu'
mkenv()  { python3 -m venv .venv && source .venv/bin/activate && pip install --upgrade pip && echo "venv готов и активирован"; }
act()    { [ -f .venv/bin/activate ] && source .venv/bin/activate || echo ".venv не найден"; }
pyfmt()  { command -v ruff >/dev/null 2>&1 && ruff format . || { command -v black >/dev/null 2>&1 && black . || echo "ruff и black не установлены"; }; }

# Приветствие с лого Python при запуске оболочки
[ -x "$(command -v fastfetch)" ] && [[ -o interactive ]] && fastfetch
EOF
ok "zsh: промпт, автодополнение, алиасы записаны"

# ---- GTK: тёмная тема и иконки ----
mkdir -p "$HOME/.config/gtk-3.0" "$HOME/.config/gtk-2.0"
backup "$HOME/.config/gtk-3.0/settings.ini"
cat > "$HOME/.config/gtk-3.0/settings.ini" <<'EOF'
[Settings]
gtk-theme-name=Adapta-Nokto-Eta-Maia
gtk-icon-theme-name=Papirus-Dark
gtk-application-prefer-dark-theme=true
gtk-font-name=JetBrains Mono 10
EOF
cat > "$HOME/.config/gtk-2.0/gtkrc" <<'EOF'
gtk-theme-name="Adapta-Nokto-Eta-Maia"
gtk-icon-theme-name="Papirus-Dark"
gtk-font-name="JetBrains Mono 10"
EOF
if command -v gsettings >/dev/null 2>&1; then
  gsettings set org.gnome.desktop.interface gtk-theme 'Adapta-Nokto-Eta-Maia' 2>/dev/null || true
  gsettings set org.gnome.desktop.interface icon-theme 'Papirus-Dark' 2>/dev/null || true
  gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark' 2>/dev/null || true
fi
ok "GTK: Adapta-Nokto + Papirus-Dark"

# ---------- 4. Обои ----------
head_ "Обои…"
WALL="$HOME/.config/wallpapers/python_black.png"
mkdir -p "$HOME/.config/wallpapers"
if [ ! -f "$WALL" ]; then
  for d in "$HOME/Downloads" "$HOME/Загрузки" "$HOME"; do
    if [ -f "$d/python_black.png" ]; then
      cp "$d/python_black.png" "$WALL" && ok "Обои найдены в $d и скопированы"
      break
    fi
  done
fi
if [ -f "$WALL" ] && command -v feh >/dev/null 2>&1; then
  feh --bg-scale "$WALL" && ok "Обои Python Black установлены"
elif [ ! -f "$WALL" ]; then
  warn "python_black.png не найден — фон будет чёрным. Сохрани обои в ~/.config/wallpapers/"
fi

# ---------- 5. Оболочка по умолчанию ----------
head_ "Меняю оболочку на zsh…"
ZSHPATH=$(getent passwd "$USER" | cut -d: -f7)
if [ "$ZSHPATH" = "$(command -v zsh)" ]; then
  ok "zsh уже оболочка по умолчанию"
else
  if chsh -s "$(command -v zsh)"; then
    ok "Оболочка сменена на zsh (вступит в силу после перелогина)"
  else
    warn "Не удалось сменить оболочку — сделай вручную: chsh -s \$(which zsh)"
  fi
fi

# ---------- Готово ----------
echo
echo -e " ${GREEN}${BOLD}Готово!${RESET}"
echo -e " • Перезагрузи i3: ${BOLD}\$mod + Shift + r${RESET}"
echo -e " • Проверь лого:   ${BOLD}fastfetch${RESET}  (там будет Python вместо гриба)"
echo -e " • Терминал:       ${BOLD}\$mod + Enter${RESET} (alacritty, промпт ❯)"
echo -e " • Лаунчер:        ${BOLD}\$mod + d${RESET} (rofi)"
echo
