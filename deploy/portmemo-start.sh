#!/usr/bin/env bash
# Start/restart Portmemo behind the shared Caddy + Cloudflare quick-tunnel pattern.
# Idempotent: keeps a live tunnel URL, restarts Caddy only if :8084 is not listening, restarts the app.
set -euo pipefail

HOME_DIR="${HOME:?}"
APP_DIR="${PORTMEMO_DEPLOY_DIR:-$HOME_DIR/portmemo}"
APP_PORT="${PORTMEMO_DEPLOY_PORT:-8795}"
CADDY_PORT="${PORTMEMO_CADDY_PORT:-8084}"
CADDY_BIN="${CADDY_BIN:-$HOME_DIR/.local/bin/caddy}"
CLOUDFLARED_BIN="${CLOUDFLARED_BIN:-$HOME_DIR/.local/bin/cloudflared}"
CADDYFILE="$HOME_DIR/Caddyfile.portmemo"
URL_FILE="$HOME_DIR/portmemo-url.txt"
LOG_DIR="$HOME_DIR"

if [ ! -f "$CADDYFILE" ]; then
    echo "Missing $CADDYFILE (copy the example from deploy/cloudflared.md and use the shared basic_auth hash)." >&2
    exit 1
fi
if [ ! -x "$APP_DIR/.venv/bin/portmemo" ]; then
    echo "Missing $APP_DIR/.venv/bin/portmemo; clone the repo and pip install it first." >&2
    exit 1
fi

# Keep a live quick tunnel and its URL; start a new tunnel only when none is running.
tunnel_alive=0
if [ -f "$HOME_DIR/portmemo-tunnel.pid" ] && kill -0 "$(cat "$HOME_DIR/portmemo-tunnel.pid")" 2>/dev/null && [ -s "$URL_FILE" ]; then
    tunnel_alive=1
fi
if [ "$tunnel_alive" -eq 0 ]; then
    if [ -f "$HOME_DIR/portmemo-tunnel.pid" ]; then
        kill "$(cat "$HOME_DIR/portmemo-tunnel.pid")" 2>/dev/null || true
        sleep 0.5
    fi
    nohup "$CLOUDFLARED_BIN" tunnel --url "http://127.0.0.1:$CADDY_PORT" --no-autoupdate > "$LOG_DIR/portmemo-tunnel.log" 2>&1 &
    echo $! > "$HOME_DIR/portmemo-tunnel.pid"
    url=""
    for _ in $(seq 1 35); do
        url=$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG_DIR/portmemo-tunnel.log" | head -1 || true)
        [ -n "$url" ] && break
        sleep 1
    done
    if [ -z "$url" ]; then
        echo "cloudflared did not print a trycloudflare URL; see $LOG_DIR/portmemo-tunnel.log" >&2
        exit 1
    fi
    echo "$url" > "$URL_FILE"
fi
url=$(cat "$URL_FILE")
host=${url#https://}

# Caddy: start only when the site port is not already listening (reload = stop the pid we own).
if ! ss -ltn 2>/dev/null | grep -qE "[:.]${CADDY_PORT}[[:space:]]"; then
    nohup "$CADDY_BIN" run --config "$CADDYFILE" --adapter caddyfile >> "$LOG_DIR/caddy-portmemo.log" 2>&1 &
    echo $! > "$HOME_DIR/caddy-portmemo.pid"
    sleep 1.2
fi

# Restart the app with the current tunnel origin so CSRF checks accept browser writes.
if [ -f "$HOME_DIR/portmemo.pid" ]; then
    kill "$(cat "$HOME_DIR/portmemo.pid")" 2>/dev/null || true
fi
(command -v fuser >/dev/null 2>&1 && fuser -k -9 "${APP_PORT}/tcp" >/dev/null 2>&1) || true
sleep 0.7
PORTMEMO_HOME="${PORTMEMO_HOME:-$HOME_DIR/.portmemo}" \
PORTMEMO_ALLOWED_HOSTS="127.0.0.1,localhost,$host" \
PORTMEMO_ALLOWED_ORIGINS="$url" \
PORTMEMO_HOST=127.0.0.1 PORTMEMO_PORT="$APP_PORT" \
nohup "$APP_DIR/.venv/bin/portmemo" serve --host 127.0.0.1 --port "$APP_PORT" > "$LOG_DIR/portmemo-service.log" 2>&1 &
echo $! > "$HOME_DIR/portmemo.pid"
sleep 3

code_noauth=$(curl -s -m 5 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$CADDY_PORT/" || true)
code_local=$(curl -s -m 5 -H "Host: 127.0.0.1:$APP_PORT" -o /dev/null -w '%{http_code}' "http://127.0.0.1:$APP_PORT/api/health" || true)
echo "Portmemo restarted: $url (caddy_noauth=$code_noauth app_health=$code_local)"
