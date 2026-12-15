#!/usr/bin/env python3
"""
Lookout - Self-hosted surveillance, telemetry, and smart lighting Telegram bot.
Zero external dependencies (Python 3 standard library only).
Supports Portuguese ("pt") and English ("en").
"""
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

# ================= CONFIGURATION / CONFIGURAÇÕES =================
LANG_CODE = os.getenv("BOT_LANG", "pt").lower()  # "pt" or "en"

TOKEN = os.getenv("BOT_TOKEN", "SEU_BOT_TOKEN_AQUI")
ALLOWED_CHAT = int(os.getenv("ALLOWED_CHAT_ID", "123456789"))

CONFIG_DIR = os.getenv("MOTIONEYE_CONFIG_DIR", "/mnt/Storage/Apps/motioneye/config")
CAM_DIR = os.getenv("MOTIONEYE_MEDIA_DIR", "/mnt/Storage/Cameras")
CONTAINER_NAME = os.getenv("MOTIONEYE_CONTAINER", "motioneye")
STREAM_PORT = os.getenv("MOTIONEYE_STREAM_PORT", "8081")

# IoT Webhooks (Voice Monkey / Alexa / Home Assistant)
WEBHOOK_ON = os.getenv("WEBHOOK_LIGHT_ON", "https://api-v3.voicemonkey.io/trigger?token=SEU_TOKEN&device=luz-on")
WEBHOOK_OFF = os.getenv("WEBHOOK_LIGHT_OFF", "https://api-v3.voicemonkey.io/trigger?token=SEU_TOKEN&device=luz-off")

# Timezone offset in hours (Default: -3 for Brasília)
TZ_OFFSET = int(os.getenv("TZ_OFFSET_HOURS", "-3"))
TZ_LOCAL = timezone(timedelta(hours=TZ_OFFSET))
# =================================================================

