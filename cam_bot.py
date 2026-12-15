#!/usr/bin/env python3
"""
MotionEye Telegram Sentinel - Bot de controle remoto, telemetria e automação de iluminação.
Zero dependências externas (utiliza apenas a biblioteca padrão do Python 3).
"""
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

# ================= CONFIGURAÇÕES =================
TOKEN = os.getenv("BOT_TOKEN", "SEU_BOT_TOKEN_AQUI")
ALLOWED_CHAT = int(os.getenv("ALLOWED_CHAT_ID", "123456789"))

CONFIG_DIR = os.getenv("MOTIONEYE_CONFIG_DIR", "/mnt/Storage/Apps/motioneye/config")
CAM_DIR = os.getenv("MOTIONEYE_MEDIA_DIR", "/mnt/Storage/Cameras")
CONTAINER_NAME = os.getenv("MOTIONEYE_CONTAINER", "motioneye")
STREAM_PORT = os.getenv("MOTIONEYE_STREAM_PORT", "8081")

# Webhooks IoT (Voice Monkey / Alexa / Home Assistant)
WEBHOOK_ON = os.getenv("WEBHOOK_LIGHT_ON", "https://api-v3.voicemonkey.io/trigger?token=SEU_TOKEN&device=luz-on")
WEBHOOK_OFF = os.getenv("WEBHOOK_LIGHT_OFF", "https://api-v3.voicemonkey.io/trigger?token=SEU_TOKEN&device=luz-off")

# Fuso horário (Padrão: Brasília UTC-3)
TZ_LOCAL = timezone(timedelta(hours=-3))
# =================================================

BASE_URL = f"https://api.telegram.org/bot{TOKEN}"
STATE_DIR = os.path.join(CONFIG_DIR, "bot_state")
os.makedirs(STATE_DIR, exist_ok=True)


def api_call(method: str, data: dict | None = None) -> dict:
    url = f"{BASE_URL}/{method}"
    payload = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=payload)
    try:
        with urllib.request.urlopen(req, timeout=35) as resp:
            return json.loads(resp.read().decode())
    except Exception:
        return {}


def send_message(text: str, reply_markup: dict | None = None) -> None:
    data = {"chat_id": ALLOWED_CHAT, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup)
    api_call("sendMessage", data)


def main_menu() -> dict:
    armed = not os.path.exists(os.path.join(STATE_DIR, "disarmed"))
    mode_btn = (
        {"text": "🏠 Modo Em Casa (Desarmar)", "callback_data": "disarm"}
        if armed
        else {"text": "🛡️ Fora de Casa (Armar)", "callback_data": "arm"}
    )
    return {
        "inline_keyboard": [
            [{"text": "💡📸 Flash (Luz + Foto)", "callback_data": "flash"}],
            [
                {"text": "💡 Ligar Luz", "callback_data": "light_on"},
                {"text": "🌑 Apagar Luz", "callback_data": "light_off"},
            ],
            [
                {"text": "📸 Tirar foto agora", "callback_data": "snap"},
                {"text": "🔕 Pausar 15 min", "callback_data": "mute15"},
            ],
            [mode_btn, {"text": "📊 Resumo do dia", "callback_data": "summary"}],
            [{"text": "📈 Status da Câmera & RAM", "callback_data": "status"}],
        ]
    }


def trigger_webhook(url: str) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status


def control_light(turn_on: bool) -> None:
    target_url = WEBHOOK_ON if turn_on else WEBHOOK_OFF
    try:
        status = trigger_webhook(target_url)
        if status < 300:
            estado = "💡 <b>Luz ligada!</b>" if turn_on else "🌑 <b>Luz apagada!</b>"
            send_message(estado, main_menu())
        else:
            send_message(f"⚠️ Erro HTTP {status} ao acionar o webhook.", main_menu())
    except Exception as e:
        send_message(f"⚠️ Falha ao conectar no webhook de iluminação: {e}", main_menu())


