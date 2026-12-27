#!/usr/bin/env bash
# set-audio-sof-essx8336.sh
# Выставляет правильные уровни alsamixer для карты sof-essx8336 (кодек ES8336)
# и сохраняет их через alsactl store.
#
# Запуск вручную:   sudo ./set-audio-sof-essx8336.sh
# Установка в авто: sudo ./set-audio-sof-essx8336.sh --install
#
# Идея: трогаем только то, что реально влияет на звук.
# Остальные регуляторы (ALC, S/PDIF, Notch, Mux и т.п.) не переключаем.

set -u

LOG() { printf '[audio-setup] %s\n' "$*"; }

# --- 1. Находим карту -------------------------------------------------------
CARD=""
for idfile in /proc/asound/card*/id; do
    if grep -qiE 'essx8336|8336' "$idfile" 2>/dev/null; then
        CARD="$(basename "$(dirname "$idfile")")"
        break
    fi
done

if [ -z "$CARD" ]; then
    LOG "Карта с чипом ES8336 не найдена в /proc/asound — выходим."
    exit 1
fi
LOG "Найдена карта: $CARD"

# --- 2. Выставляем уровни ----------------------------------------------------
# Каждая команда терпит неудачу молча: имена регуляторов немного
# отличаются между версиями ядра/SOF, важен только общий результат.

# Главный выходной регулятор: 98 -> 100
amixer -c "$CARD" sset 'DAC' 100 unmute >/dev/null 2>&1 || true

# Выход на наушники
amixer -c "$CARD" sset 'Headphone' 100 unmute >/dev/null 2>&1 || true

# Встроенный динамик: громкость 100, но НЕ включаем, пока звучат наушники.
# Отдельным шагом включаем только если наушники не воткнуты:
if amixer -c "$CARD" sget 'Headphone' 2>/dev/null | grep -q '\[on\]'; then
    amixer -c "$CARD" sset 'Speaker' playback 100 mute >/dev/null 2>&1 || true
    LOG "Наушники активны — динамик заглушен."
else
    amixer -c "$CARD" sset 'Speaker' playback 100 unmute >/dev/null 2>&1 || true
    LOG "Наушников нет — динамик включён."
fi

# Выходные PGA (усилители тракта DAC)
for ctl in 'PGA1.0 1 PGA' 'PGA2.0 2 PGA'; do
    amixer -c "$CARD" sset "$ctl" 100 >/dev/null 2>&1 || true
done

# Усиление выхода наушников: 0 дБ (штатное значение, не трогаем без нужды)
amixer -c "$CARD" sset 'Headphone 1dB gain' 0 >/dev/null 2>&1 || true

# --- 3. Сохраняем состояние ---------------------------------------------------
if command -v alsactl >/dev/null 2>&1; then
    alsactl store "$CARD" 2>/dev/null || alsactl store >/dev/null 2>&1
    LOG "Состояние сохранено: alsactl store ($CARD)."
else
    LOG "alsactl не найден — состояние не сохранено."
fi

LOG "Готово. Проверка: speaker-test -c2 -twav"

# --- 4. Установка автозапуска (--install) ------------------------------------
if [ "${1:-}" = "--install" ]; then
    TARGET="/usr/local/bin/set-audio-sof-essx8336.sh"
    install -m 0755 "$0" "$TARGET"
    LOG "Скрипт скопирован в $TARGET"

    UNIT="/etc/systemd/system/audio-sof-essx8336.service"
    cat > "$UNIT" <<EOF
[Unit]
Description=Restore mixer levels for sof-essx8336 (ES8336)
After=sound.target
Wants=sound.target

[Service]
Type=oneshot
ExecStart=$TARGET
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

    systemctl daemon-reload
    systemctl enable audio-sof-essx8336.service
    LOG "Сервис установлен и включён: audio-sof-essx8336.service"
    LOG "Проверить: systemctl status audio-sof-essx8336.service"
fi
