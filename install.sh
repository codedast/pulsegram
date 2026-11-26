#!/usr/bin/env bash
# Pulsegram installer
#   bash <(curl -fsSL https://raw.githubusercontent.com/codedast/pulsegram/main/install.sh)
# Non-interactive:
#   PULSEGRAM_TOKEN=... PULSEGRAM_CHAT=... PULSEGRAM_LANG=fa bash install.sh
set -euo pipefail

REPO_RAW="${PULSEGRAM_RAW:-https://raw.githubusercontent.com/codedast/pulsegram/main}"
BIN=/usr/local/bin/pulsegram

say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "run as root, e.g.  sudo bash install.sh"
command -v systemctl >/dev/null && [ -d /run/systemd/system ] || die "systemd is required"

say "Installing dependencies"
if command -v apt-get >/dev/null; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq python3 curl iputils-ping openssl iproute2 >/dev/null
  apt-get install -y -qq vnstat >/dev/null 2>&1 || true
elif command -v dnf >/dev/null; then
  dnf install -y -q python3 curl iputils openssl iproute >/dev/null
  dnf install -y -q vnstat >/dev/null 2>&1 || true
elif command -v yum >/dev/null; then
  yum install -y -q python3 curl iputils openssl iproute >/dev/null
  yum install -y -q vnstat >/dev/null 2>&1 || true
elif command -v pacman >/dev/null; then
  pacman -Sy --noconfirm --needed python curl iputils openssl iproute2 vnstat >/dev/null
else
  die "unsupported package manager; install python3, curl, ping and openssl yourself, then re-run"
fi
command -v vnstat >/dev/null && systemctl enable --now vnstat >/dev/null 2>&1 || true
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || die "Python 3.9+ is required"

say "Downloading Pulsegram"
tmp=$(mktemp)
if [ -n "${PULSEGRAM_SRC:-}" ]; then cp "$PULSEGRAM_SRC" "$tmp"
else curl -fsSL "$REPO_RAW/pulsegram.py" -o "$tmp"; fi
python3 -m py_compile "$tmp" || die "downloaded file is not valid"
install -m 755 "$tmp" "$BIN"; rm -f "$tmp"
rm -rf "$(dirname "$BIN")/__pycache__"

# keep power-on history across reboots (journald stores logs on disk when this folder exists)
if [ ! -d /var/log/journal ]; then
  mkdir -p /var/log/journal && systemd-tmpfiles --create --prefix /var/log/journal >/dev/null 2>&1 || true
  systemctl restart systemd-journald 2>/dev/null || true
fi

if [ -f /etc/pulsegram/config.json ] && [ -z "${PULSEGRAM_TOKEN:-}" ]; then
  say "Existing setup found, keeping it (run 'pulsegram setup' to change the bot)"
else
  say "Connecting your Telegram bot"
  "$BIN" setup
fi

say "Starting services"
"$BIN" timers >/dev/null

cat <<'EOF'

  ✅ Pulsegram is installed.

  pulsegram status      full report in this terminal
  pulsegram report      send a report to Telegram
  pulsegram lang fa     فارسی   |   pulsegram lang en   English
  pulsegram uninstall   remove everything

  Settings: /etc/pulsegram/config.json  (then run: pulsegram timers)
  Support / servers / VPN: https://t.me/mehrzero
EOF