def take_snapshot(use_flash: bool = False) -> None:
    snap_path = "/tmp/live_snap.jpg"
    if os.path.exists(snap_path):
        os.remove(snap_path)

    try:
        if use_flash:
            trigger_webhook(WEBHOOK_ON)
            time.sleep(2.5)  # Aguarda a lâmpada acender e o sensor ajustar a exposição

        cmd = (
            f"docker exec {CONTAINER_NAME} ffmpeg -y -f mjpeg -i http://127.0.0.1:{STREAM_PORT} "
            f"-frames:v 1 -q:v 2 /tmp/snap.jpg >/dev/null 2>&1 && "
            f"docker cp {CONTAINER_NAME}:/tmp/snap.jpg {snap_path}"
        )
        subprocess.run(cmd, shell=True)
    finally:
        if use_flash:
            try:
                trigger_webhook(WEBHOOK_OFF)
            except Exception:
                pass

    now_str = datetime.now(TZ_LOCAL).strftime("%H:%M:%S")
    label = "💡📸 Foto com flash às" if use_flash else "📸 Foto ao vivo às"

    if os.path.exists(snap_path) and os.path.getsize(snap_path) > 1000:
        subprocess.run(
            [
                "curl", "-s", "-X", "POST", f"{BASE_URL}/sendPhoto",
                "-F", f"chat_id={ALLOWED_CHAT}",
                "-F", f"photo=@{snap_path}",
                "-F", f"caption={label} {now_str}",
                "-F", f"reply_markup={json.dumps(main_menu())}",
            ],
            stdout=subprocess.DEVNULL,
        )
        os.remove(snap_path)
    else:
        send_message(
            f"⚠️ Não consegui capturar o frame do stream na porta {STREAM_PORT}.",
            main_menu(),
        )


def get_camera_status() -> None:
    now_local = datetime.now(TZ_LOCAL)
    date_str = now_local.strftime("%Y-%m-%d")

    log_file = os.path.join(STATE_DIR, f"events_{date_str}.log")
    if os.path.exists(log_file):
        with open(log_file) as f:
            events = [line.strip() for line in f if line.strip()]
    else:
        events = []
    mov_hoje = len(events)
    ultimo_mov = events[-1] if events else "Nenhum hoje"

    fotos_hoje = subprocess.getoutput(
        f"find {CAM_DIR} -path '*{date_str}*' -name '*.jpg' -type f | wc -l"
    ).strip()
    fotos_total = subprocess.getoutput(
        f"find {CAM_DIR} -name '*.jpg' -type f | wc -l"
    ).strip()
    espaco_fotos = subprocess.getoutput(
        f"du -sh {CAM_DIR} 2>/dev/null | cut -f1"
    ).strip() or "0"

    docker_mem = subprocess.getoutput(
        f"docker stats {CONTAINER_NAME} --no-stream --format '{{{{.MemUsage}}}} ({{{{.MemPerc}}}})' 2>/dev/null"
    ).strip() or "N/D"

    meminfo = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":")
            meminfo[k] = int(v.strip().split()[0])
    total_gb = meminfo["MemTotal"] / 1024 / 1024
    used_gb = (meminfo["MemTotal"] - meminfo["MemAvailable"]) / 1024 / 1024
    ram_pct = (used_gb / total_gb) * 100

    armed = not os.path.exists(os.path.join(STATE_DIR, "disarmed"))
    mute_file = os.path.join(STATE_DIR, "mute_until")
    status_vig = "🛡️ Armado (Fora de Casa)" if armed else "🏠 Desarmado (Em Casa)"
    if armed and os.path.exists(mute_file):
        rem_m = int((int(open(mute_file).read().strip() or 0) - time.time()) / 60)
        if rem_m > 0:
            status_vig = f"🔕 Pausado ({rem_m} min restantes)"

    msg = (
        f"📈 <b>Status da Câmera & Memória</b>\n\n"
        f"🎥 <b>Modo:</b> {status_vig}\n"
        f"🚨 <b>Movimentos hoje:</b> {mov_hoje} (último: {ultimo_mov})\n"
        f"📸 <b>Fotos tiradas hoje:</b> {fotos_hoje}\n"
        f"🗂️ <b>Total de fotos salvas:</b> {fotos_total} ({espaco_fotos})\n\n"
        f"🧠 <b>RAM do MotionEye:</b> {docker_mem}\n"
        f"💻 <b>RAM Total do Servidor:</b> {used_gb:.1f} GB / {total_gb:.1f} GB ({ram_pct:.0f}%)"
    )
    send_message(msg, main_menu())


