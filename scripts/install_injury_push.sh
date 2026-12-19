#!/usr/bin/env bash
# Run on the computer that will send notifications.
set -eu
umask 077
cd "$(dirname "$0")/.."
[[ -x .venv/bin/python ]] || { echo "Set up .venv first"; exit 1; }
case "$*" in
  "") ;;
  --refresh) gh auth status >/dev/null 2>&1 || { echo "Configure gh first"; exit 1; } ;;
  *) echo "Usage: bash scripts/install_injury_push.sh [--refresh]"; exit 2 ;;
esac
units="$HOME/.config/systemd/user"
config="$HOME/.config/streamer/injury-push.env"
mkdir -p "$units" "$(dirname "$config")"
if [[ ! -e "$config" ]]; then
    .venv/bin/python -c 'import secrets, sys
with open(sys.argv[1], "x") as f:
    f.write("STREAMER_NTFY_TOPIC=" + secrets.token_hex(24) + "\n")' "$config"
fi
chmod 600 "$config"
cat > "$units/streamer-injury-push.service" <<UNIT
[Unit]
Description=Check Streamers injury decisions

[Service]
Type=oneshot
UMask=0077
WorkingDirectory=${PWD//%/%%}
EnvironmentFile=%h/.config/streamer/injury-push.env
ExecStart=/usr/bin/env .venv/bin/python scripts/injury_push.py --send $*
UNIT
cat > "$units/streamer-injury-push.timer" <<'UNIT'
[Unit]
Description=Check Streamers every two minutes

[Timer]
OnStartupSec=30s
OnUnitActiveSec=2min
AccuracySec=5s

[Install]
WantedBy=timers.target
UNIT
systemctl --user daemon-reload
echo "Subscribe in ntfy using the topic in ~/.config/streamer/injury-push.env"
echo "Then run systemctl --user enable --now streamer-injury-push.timer"
