# Deploying Portmemo behind Caddy + Cloudflare Tunnel

Portmemo speaks plain HTTP and binds `127.0.0.1` by default. The deployment pattern used on the
shared server (same as Engram) is:

```text
Internet -> Cloudflare quick/named tunnel (HTTPS) -> Caddy on 127.0.0.1:8084 (Basic Auth)
         -> Portmemo on 127.0.0.1:8795 (single worker)
```

Existing services keep their own ports; Portmemo uses `8084` (Caddy) and `8795` (app).

## Steps

```bash
git clone https://github.com/michaelatamuk/portmemo.git ~/portmemo
cd ~/portmemo
python3.12 -m venv .venv
.venv/bin/python -m pip install .
```

`~/Caddyfile.portmemo` (use the same `basic_auth` user/hash as the other sites in `~/Caddyfile` so
the web login is shared; `/mcp` skips Basic Auth because MCP clients must send
`Authorization: Bearer <Portmemo token>` themselves):

```caddyfile
{
    admin off
    auto_https off
}

:8084 {
    bind 127.0.0.1

    @mcp path /mcp /mcp/*
    handle @mcp {
        reverse_proxy 127.0.0.1:8795 {
            header_up Host {upstream_hostport}
        }
    }

    handle {
        basic_auth {
            michael <same-bcrypt-hash-as-~/Caddyfile>
        }
        reverse_proxy 127.0.0.1:8795 {
            header_up Host {upstream_hostport}
        }
    }
}
```

```bash
nohup ~/.local/bin/caddy run --config ~/Caddyfile.portmemo --adapter caddyfile >> ~/caddy-portmemo.log 2>&1 &
echo $! > ~/caddy-portmemo.pid

nohup ~/.local/bin/cloudflared tunnel --url http://127.0.0.1:8084 --no-autoupdate > ~/portmemo-tunnel.log 2>&1 &
echo $! > ~/portmemo-tunnel.pid
# wait for https://<random>.trycloudflare.com in ~/portmemo-tunnel.log, save it to ~/portmemo-url.txt
```

Start the app with the public origin allowed for browser writes:

```bash
url=$(cat ~/portmemo-url.txt)
host=${url#https://}
PORTMEMO_HOME=$HOME/.portmemo \
PORTMEMO_ALLOWED_HOSTS="127.0.0.1,localhost,$host" \
PORTMEMO_ALLOWED_ORIGINS="$url" \
nohup ~/portmemo/.venv/bin/portmemo serve --host 127.0.0.1 --port 8795 > ~/portmemo-service.log 2>&1 &
echo $! > ~/portmemo.pid
```

Because Caddy forwards `Host: 127.0.0.1:8795` upstream, the app's Host allowlist accepts it; the
public origin in `PORTMEMO_ALLOWED_ORIGINS` is still needed for CSRF Origin checks on writes.

## Restart helper

`deploy/portmemo-start.sh` is idempotent: it keeps a live quick-tunnel URL, starts Caddy only when
`:8084` is not listening, restarts the app with the current tunnel origin and prints the URL. After
a reboot it starts a new tunnel, updates `~/portmemo-url.txt` and reconfigures the app origin:

```bash
bash ~/portmemo/deploy/portmemo-start.sh
```

## Verify

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://$host/                    # 401 (Basic Auth)
curl -s -u "michael:<password>" https://$host/api/health                   # 200
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://$host/mcp         # 401 (MCP bearer)
```

## Notes and limits

- Quick tunnels (`trycloudflare.com`) get a new random hostname when `cloudflared` restarts; the
  quick tunnel process must stay alive and the app's `PORTMEMO_ALLOWED_ORIGINS` must be updated if
  the URL changes. Use a named tunnel + DNS for a stable address.
- Web login shares the Caddy Basic Auth credential of the sibling sites. MCP tokens are separate,
  read-only, bound to one transfer, hashed at rest and sent only to `Authorization: Bearer`.
- `nohup` processes are not systemd units; after a reboot restart Caddy, the tunnel (new URL), and
  the app with the updated origin. A future improvement is a small start script/service.
- Never expose the app without Caddy Basic Auth (web) and MCP bearer tokens (`/mcp`). The optional
  AI endpoint is off by default and does not bypass this setup.
- Transfers and state live on the server in `~/.portmemo`; `/api/export?format=json` and encrypted
  backup download are available behind the web login.