def get_daily_summary() -> None:
    now_local = datetime.now(TZ_LOCAL)
    date_str = now_local.strftime("%Y-%m-%d")
    log_file = os.path.join(STATE_DIR, f"events_{date_str}.log")
    if os.path.exists(log_file):
        with open(log_file) as f:
            events = [line.strip() for line in f if line.strip()]
    else:
        events = []

    count = len(events)
    fotos_hoje = subprocess.getoutput(
        f"find {CAM_DIR} -path '*{date_str}*' -name '*.jpg' -type f | wc -l"
    ).strip()
    espaco_fotos = subprocess.getoutput(
        f"du -sh {CAM_DIR} 2>/dev/null | cut -f1"
    ).strip() or "0"

    if count == 0:
        detail = "• Nenhum movimento detectado hoje."
    else:
        ultimos = ", ".join(events[-5:])
        detail = (
            f"• <b>Movimentos detectados:</b> {count}\n"
            f"• <b>Primeiro:</b> {events[0]} | <b>Último:</b> {events[-1]}\n"
            f"• <b>Últimos horários:</b> {ultimos}"
        )

    msg = (
        f"📊 <b>Resumo Diário ({now_local.strftime('%d/%m/%Y')})</b>\n\n"
        f"{detail}\n"
        f"• <b>Fotos tiradas hoje:</b> {fotos_hoje}\n"
        f"• <b>Espaço total ocupado:</b> {espaco_fotos}"
    )
    send_message(msg, main_menu())


def handle_action(action: str) -> None:
    disarm_file = os.path.join(STATE_DIR, "disarmed")
    mute_file = os.path.join(STATE_DIR, "mute_until")

    if action in ("/flash", "flash"):
        take_snapshot(use_flash=True)
    elif action in ("/luz_on", "/ligar", "light_on"):
        control_light(True)
    elif action in ("/luz_off", "/apagar", "light_off"):
        control_light(False)
    elif action in ("/foto", "/snap", "snap"):
        take_snapshot(use_flash=False)
    elif action in ("/status", "status"):
        get_camera_status()
    elif action in ("/resumo", "summary"):
        get_daily_summary()
    elif action in ("/pausar", "mute15"):
        until = int(time.time()) + 900
        with open(mute_file, "w") as f:
            f.write(str(until))
        wake_str = datetime.fromtimestamp(until, TZ_LOCAL).strftime("%H:%M")
        send_message(f"🔕 Alertas pausados por 15 minutos (retornam às <b>{wake_str}</b>).", main_menu())
    elif action in ("/desarmar", "/casa", "disarm"):
        open(disarm_file, "w").close()
        if os.path.exists(mute_file):
            os.remove(mute_file)
        send_message("🏠 <b>Modo Em Casa ativado.</b> Alertas suspensos até você armar novamente.", main_menu())
    elif action in ("/armar", "/fora", "arm"):
        if os.path.exists(disarm_file):
            os.remove(disarm_file)
        if os.path.exists(mute_file):
            os.remove(mute_file)
        send_message("🛡️ <b>Modo Fora de Casa ativado!</b> Vigilância ligada.", main_menu())
    else:
        send_message(
            "🤖 <b>Painel da Câmera & Luz — Comandos:</b>\n\n"
            "💡📸 /flash — Acender luz, tirar foto e apagar\n"
            "💡 /luz_on — Ligar luz inteligente\n"
            "🌑 /luz_off — Apagar luz inteligente\n"
            "📸 /foto — Tirar foto ao vivo agora\n"
            "🔕 /pausar — Pausar alertas por 15 min\n"
            "🏠 /desarmar — Ativar Modo Em Casa\n"
            "🛡️ /armar — Ativar Modo Fora de Casa\n"
            "📊 /resumo — Ver resumo de hoje\n"
            "📈 /status — Ver movimentos, fotos e RAM",
            main_menu(),
        )


def run() -> None:
    if sys.argv[1:] == ["--daily-summary"]:
        get_daily_summary()
        return

    offset = 0
    while True:
        res = api_call("getUpdates", {"timeout": 25, "offset": offset})
        for upd in res.get("result", []):
            offset = upd["update_id"] + 1
            if "message" in upd:
                msg = upd["message"]
                if msg.get("chat", {}).get("id") == ALLOWED_CHAT and "text" in msg:
                    cmd = msg["text"].strip().split()[0].lower()
                    handle_action(cmd)
            elif "callback_query" in upd:
                cb = upd["callback_query"]
                if cb.get("message", {}).get("chat", {}).get("id") == ALLOWED_CHAT:
                    api_call("answerCallbackQuery", {"callback_query_id": cb["id"]})
                    handle_action(cb.get("data", ""))
        time.sleep(0.5)


if __name__ == "__main__":
    run()
