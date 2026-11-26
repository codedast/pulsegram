<div align="center">

# 💓 Pulsegram

**Your server's heartbeat, in Telegram.**

A tiny self-hosted monitor for Linux servers. Pulsegram tells you three times a day that your server is alive,
alerts you when something changes, and checks from your server's IP whether Google, AI services
(Western and Chinese) and messengers are reachable.

English · [فارسی](README.fa.md)

</div>

---

## Contents

- [Why](#why)
- [What it checks](#what-it-checks)
- [Install (one line)](#install-one-line)
- [Create the Telegram bot](#create-the-telegram-bot)
- [Using the bot](#using-the-bot)
- [Configuration](#configuration)
- [Commands](#commands)
- [How it works](#how-it-works)
- [Status icons](#status-icons)
- [Limits — read this](#limits--read-this)
- [Security & privacy](#security--privacy)
- [Update](#update)
- [Uninstall](#uninstall)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Support](#support)
- [License](#license)

---

## Why

If a server dies at night, you usually find out when a user complains.
Pulsegram sends a short "I'm alive" report at fixed times. **If the report does not arrive, the server is down.**
Everything else (alerts, reachability checks, speed tests) is built on top of that simple idea.

## What it checks

| Area | Details |
|---|---|
| 🛰 Watched items | Any systemd services and ports you list (e.g. `nginx`, `443`, `443/udp`) — checked every 3 minutes |
| 🌐 Internet | Packet loss and latency to `1.1.1.1` and `8.8.8.8`, DNS resolution time |
| 🔌 Power history | When the server started, how long it was down before, clean shutdown or sudden stop |
| 📈 Resources | CPU, RAM, disk, load, traffic today / this month (via `vnstat`) |
| 🔎 Google | Search, Gmail, Accounts, YouTube, Gemini, AI Studio, NotebookLM, Vertex AI, Gemini API |
| 🤖 Western AI | ChatGPT, OpenAI API, Claude, Claude API, Copilot, Perplexity, Grok, Mistral, Meta AI |
| 🐉 Chinese AI | DeepSeek, DeepSeek API, Qwen, Tongyi, Kimi, Doubao, Zhipu GLM, ERNIE, MiniMax, Hailuo |
| 💬 Messengers | Telegram, WhatsApp, Signal, Discord, Viber, WeChat, VK, Max, Bale, Eitaa, Rubika, Soroush Plus |
| 🇮🇷 Iran | MCI, Irancell, Digikala, Aparat, Divar, Snapp — connect time from your server |
| 🏷 IP reputation | Country that Google / Cloudflare / ipinfo see for your IP, 5 DNS blacklists |
| 🔐 Security | TLS certificate expiry, successful & failed SSH logins (24h), pending (security) updates |
| 🚀 Speed | Download / upload to Cloudflare — **only when you press the button** |

For every service it records: status, reason (region limit, captcha, bot challenge, HTTP code…),
HTTP code, connect time, total time and the final host after redirects.

## Install (one line)

Requirements: a Linux server with **systemd** and **root** access
(Debian, Ubuntu, RHEL / Rocky / Alma / Fedora, Arch). Python 3.9+ is installed automatically.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/codedast/pulsegram/main/install.sh)
```

The installer:

1. installs `python3`, `curl`, `ping`, `openssl` and `vnstat`;
2. puts the program at `/usr/local/bin/pulsegram`;
3. asks for a language (English / فارسی) and a timezone;
4. asks for your bot token and pairs the bot with your Telegram account;
5. starts the timers and the button service.

<details>
<summary>Non-interactive install (automation, cloud-init)</summary>

```bash
curl -fsSL https://raw.githubusercontent.com/codedast/pulsegram/main/install.sh -o install.sh
sudo PULSEGRAM_TOKEN='123456:ABC...' PULSEGRAM_CHAT=123456789 \
     PULSEGRAM_LANG=en PULSEGRAM_TZ=Europe/London bash install.sh
```

`PULSEGRAM_CHAT` is your numeric Telegram user id (ask `@userinfobot`). Press **START** in your bot once,
otherwise Telegram will not let the bot message you.
</details>

## Create the Telegram bot

1. Open [@BotFather](https://t.me/BotFather) → send `/newbot` → choose a name and a username.
2. Copy the token it gives you (looks like `123456789:AA...`). **Never share it.**
3. Paste it into the installer (input is hidden).
4. The installer prints a link like `https://t.me/your_bot?start=a1b2c3`. Open it and press **START**.
5. You get "Pulsegram is active" in Telegram. Done.

Use a **new** bot just for Pulsegram. If the same token is used by another program at the same time,
the buttons stop working (Telegram error `409`).

## Using the bot

| Button | What you get |
|---|---|
| 💓 Get pulse | Fresh full scan (15–30 s) |
| 🔎 Google | Every Google service with full details |
| 🤖 AI | Western and Chinese AI services with full details |
| 💬 Messengers | All messengers |
| 🇮🇷 Iran | Iranian services and connect times |
| 🚀 Speed | Speed test (~70 MB, at most once a minute) |
| 🔐 Security | Certificates, SSH logins, updates, blacklists |
| 🔌 Power | Power-on history |
| 🌐 فارسی / English | Switch language |

`/start` and `/pulse` also return a fresh report. Only **your** Telegram account gets answers;
messages from anyone else are ignored.

Automatic messages:

- **Daily reports** at `09:00`, `15:00`, `21:00` (your timezone, configurable).
- **Change alerts** every 15 minutes: when anything changes state, confirmed in two scans in a row
  to avoid false alarms (so an alert can take up to ~30 minutes).
- **Down alerts** for your watched services/ports, checked every 3 minutes, with a 20-second re-check.
- **Boot notice** one minute after the server starts, with how long it was down.

## Configuration

File: `/etc/pulsegram/config.json` (readable by root only). After editing run `sudo pulsegram timers`.

```json
{
 "lang": "en",
 "tz": "Europe/London",
 "report_times": ["09:00", "15:00", "21:00"],
 "scan_minutes": 15,
 "watch_units": ["nginx", "x-ui"],
 "watch_ports": ["443", "8443", "443/udp"],
 "tls_hosts": ["example.com"],
 "thresholds": {"mem": 90, "disk": 85, "cpu": 90, "load": 3.0},
 "token": "…",
 "chat": 123456789
}
```

| Key | Meaning |
|---|---|
| `lang` | `en` or `fa` |
| `tz` | IANA timezone for reports and times, e.g. `Asia/Tehran` |
| `report_times` | Daily report times (`HH:MM`, any number) |
| `scan_minutes` | Full scan interval |
| `watch_units` | systemd services that must be running |
| `watch_ports` | Local ports that must be open; add `/udp` for UDP |
| `tls_hosts` | Domains whose certificate expiry is checked (Let's Encrypt certs in `/etc/letsencrypt` are found automatically) |
| `thresholds` | Resource limits (%) that trigger a warning |

## Commands

```bash
sudo pulsegram status       # full report in the terminal (no Telegram)
sudo pulsegram report       # send a report now
sudo pulsegram speed        # speed test in the terminal
sudo pulsegram lang fa      # switch to Persian (or: en)
sudo pulsegram setup        # connect a different bot
sudo pulsegram timers       # apply config changes
sudo pulsegram uninstall    # remove everything
pulsegram version
```

Logs:

```bash
journalctl -u 'pulsegram*' -n 50 --no-pager
```

## How it works

One Python file, no third-party packages. systemd runs it:

| Unit | When | Job |
|---|---|---|
| `pulsegram-report.timer` | your report times | scan + send report |
| `pulsegram-scan.timer` | every 15 min | scan + change alerts |
| `pulsegram-watch.timer` | every 3 min | watched services / ports |
| `pulsegram-boot.timer` | 60 s after boot | boot notice |
| `pulsegram-listen.service` | always | Telegram buttons (long polling, ~15 MB RAM) |

Each service is fetched with `curl` like a normal browser (Chrome user-agent), up to 5 redirects,
15-second timeout, 8 checks in parallel. A full scan takes about 15–30 seconds.
State lives in `/var/lib/pulsegram`.

Power history comes from the systemd journal. The installer creates `/var/log/journal`
so the journal survives reboots; without it only the current boot is known.

## Status icons

| Icon | Meaning |
|---|---|
| ✅ | Reachable (API endpoints answering `401`/`404` also count: the server is there, it just wants a key) |
| 🟡 | Answered, but with a bot challenge (Cloudflare), Google captcha or `403`/`429` |
| 🟠 | The page says the service is not available in this country / region |
| ❌ | No connection (DNS failure, refused, timeout, TLS error) |

## Limits — read this

- **A dead server cannot send messages.** A full outage shows up as a *missing* report or an unanswered
  button, not as an alert. For instant outage alerts add an external monitor (e.g. UptimeRobot) as well.
- **"Reachable" ≠ "usable".** Pulsegram never logs in. A page that opens may still refuse your account,
  ask for payment, or limit features by region.
- **Bot challenges are not outages.** Claude, Perplexity, Mistral and others often block automated requests
  with a Cloudflare challenge but open fine in a real browser. They are shown as 🟡.
- **Iran checks run from your server**, not from inside Iran. They do not show filtering inside Iran,
  and some Iranian sites answer from CDN nodes abroad.
- **Region results depend on how services geolocate your IP**, which can differ from where the server is
  (Pulsegram shows what Google, Cloudflare and ipinfo think).
- The speed test measures the server's own link to Cloudflare, not your users' speed.

## Security & privacy

- The token is stored only in `/etc/pulsegram/config.json` with mode `600`, never in logs or messages.
- The bot only answers the Telegram account that paired it.
- Pulsegram opens **no ports**. It only makes outgoing HTTPS requests.
- No telemetry. The only third parties contacted are the services being checked, Telegram,
  Cloudflare (speed test, IP info), ipinfo.io and DNS blacklists.
- Successful SSH login IPs are included in the Security message — in your private chat only.
- The button service runs with systemd hardening (`ProtectSystem=strict`, `NoNewPrivileges`, memory limit).

## Update

Run the installer again. Your settings and bot are kept.

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/codedast/pulsegram/main/install.sh)
```

## Uninstall

```bash
sudo pulsegram uninstall
```

Removes the program, config, state and systemd units. `vnstat` and `/var/log/journal` are left in place.

## Troubleshooting

| Problem | Fix |
|---|---|
| No message after setup | Did you press **START** in the bot? Run `sudo pulsegram report` and read the error |
| `Telegram error 401` / `404` | Wrong token — `sudo pulsegram setup` |
| `Telegram error 400` / `403` | Wrong chat id, or you blocked the bot / never pressed START |
| `Telegram error 409` | The same bot is used by another program — use a dedicated bot |
| Buttons do nothing | `systemctl status pulsegram-listen` and `journalctl -u pulsegram-listen -n 30` |
| Traffic shows `—` | `vnstat` needs a few minutes after install to collect data |
| Power history is short | It starts when `/var/log/journal` exists (created by the installer) |
| Telegram is blocked on the server | Pulsegram cannot report — the server must reach `api.telegram.org` |

## FAQ

**Does it need a VPN panel?** No. It is a general monitor. If you run one (e.g. 3x-ui),
list its service and ports in `watch_units` / `watch_ports`.

**How much does it cost the server?** ~15 MB RAM for the button service; a scan uses a few seconds of CPU and
a few MB of traffic. The speed test (~70 MB) runs only when you ask.

**Can I add my own services?** Yes — edit the `SV` table at the top of `/usr/local/bin/pulsegram`
(it is plain Python). Note that re-running the installer overwrites the program.

**Can several servers use one bot?** Not at the same time — use one bot per server.

## Support

For support, or to buy a server / VPN, message **[@mehrzero](https://t.me/mehrzero)** on Telegram.

Bugs and ideas: [open an issue](https://github.com/codedast/pulsegram/issues).

## License

[MIT](LICENSE)
