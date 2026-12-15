<div align="center">

# 📹🤖 Lookout
<div align="center">

### 🚧 Work in Progress 🚧

This repository is under active development. New features, improvements, and bug fixes are being added regularly.

![Progress](https://img.shields.io/badge/Progress-40%25-orange?style=flat-square)
![Version](https://img.shields.io/badge/Version-0.1.0--alpha-blue?style=flat-square)

</div>

**Self-hosted surveillance, server telemetry & smart lighting automation bot for Telegram**  
*Bot de vigilância residencial, telemetria de servidor e automação IoT para Telegram*

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![TrueNAS SCALE](https://img.shields.io/badge/TrueNAS-SCALE-0095D5?logo=truenas&logoColor=white)](https://www.truenas.com/)
[![Docker](https://img.shields.io/badge/Docker-MotionEye-2496ED?logo=docker&logoColor=white)](https://github.com/motioneye-project/motioneye)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib)-success)](#)
[![Language](https://img.shields.io/badge/Lang-EN%20%7C%20PT--BR-informational)](#)

[🇺🇸 English](#-english) • [🇧🇷 Português](#-português)

</div>

---

## 🇺🇸 English

**Lookout** is a lightweight, zero-dependency Python system that turns a USB webcam and a **TrueNAS SCALE** server running **MotionEye (Docker)** into a fully interactive home surveillance and smart lighting controller via **Telegram** — with no cloud subscriptions or proprietary apps required.

### 🏗️ System Architecture

```text
[USB Webcam] ──▶ [MotionEye (Docker)] ──(Motion)──▶ [telegram_alert.sh] ──▶ [Telegram API]
                        │                                                          │
               (HTTP Stream :8081) ◀──(FFmpeg Frame)── [lookout.py (Host)] ◀──(Buttons/Commands)
                                                               │
                                                      (HTTP GET Webhook)
                                                               ▼
                                              [Voice Monkey / Alexa] ──▶ [Smart Light]
```

1. **Capture Layer (`MotionEye`):** Processes the USB webcam stream inside Docker with nocturnal noise filtering and fires an event trigger only when real motion occurs.
2. **Notification Layer (`telegram_alert.sh`):** Checks local state files (*Armed / Home Mode / Muted*), logs the event timestamp, and pushes the snapshot to Telegram with an interactive `InlineKeyboardMarkup`.
3. **Orchestration Layer (`lookout.py`):** Pure Python bot running on the TrueNAS SCALE host. Grabs live frames directly from the internal MJPEG HTTP stream via `ffmpeg` (avoiding USB bus contention), reads Linux kernel/Docker RAM metrics, and triggers IoT lighting webhooks.

---

### ✨ Features & Commands

| Feature | Command (`EN` / `PT`) | Inline Button | Description |
| :--- | :--- | :--- | :--- |
| **Smart Motion Alerts** | *Automatic* | *Quick Actions* | Sends an instant photo with local timestamp and action buttons upon real motion detection. |
| **Flash Mode** | `/flash` | `💡📸 Flash (Light + Photo)` | Turns on the smart light via webhook, waits 2.5s for sensor exposure adjustment, takes a lit snapshot, and turns the light back off. |
| **Smart Light Control** | `/light_on`, `/light_off` (`/luz_on`, `/luz_off`) | `💡 Light On` / `🌑 Light Off` | Remotely toggles room lighting via IoT webhooks. |
| **Live Snapshot** | `/snap` (`/foto`) | `📸 Take Snapshot` | Captures a single live frame from the internal MJPEG stream without locking the USB camera. |
| **Quick Mute** | `/mute` (`/pausar`) | `🔕 Mute 15 min` | Temporarily silences alerts and automatically re-enables them after 15 minutes. |
| **Presence Modes** | `/arm`, `/disarm` (`/armar`, `/desarmar`) | `🛡️ Away Mode` / `🏠 Home Mode` | Arms or disarms motion notifications with a single tap. |
| **System Telemetry** | `/status` | `📈 Camera & RAM Status` | Shows daily motion count, saved snapshots, storage footprint, and container/host RAM usage. |
| **Daily Digest** | `/summary` (`/resumo`) | `📊 Daily Summary` | Consolidated daily activity report (sent automatically at 10:00 PM via Cron). |

---

### ⚙️ Configuration & Environment Variables

Both `lookout.py` and `telegram_alert.sh` support switching between **English (`en`)** and **Portuguese (`pt`)**, as well as configuration via environment variables or directly at the top of each script:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `BOT_LANG` | `pt` | Interface language (`en` for English, `pt` for Portuguese). |
| `BOT_TOKEN` | — | Telegram Bot API token obtained from `@BotFather`. |
| `ALLOWED_CHAT_ID` | — | Authorized numeric Telegram user/chat ID (blocks unauthorized users). |
| `MOTIONEYE_CONFIG_DIR` | `/mnt/Storage/Apps/motioneye/config` | Host path mapped to MotionEye's `/etc/motioneye`. |
| `MOTIONEYE_MEDIA_DIR` | `/mnt/Storage/Cameras` | Host path mapped to MotionEye's `/var/lib/motioneye`. |
| `MOTIONEYE_CONTAINER` | `motioneye` | Docker container name running MotionEye. |
| `MOTIONEYE_STREAM_PORT` | `8081` | Internal MJPEG streaming port configured in MotionEye. |
| `WEBHOOK_LIGHT_ON` | — | HTTP GET webhook URL to turn on the smart light. |
| `WEBHOOK_LIGHT_OFF` | — | HTTP GET webhook URL to turn off the smart light. |
| `TZ_OFFSET_HOURS` | `-3` | Local timezone offset in hours (e.g., `-3` for Brasília, `0` for UTC). |

---

### 🚀 Step-by-Step Installation

#### 1. Create the Telegram Bot
1. Open Telegram and message **@BotFather**.
2. Send `/newbot`, set the name to **Lookout**, and choose a username (e.g., `lookout_cam_bot`).
3. Save the generated **HTTP API Token**.
4. Message **@userinfobot** (or `@getmyid_bot`), send `/start`, and copy your numeric **Chat ID**.

#### 2. Configure Smart Lighting Webhooks (Optional — Alexa / Voice Monkey)
1. Create a free account at [voicemonkey.io](https://voicemonkey.io/) and enable the **Voice Monkey** skill in the Amazon Alexa app.
2. Create two triggers: `luz-on` and `luz-off`.
3. Copy both trigger URLs from the **API Playground** (`https://api-v3.voicemonkey.io/trigger?token=...&device=...`).
4. In the **Alexa App > Routines**, create two routines:
   * When `luz-on` is triggered → **Turn On** your smart bulb.
   * When `luz-off` is triggered → **Turn Off** your smart bulb.

#### 3. Deploy MotionEye on TrueNAS SCALE
1. Create two ZFS datasets (e.g., `/mnt/Storage/Apps/motioneye/config` and `/mnt/Storage/Cameras`).
2. Deploy **MotionEye** (via TrueNAS Apps or Docker Compose) mapping:
   * `/mnt/Storage/Apps/motioneye/config` → `/etc/motioneye`
   * `/mnt/Storage/Cameras` → `/var/lib/motioneye`
   * USB webcam device passthrough (e.g., `/dev/video2` → `/dev/video2`)
3. Open the MotionEye web UI (`http://TRUENAS-IP:8765`):
   * **Video Streaming:** Keep enabled and verify the internal port (`8081`).
   * **Motion Detection:** Set **Frame Change Threshold** (`3%`–`5%`), **Minimum Motion Frames** (`3`), and enable **Auto Noise Detection** to filter out low-light sensor grain.
   * **Motion Notifications:** Enable **Run A Command** and set:
     ```bash
     /etc/motioneye/telegram_alert.sh
     ```

#### 4. Install the Scripts on TrueNAS SCALE
1. Open **System > Shell** in the TrueNAS SCALE web UI.
2. Create `telegram_alert.sh` (set `LANG_CODE="en"`, `TOKEN`, and `CHAT_ID`):
   ```bash
   nano /mnt/Storage/Apps/motioneye/config/telegram_alert.sh
   chmod +x /mnt/Storage/Apps/motioneye/config/telegram_alert.sh
   ```
3. Create `lookout.py` (set `LANG_CODE = "en"`, `TOKEN`, `ALLOWED_CHAT`, and webhook URLs):
   ```bash
   nano /mnt/Storage/Apps/motioneye/config/lookout.py
   chmod +x /mnt/Storage/Apps/motioneye/config/lookout.py
   ```
4. Launch the bot in the background:
   ```bash
   BOT_LANG=en nohup python3 /mnt/Storage/Apps/motioneye/config/lookout.py >/dev/null 2>&1 &
   ```
   Send `/start` to **Lookout** on Telegram to open the interactive control panel.

#### 5. Automate Boot Startup, Daily Digest & Retention
* **Boot Startup (`System > Advanced > Init/Shutdown Scripts > Add`):**
  * **Type:** `Command` | **When:** `Post Init`
  * **Command:** `BOT_LANG=en nohup python3 /mnt/Storage/Apps/motioneye/config/lookout.py >/dev/null 2>&1 &`
* **Daily Digest at 10:00 PM (`System > Advanced > Cron Jobs > Add`):**
  * **Schedule:** `0 22 * * *` | **User:** `root`
  * **Command:** `BOT_LANG=en python3 /mnt/Storage/Apps/motioneye/config/lookout.py --daily-summary`
* **Weekly Snapshot Cleanup (`System > Advanced > Cron Jobs > Add`):**
  * **Schedule:** `0 3 * * 0` | **User:** `root`
  * **Command:** `find /mnt/Storage/Cameras -type f -mtime +7 -delete && find /mnt/Storage/Cameras -type d -empty -delete`

---

## 🇧🇷 Português

O **Lookout** é um sistema leve em Python (zero dependências externas) que transforma uma webcam USB e um servidor **TrueNAS SCALE** rodando **MotionEye (Docker)** em uma central completa de vigilância residencial, telemetria e automação de iluminação controlada pelo **Telegram** — sem depender de aplicativos fechados ou nuvem paga.

### 🏗️ Arquitetura do Sistema

```text
[Webcam USB] ──▶ [MotionEye (Docker)] ──(Movimento)──▶ [telegram_alert.sh] ──▶ [Telegram API]
                        │                                                              │
               (Stream HTTP :8081) ◀──(FFmpeg Frame)── [lookout.py (Host)] ◀──(Botões/Comandos)
                                                               │
                                                      (HTTP GET Webhook)
                                                               ▼
                                              [Voice Monkey / Alexa] ──▶ [Lâmpada Wi-Fi]
```

1. **Camada de Captura (`MotionEye`):** Processa o vídeo da webcam USB dentro do Docker com filtro de ruído noturno e dispara um gatilho apenas quando há movimento real.
2. **Camada de Notificação (`telegram_alert.sh`):** Consulta os arquivos locais de estado (*Armado / Modo Em Casa / Pausado*), registra o horário do evento e envia a foto ao Telegram com botões interativos (`InlineKeyboardMarkup`).
3. **Camada de Orquestração (`lookout.py`):** Bot em Python puro rodando no host TrueNAS SCALE. Extrai quadros ao vivo direto do stream HTTP MJPEG interno via `ffmpeg` (sem disputar o barramento USB com o container), lê métricas de RAM do kernel Linux/Docker e aciona webhooks IoT para iluminação.

---

### ✨ Funcionalidades e Comandos

| Recurso | Comando (`PT` / `EN`) | Botão Interativo | Descrição |
| :--- | :--- | :--- | :--- |
| **Alertas Inteligentes** | *Automático* | *Ações Rápidas* | Envia foto instantânea com horário local e botões de ação assim que detecta movimento real. |
| **Modo Flash** | `/flash` | `💡📸 Flash (Luz + Foto)` | Acende a lâmpada inteligente via webhook, aguarda 2,5s para ajuste de exposição do sensor, tira a foto iluminada e apaga a luz em seguida. |
| **Controle de Luz** | `/luz_on`, `/luz_off` (`/light_on`, `/light_off`) | `💡 Ligar Luz` / `🌑 Apagar Luz` | Aciona a iluminação do ambiente remotamente via webhooks IoT. |
| **Foto Sob Demanda** | `/foto` (`/snap`) | `📸 Tirar foto agora` | Captura 1 frame ao vivo do stream MJPEG interno sem travar a webcam USB. |
| **Pausa Rápida** | `/pausar` (`/mute`) | `🔕 Pausar 15 min` | Silencia alertas temporariamente e reativa automaticamente após 15 minutos. |
| **Modos de Presença** | `/armar`, `/desarmar` (`/arm`, `/disarm`) | `🛡️ Fora de Casa` / `🏠 Modo Em Casa` | Arma ou desarma as notificações de movimento com um toque. |
| **Telemetria** | `/status` | `📈 Status da Câmera & RAM` | Mostra detecções do dia, fotos salvas, espaço em disco e uso de RAM do container e do servidor. |
| **Resumo Diário** | `/resumo` (`/summary`) | `📊 Resumo do dia` | Relatório consolidado de eventos (enviado automaticamente às 22h via Cron). |

---

### ⚙️ Configuração e Variáveis de Ambiente

Tanto o `lookout.py` quanto o `telegram_alert.sh` permitem alternar entre **Português (`pt`)** e **Inglês (`en`)**, além de aceitar variáveis de ambiente ou edição direta no topo de cada arquivo:

| Variável | Padrão | Descrição |
| :--- | :--- | :--- |
| `BOT_LANG` | `pt` | Idioma da interface (`pt` para Português, `en` para Inglês). |
| `BOT_TOKEN` | — | Token da API do bot gerado pelo `@BotFather`. |
| `ALLOWED_CHAT_ID` | — | ID numérico autorizado do seu usuário/chat no Telegram. |
| `MOTIONEYE_CONFIG_DIR` | `/mnt/Storage/Apps/motioneye/config` | Caminho no host mapeado para `/etc/motioneye`. |
| `MOTIONEYE_MEDIA_DIR` | `/mnt/Storage/Cameras` | Caminho no host mapeado para `/var/lib/motioneye`. |
| `MOTIONEYE_CONTAINER` | `motioneye` | Nome do container Docker do MotionEye. |
| `MOTIONEYE_STREAM_PORT` | `8081` | Porta interna do stream MJPEG configurada no MotionEye. |
| `WEBHOOK_LIGHT_ON` | — | URL HTTP GET do webhook para acender a lâmpada inteligente. |
| `WEBHOOK_LIGHT_OFF` | — | URL HTTP GET do webhook para apagar a lâmpada inteligente. |
| `TZ_OFFSET_HOURS` | `-3` | Diferença do fuso horário local em horas (`-3` para Brasília). |

---

### 🚀 Instalação Passo a Passo

#### 1. Criar o Bot no Telegram
1. Abra o Telegram e procure por **@BotFather**.
2. Envie `/newbot`, defina o nome como **Lookout** e escolha um usuário (ex.: `lookout_cam_bot`).
3. Guarde o **HTTP API Token** gerado.
4. Procure por **@userinfobot** (ou `@getmyid_bot`), envie `/start` e anote o seu **Chat ID** numérico.

#### 2. Configurar Webhooks de Iluminação (Opcional — Alexa / Voice Monkey)
1. Crie uma conta gratuita em [voicemonkey.io](https://voicemonkey.io/) e ative a skill **Voice Monkey** no app Amazon Alexa.
2. Crie dois gatilhos (*Triggers*): `luz-on` e `luz-off`.
3. Copie as duas URLs no **API Playground** (`https://api-v3.voicemonkey.io/trigger?token=...&device=...`).
4. No app **Alexa > Rotinas**, crie duas rotinas:
   * Quando `luz-on` for acionado → **Ligar** sua lâmpada inteligente.
   * Quando `luz-off` for acionado → **Desligar** sua lâmpada inteligente.

#### 3. Instalar o MotionEye no TrueNAS SCALE
1. Crie dois datasets ZFS no seu pool (ex.: `/mnt/Storage/Apps/motioneye/config` e `/mnt/Storage/Cameras`).
2. Suba o container do **MotionEye** (via Apps ou Docker Compose) mapeando:
   * `/mnt/Storage/Apps/motioneye/config` → `/etc/motioneye`
   * `/mnt/Storage/Cameras` → `/var/lib/motioneye`
   * Dispositivo USB da webcam (ex.: `/dev/video2` → `/dev/video2`)
3. Acesse a interface web do MotionEye (`http://IP-DO-TRUENAS:8765`):
   * **Video Streaming:** Deixe ativado e confirme a porta interna (`8081`).
   * **Motion Detection:** Ajuste **Frame Change Threshold** (`3%`–`5%`), **Minimum Motion Frames** (`3`) e ative **Auto Noise Detection** para evitar falsos positivos à noite.
   * **Motion Notifications:** Ative **Run A Command** e informe:
     ```bash
     /etc/motioneye/telegram_alert.sh
     ```

#### 4. Instalar os Scripts no TrueNAS SCALE
1. Abra **System > Shell** na interface web do TrueNAS SCALE.
2. Crie o `telegram_alert.sh` (configure `LANG_CODE="pt"`, `TOKEN` e `CHAT_ID`):
   ```bash
   nano /mnt/Storage/Apps/motioneye/config/telegram_alert.sh
   chmod +x /mnt/Storage/Apps/motioneye/config/telegram_alert.sh
   ```
3. Crie o `lookout.py` (configure `LANG_CODE = "pt"`, `TOKEN`, `ALLOWED_CHAT` e as URLs de webhook):
   ```bash
   nano /mnt/Storage/Apps/motioneye/config/lookout.py
   chmod +x /mnt/Storage/Apps/motioneye/config/lookout.py
   ```
4. Inicie o bot em segundo plano:
   ```bash
   nohup python3 /mnt/Storage/Apps/motioneye/config/lookout.py >/dev/null 2>&1 &
   ```
   Envie `/start` para o **Lookout** no Telegram para abrir o painel de controle.

#### 5. Automatizar Boot, Resumo Diário e Limpeza de Disco
* **Iniciar no Boot (`System > Advanced > Init/Shutdown Scripts > Add`):**
  * **Type:** `Command` | **When:** `Post Init`
  * **Command:** `nohup python3 /mnt/Storage/Apps/motioneye/config/lookout.py >/dev/null 2>&1 &`
* **Resumo Diário às 22h (`System > Advanced > Cron Jobs > Add`):**
  * **Schedule:** `0 22 * * *` | **User:** `root`
  * **Command:** `python3 /mnt/Storage/Apps/motioneye/config/lookout.py --daily-summary`
* **Limpeza Semanal de Fotos Antigas (`System > Advanced > Cron Jobs > Add`):**
  * **Schedule:** `0 3 * * 0` | **User:** `root`
  * **Command:** `find /mnt/Storage/Cameras -type f -mtime +7 -delete && find /mnt/Storage/Cameras -type d -empty -delete`

---

### 🛠️ Troubleshooting / Solução de Problemas

* **Live snapshot fails / Foto ao vivo não envia:** Check the active `stream_port` inside MotionEye's `camera-1.conf` (`grep stream_port /mnt/Storage/Apps/motioneye/config/camera-1.conf`) and ensure **Video Streaming** is enabled. / Verifique a `stream_port` ativa no `camera-1.conf` e garanta que o **Video Streaming** está ativado.
* **Bot does not respond / Bot não responde:** Confirm the process is running with `pgrep -af lookout.py` and verify `ALLOWED_CHAT` matches your numeric Telegram ID. / Confirme se o processo está ativo com `pgrep -af lookout.py` e se `ALLOWED_CHAT` corresponde ao seu ID numérico.
* **Dark flash photos / Foto com flash escura:** Increase `time.sleep(2.5)` in `take_snapshot()` to `3.5` so the smart light reaches full brightness before capture. / Aumente `time.sleep(2.5)` em `take_snapshot()` para `3.5` para dar tempo da lâmpada atingir o brilho máximo.