STRINGS = {
    "pt": {
        "btn_flash": "💡📸 Flash (Luz + Foto)",
        "btn_light_on": "💡 Ligar Luz",
        "btn_light_off": "🌑 Apagar Luz",
        "btn_snap": "📸 Tirar foto agora",
        "btn_mute15": "🔕 Pausar 15 min",
        "btn_disarm": "🏠 Modo Em Casa (Desarmar)",
        "btn_arm": "🛡️ Fora de Casa (Armar)",
        "btn_summary": "📊 Resumo do dia",
        "btn_status": "📈 Status da Câmera & RAM",
        "light_on_ok": "💡 <b>Luz ligada!</b>",
        "light_off_ok": "🌑 <b>Luz apagada!</b>",
        "webhook_http_err": "⚠️ Erro HTTP {status} ao acionar o webhook.",
        "webhook_conn_err": "⚠️ Falha ao conectar no webhook de iluminação: {err}",
        "cap_flash": "💡📸 Foto com flash às {time}",
        "cap_snap": "📸 Foto ao vivo às {time}",
        "snap_err": "⚠️ Não consegui capturar o frame do stream na porta {port}.",
        "none_today": "Nenhum hoje",
        "st_armed": "🛡️ Armado (Fora de Casa)",
        "st_disarmed": "🏠 Desarmado (Em Casa)",
        "st_muted": "🔕 Pausado ({mins} min restantes)",
        "status_msg": (
            "📈 <b>Status da Câmera & Memória</b>\n\n"
            "🎥 <b>Modo:</b> {mode}\n"
            "🚨 <b>Movimentos hoje:</b> {movs} (último: {last})\n"
            "📸 <b>Fotos tiradas hoje:</b> {photos_today}\n"
            "🗂️ <b>Total de fotos salvas:</b> {photos_total} ({disk_used})\n\n"
            "🧠 <b>RAM do MotionEye:</b> {docker_mem}\n"
            "💻 <b>RAM Total do Servidor:</b> {used_gb:.1f} GB / {total_gb:.1f} GB ({ram_pct:.0f}%)"
        ),
        "date_fmt": "%d/%m/%Y",
        "sum_none": "• Nenhum movimento detectado hoje.",
        "sum_detail": (
            "• <b>Movimentos detectados:</b> {count}\n"
            "• <b>Primeiro:</b> {first} | <b>Último:</b> {last}\n"
            "• <b>Últimos horários:</b> {recent}"
        ),
        "sum_msg": (
            "📊 <b>Resumo Diário ({date})</b>\n\n"
            "{detail}\n"
            "• <b>Fotos tiradas hoje:</b> {photos_today}\n"
            "• <b>Espaço total ocupado:</b> {disk_used}"
        ),
        "muted_msg": "🔕 Alertas pausados por 15 minutos (retornam às <b>{wake}</b>).",
        "disarmed_msg": "🏠 <b>Modo Em Casa ativado.</b> Alertas suspensos até você armar novamente.",
        "armed_msg": "🛡️ <b>Modo Fora de Casa ativado!</b> Vigilância ligada.",
        "help_msg": (
            "🤖 <b>Lookout — Painel de Comandos:</b>\n\n"
            "💡📸 /flash — Acender luz, tirar foto e apagar\n"
            "💡 /luz_on — Ligar luz inteligente\n"
            "🌑 /luz_off — Apagar luz inteligente\n"
            "📸 /foto — Tirar foto ao vivo agora\n"
            "🔕 /pausar — Pausar alertas por 15 min\n"
            "🏠 /desarmar — Ativar Modo Em Casa\n"
            "🛡️ /armar — Ativar Modo Fora de Casa\n"
            "📊 /resumo — Ver resumo de hoje\n"
            "📈 /status — Ver movimentos, fotos e RAM"
        ),
    },
    "en": {
        "btn_flash": "💡📸 Flash (Light + Photo)",
        "btn_light_on": "💡 Light On",
        "btn_light_off": "🌑 Light Off",
        "btn_snap": "📸 Take Snapshot",
        "btn_mute15": "🔕 Mute 15 min",
        "btn_disarm": "🏠 Home Mode (Disarm)",
        "btn_arm": "🛡️ Away Mode (Arm)",
        "btn_summary": "📊 Daily Summary",
        "btn_status": "📈 Camera & RAM Status",
        "light_on_ok": "💡 <b>Light turned on!</b>",
        "light_off_ok": "🌑 <b>Light turned off!</b>",
        "webhook_http_err": "⚠️ HTTP error {status} while triggering webhook.",
        "webhook_conn_err": "⚠️ Failed to connect to lighting webhook: {err}",
        "cap_flash": "💡📸 Flash snapshot at {time}",
        "cap_snap": "📸 Live snapshot at {time}",
        "snap_err": "⚠️ Could not capture frame from stream on port {port}.",
        "none_today": "None today",
        "st_armed": "🛡️ Armed (Away Mode)",
        "st_disarmed": "🏠 Disarmed (Home Mode)",
        "st_muted": "🔕 Muted ({mins} min remaining)",
        "status_msg": (
            "📈 <b>Camera & Memory Status</b>\n\n"
            "🎥 <b>Mode:</b> {mode}\n"
            "🚨 <b>Motion events today:</b> {movs} (last: {last})\n"
            "📸 <b>Snapshots today:</b> {photos_today}\n"
            "🗂️ <b>Total saved snapshots:</b> {photos_total} ({disk_used})\n\n"
            "🧠 <b>MotionEye RAM:</b> {docker_mem}\n"
            "💻 <b>Host Total RAM:</b> {used_gb:.1f} GB / {total_gb:.1f} GB ({ram_pct:.0f}%)"
        ),
        "date_fmt": "%Y-%m-%d",
        "sum_none": "• No motion detected today.",
        "sum_detail": (
            "• <b>Motion events detected:</b> {count}\n"
            "• <b>First:</b> {first} | <b>Last:</b> {last}\n"
            "• <b>Recent timestamps:</b> {recent}"
        ),
        "sum_msg": (
            "📊 <b>Daily Summary ({date})</b>\n\n"
            "{detail}\n"
            "• <b>Snapshots today:</b> {photos_today}\n"
            "• <b>Total storage used:</b> {disk_used}"
        ),
        "muted_msg": "🔕 Alerts muted for 15 minutes (resuming at <b>{wake}</b>).",
        "disarmed_msg": "🏠 <b>Home Mode enabled.</b> Alerts suspended until armed again.",
        "armed_msg": "🛡️ <b>Away Mode enabled!</b> Surveillance active.",
        "help_msg": (
            "🤖 <b>Lookout — Command Panel:</b>\n\n"
            "💡📸 /flash — Turn on light, snap photo, turn off\n"
            "💡 /light_on — Turn on smart light\n"
            "🌑 /light_off — Turn off smart light\n"
            "📸 /snap — Take live snapshot now\n"
            "🔕 /mute — Mute alerts for 15 min\n"
            "🏠 /disarm — Enable Home Mode\n"
            "🛡️ /arm — Enable Away Mode\n"
            "📊 /summary — View today's summary\n"
            "📈 /status — View motion events, photos & RAM"
        ),
    },
}

