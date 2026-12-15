**# 📹🤖 Lookout

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)
![TrueNAS SCALE](https://img.shields.io/badge/TrueNAS-SCALE-0095D5?logo=truenas&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-MotionEye-2496ED?logo=docker&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib)-success)

O **Lookout** é um sistema de vigilância residencial, telemetria de servidor e automação de iluminação controlado pelo **Telegram**, rodando localmente em **TrueNAS SCALE** com **MotionEye (Docker)** e **Python puro** (zero dependências externas).

---

## 🏗️ Arquitetura do Sistema

```text
[Webcam USB] ──▶ [MotionEye (Docker)] ──(Movimento)──▶ [telegram_alert.sh] ──▶ [Telegram API]
                        │                                                              │
               (Stream HTTP :8081) ◀──(FFmpeg Frame)── [lookout.py (Host)] ◀──(Botões/Comandos)
                                                               │
                                                      (HTTP GET Webhook)
                                                               ▼
                                              [Voice Monkey / Alexa] ──▶ [Lâmpada Wi-Fi]
```

1. **Camada de Captura (MotionEye):** Processa o vídeo da webcam USB com filtro de ruído noturno e dispara um gatilho apenas quando há movimento real.
2. **Camada de Notificação (`telegram_alert.sh`):** Verifica os arquivos locais de estado (*Armado / Em Casa / Pausado*), registra o evento no log diário e envia a foto capturada com teclado interativo (`InlineKeyboardMarkup`).
3. **Camada de Orquestração (`lookout.py`):** Bot em Python puro rodando no host TrueNAS SCALE. Extrai quadros ao vivo direto do stream HTTP MJPEG interno via `ffmpeg` (sem disputar o barramento USB com o container), consulta métricas do kernel Linux/Docker e aciona webhooks IoT para iluminação.

---

## ✨ Funcionalidades

| Recurso | Comando / Botão | Descrição |
| :--- | :--- | :--- |
| **Alertas Inteligentes** | *Automático* | Envia foto com horário local e botões rápidos assim que detecta movimento real. |
| **Modo Flash** | `💡📸 Flash (Luz + Foto)` ou `/flash` | Acende a lâmpada inteligente via webhook, aguarda 2,5s para ajuste de exposição do sensor, tira a foto iluminada e apaga a luz em seguida. |
| **Controle de Luz** | `💡 Ligar` / `🌑 Apagar` (`/luz_on`, `/luz_off`) | Aciona a iluminação do ambiente remotamente. |
| **Foto Sob Demanda** | `📸 Tirar foto agora` ou `/foto` | Captura 1 frame ao vivo do stream MJPEG interno sem travar a câmera USB. |
| **Pausa Rápida** | `🔕 Pausar 15 min` ou `/pausar` | Silencia alertas temporariamente e reativa automaticamente após 15 minutos. |
| **Modos de Presença** | `🏠 Modo Em Casa` / `🛡️ Fora de Casa` | Arma (`/armar`) ou desarma (`/desarmar`) as notificações com um toque. |
| **Telemetria** | `📈 Status da Câmera & RAM` ou `/status` | Exibe detecções do dia, fotos salvas, espaço ocupado e uso de RAM do container e do servidor. |
| **Resumo Diário** | `📊 Resumo do dia` ou `/resumo` | Relatório consolidado de eventos (enviado automaticamente às 22h via Cron). |

---

## 🚀 Guia de Instalação Completo

### Passo 1: Criar o Bot no Telegram
1. Abra o Telegram e procure por **@BotFather**.
2. Envie `/newbot`, defina o nome como **Lookout** e escolha um usuário (ex.: `lookout_cam_bot`).
3. Copie o **HTTP API Token** gerado.
4. Procure por **@userinfobot** (ou `@getmyid_bot`) no Telegram, envie `/start` e anote o seu **Chat ID** numérico (isso garante que apenas você controle o bot).

---

### Passo 2: Configurar o Webhook de Iluminação (Opcional — Alexa / Voice Monkey)
Para usar os botões **Flash**, **Ligar Luz** e **Apagar Luz** com lâmpadas compatíveis com Alexa (Elgin, Tuya, Positivo, etc.):
1. Crie uma conta gratuita em [voicemonkey.io](https://voicemonkey.io/) e ative a skill **Voice Monkey** no app Amazon Alexa.
2. Crie dois gatilhos (*Triggers*): `luz-on` e `luz-off`.
3. No **API Playground** do Voice Monkey, copie as duas URLs de requisição (`https://api-v3.voicemonkey.io/trigger?token=...&device=...`).
4. No app **Alexa > Rotinas**, crie duas rotinas:
   * Quando `luz-on` for acionado → **Ligar** a lâmpada.
   * Quando `luz-off` for acionado → **Desligar** a lâmpada.

---

### Passo 3: Instalar o MotionEye no TrueNAS SCALE
1. Crie dois datasets no seu pool ZFS (ex.: `/mnt/Storage/Apps/motioneye/config` e `/mnt/Storage/Cameras`).
2. Suba o container do **MotionEye** (via Apps ou Docker Compose) mapeando:
   * `/mnt/Storage/Apps/motioneye/config` → `/etc/motioneye`
   * `/mnt/Storage/Cameras` → `/var/lib/motioneye`
   * Dispositivo USB da webcam (ex.: `/dev/video2` → `/dev/video2`)
3. Acesse a interface web do MotionEye (`http://IP-DO-TRUENAS:8765`):
   * Em **Video Streaming**, deixe ativado e anote a porta interna (`Streaming Port`, padrão `8081`).
   * Em **Motion Detection**, ajuste **Frame Change Threshold** (`3%` a `5%`), **Minimum Motion Frames** (`3`) e ative **Auto Noise Detection** para evitar falsos positivos à noite.
   * Em **Motion Notifications**, ative **Run A Command** e informe:
     ```bash
     /etc/motioneye/telegram_alert.sh
     ```

---

### Passo 4: Instalar os Scripts no TrueNAS SCALE
1. No painel web do TrueNAS SCALE, vá em **System > Shell**.
2. Crie o script de alerta disparado pelo MotionEye (substitua `TOKEN` e `CHAT_ID`):
   ```bash
   nano /mnt/Storage/Apps/motioneye/config/telegram_alert.sh
   # Cole o conteúdo de telegram_alert.sh, salve (Ctrl+O, Enter) e saia (Ctrl+X)
   chmod +x /mnt/Storage/Apps/motioneye/config/telegram_alert.sh
   ```
3. Crie o script principal do **Lookout** em Python (substitua `TOKEN`, `ALLOWED_CHAT` e as URLs `WEBHOOK_ON` / `WEBHOOK_OFF`):
   ```bash
   nano /mnt/Storage/Apps/motioneye/config/lookout.py
   # Cole o conteúdo de lookout.py, salve (Ctrl+O, Enter) e saia (Ctrl+X)
   chmod +x /mnt/Storage/Apps/motioneye/config/lookout.py
   ```
4. Inicie o bot em segundo plano para testar:
   ```bash
   nohup python3 /mnt/Storage/Apps/motioneye/config/lookout.py >/dev/null 2>&1 &
   ```
   Abra o chat do **Lookout** no Telegram e envie `/start`.

---

### Passo 5: Automatizar Boot, Resumo Diário e Limpeza no TrueNAS
Para manter tudo rodando automaticamente após reinicializações e evitar lotar o disco:

1. **Iniciar o Lookout no Boot (`System > Advanced > Init/Shutdown Scripts > Add`):**
   * **Description:** `Iniciar Lookout Bot`
   * **Type:** `Command`
   * **Command:** `nohup python3 /mnt/Storage/Apps/motioneye/config/lookout.py >/dev/null 2>&1 &`
   * **When:** `Post Init`

2. **Resumo Diário às 22h (`System > Advanced > Cron Jobs > Add`):**
   * **Description:** `Lookout - Resumo Diario`
   * **Command:** `python3 /mnt/Storage/Apps/motioneye/config/lookout.py --daily-summary`
   * **Run As User:** `root`
   * **Schedule:** `0 22 * * *` (todos os dias às 22:00)

3. **Limpeza Semanal de Fotos Antigas (`System > Advanced > Cron Jobs > Add`):**
   * **Description:** `Lookout - Limpar Fotos Antigas`
   * **Command:** `find /mnt/Storage/Cameras -type f -mtime +7 -delete && find /mnt/Storage/Cameras -type d -empty -delete`
   * **Run As User:** `root`
   * **Schedule:** `0 3 * * 0` (todo domingo às 03:00, mantendo os últimos 7 dias)

---

## 🛠️ Solução de Problemas Comuns

* **Botão "Tirar foto agora" não envia imagem:** Verifique no arquivo `camera-1.conf` do MotionEye qual é a `stream_port` ativa (`grep stream_port /mnt/Storage/Apps/motioneye/config/camera-1.conf`) e garanta que o **Video Streaming** esteja ativado na interface do MotionEye.
* **Bot não responde aos comandos:** Confirme se o processo está ativo com `pgrep -af lookout.py` e se o `ALLOWED_CHAT` corresponde exatamente ao ID numérico da sua conta do Telegram.
* **Foto do modo Flash sai escura:** Aumente o `time.sleep(2.5)` na função `take_snapshot` do `lookout.py` para `3.5`, dando mais tempo para a lâmpada acender e a webcam recalibrar a exposição.
**
