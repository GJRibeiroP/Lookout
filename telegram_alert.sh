#!/bin/bash
# Script executado pelo MotionEye (Run A Command) ao detectar movimento real.

TOKEN="SEU_BOT_TOKEN_AQUI"
CHAT_ID="SEU_CHAT_ID_AQUI"
CAM_DIR="/var/lib/motioneye"
STATE_DIR="/etc/motioneye/bot_state"

mkdir -p "$STATE_DIR"

# 1. Verifica se está em Modo Em Casa (desarmado)
if [ -f "$STATE_DIR/disarmed" ]; then
    exit 0
fi

# 2. Verifica se está silenciado temporariamente
if [ -f "$STATE_DIR/mute_until" ]; then
    MUTE_UNTIL=$(cat "$STATE_DIR/mute_until")
    NOW=$(date +%s)
    if [ "$NOW" -lt "$MUTE_UNTIL" ]; then
        exit 0
    else
        rm -f "$STATE_DIR/mute_until"
    fi
fi

# 3. Registra o horário local no log diário
export TZ="America/Sao_Paulo"
DATE_STR=$(date +"%Y-%m-%d")
TIME_STR=$(date +"%H:%M:%S")
echo "$TIME_STR" >> "$STATE_DIR/events_${DATE_STR}.log"

# 4. Localiza a foto mais recente capturada pelo evento
LATEST_IMG=$(find "$CAM_DIR" -type f -name "*.jpg" -printf "%T@ %p\n" 2>/dev/null | sort -n | tail -n 1 | cut -d' ' -f2-)

KEYBOARD='{"inline_keyboard":[[{"text":"💡📸 Flash (Luz + Foto)","callback_data":"flash"}],[{"text":"💡 Ligar Luz","callback_data":"light_on"},{"text":"🌑 Apagar Luz","callback_data":"light_off"}],[{"text":"📸 Foto agora","callback_data":"snap"},{"text":"🔕 Pausar 15 min","callback_data":"mute15"}],[{"text":"🏠 Modo Em Casa","callback_data":"disarm"}]]}'

if [ -n "$LATEST_IMG" ] && [ -f "$LATEST_IMG" ]; then
    curl -s -X POST "https://api.telegram.org/bot${TOKEN}/sendPhoto" \
        -F "chat_id=${CHAT_ID}" \
        -F "photo=@${LATEST_IMG}" \
        -F "caption=🚨 Movimento detectado às ${TIME_STR}" \
        -F "reply_markup=${KEYBOARD}" >/dev/null
else
    curl -s -X POST "https://api.telegram.org/bot${TOKEN}/sendMessage" \
        -d "chat_id=${CHAT_ID}" \
        -d "text=🚨 Movimento detectado às ${TIME_STR}" \
        -d "reply_markup=${KEYBOARD}" >/dev/null
fi