T = STRINGS.get(LANG_CODE, STRINGS["pt"])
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
        {"text": T["btn_disarm"], "callback_data": "disarm"}
        if armed
        else {"text": T["btn_arm"], "callback_data": "arm"}
    )
    return {
        "inline_keyboard": [
            [{"text": T["btn_flash"], "callback_data": "flash"}],
            [
                {"text": T["btn_light_on"], "callback_data": "light_on"},
                {"text": T["btn_light_off"], "callback_data": "light_off"},
            ],
            [
                {"text": T["btn_snap"], "callback_data": "snap"},
                {"text": T["btn_mute15"], "callback_data": "mute15"},
            ],
            [mode_btn, {"text": T["btn_summary"], "callback_data": "summary"}],
            [{"text": T["btn_status"], "callback_data": "status"}],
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
            msg = T["light_on_ok"] if turn_on else T["light_off_ok"]
            send_message(msg, main_menu())
        else:
            send_message(T["webhook_http_err"].format(status=status), main_menu())
    except Exception as e:
        send_message(T["webhook_conn_err"].format(err=e), main_menu())


def take_snapshot(use_flash: bool = False) -> None:
    snap_path = "/tmp/live_snap.jpg"
    if os.path.exists(snap_path):
        os.remove(snap_path)

    try:
        if use_flash:
            trigger_webhook(WEBHOOK_ON)
            time.sleep(2.5)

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
    caption = (T["cap_flash"] if use_flash else T["cap_snap"]).format(time=now_str)

    if os.path.exists(snap_path) and os.path.getsize(snap_path) > 1000:
        subprocess.run(
            [
                "curl", "-s", "-X", "POST", f"{BASE_URL}/sendPhoto",
                "-F", f"chat_id={ALLOWED_CHAT}",
                "-F", f"photo=@{snap_path}",
                "-F", f"caption={caption}",
                "-F", f"reply_markup={json.dumps(main_menu())}",
            ],
            stdout=subprocess.DEVNULL,
        )
        os.remove(snap_path)
    else:
        send_message(T["snap_err"].format(port=STREAM_PORT), main_menu())


def get_camera_status() -> None:
    now_local = datetime.now(TZ_LOCAL)
    date_str = now_local.strftime("%Y-%m-%d")

    log_file = os.path.join(STATE_DIR, f"events_{date_str}.log")
    if os.path.exists(log_file):
        with open(log_file) as f:
            events = [line.strip() for line in f if line.strip()]
    else:
        events = []

    movs = len(events)
    last_mov = events[-1] if events else T["none_today"]

    photos_today = subprocess.getoutput(
        f"find {CAM_DIR} -path '*{date_str}*' -name '*.jpg' -type f | wc -l"
    ).strip()
    photos_total = subprocess.getoutput(
        f"find {CAM_DIR} -name '*.jpg' -type f | wc -l"
    ).strip()
    disk_used = subprocess.getoutput(
        f"du -sh {CAM_DIR} 2>/dev/null | cut -f1"
    ).strip() or "0"

    docker_mem = subprocess.getoutput(
        f"docker stats {CONTAINER_NAME} --no-stream --format '{{{{.MemUsage}}}} ({{{{.MemPerc}}}})' 2>/dev/null"
    ).strip() or "N/A"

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
    mode = T["st_armed"] if armed else T["st_disarmed"]
    if armed and os.path.exists(mute_file):
        rem_m = int((int(open(mute_file).read().strip() or 0) - time.time()) / 60)
        if rem_m > 0:
            mode = T["st_muted"].format(mins=rem_m)

    msg = T["status_msg"].format(
        mode=mode,
        movs=movs,
        last=last_mov,
        photos_today=photos_today,
        photos_total=photos_total,
        disk_used=disk_used,
        docker_mem=docker_mem,
        used_gb=used_gb,
        total_gb=total_gb,
        ram_pct=ram_pct,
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
    photos_today = subprocess.getoutput(
        f"find {CAM_DIR} -path '*{date_str}*' -name '*.jpg' -type f | wc -l"
    ).strip()
    disk_used = subprocess.getoutput(
        f"du -sh {CAM_DIR} 2>/dev/null | cut -f1"
    ).strip() or "0"

    if count == 0:
        detail = T["sum_none"]
    else:
        detail = T["sum_detail"].format(
            count=count,
            first=events[0],
            last=events[-1],
            recent=", ".join(events[-5:]),
        )

    msg = T["sum_msg"].format(
        date=now_local.strftime(T["date_fmt"]),
        detail=detail,
        photos_today=photos_today,
        disk_used=disk_used,
    )
    send_message(msg, main_menu())


def handle_action(action: str) -> None:
    disarm_file = os.path.join(STATE_DIR, "disarmed")
    mute_file = os.path.join(STATE_DIR, "mute_until")

    if action in ("/flash", "flash"):
        take_snapshot(use_flash=True)
    elif action in ("/luz_on", "/ligar", "/light_on", "light_on"):
        control_light(True)
    elif action in ("/luz_off", "/apagar", "/light_off", "light_off"):
        control_light(False)
    elif action in ("/foto", "/snap", "snap"):
        take_snapshot(use_flash=False)
    elif action in ("/status", "status"):
        get_camera_status()
    elif action in ("/resumo", "/summary", "summary"):
        get_daily_summary()
    elif action in ("/pausar", "/mute", "mute15"):
        until = int(time.time()) + 900
        with open(mute_file, "w") as f:
            f.write(str(until))
        wake_str = datetime.fromtimestamp(until, TZ_LOCAL).strftime("%H:%M")
        send_message(T["muted_msg"].format(wake=wake_str), main_menu())
    elif action in ("/desarmar", "/casa", "/disarm", "/home", "disarm"):
        open(disarm_file, "w").close()
        if os.path.exists(mute_file):
            os.remove(mute_file)
        send_message(T["disarmed_msg"], main_menu())
    elif action in ("/armar", "/fora", "/arm", "/away", "arm"):
        if os.path.exists(disarm_file):
            os.remove(disarm_file)
        if os.path.exists(mute_file):
            os.remove(mute_file)
        send_message(T["armed_msg"], main_menu())
    else:
        send_message(T["help_msg"], main_menu())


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
