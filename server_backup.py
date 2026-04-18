#!/usr/bin/env python3
"""
Scriptura BACKUP Server
─────────────────────────────────────────────
Run this on a SECOND machine on the same WiFi network.

HOW IT WORKS:
  • Normally just mirrors state from the PRIMARY server every 2 seconds.
  • If the primary goes offline for 5+ seconds, this server automatically
    becomes ACTIVE and takes over — the overlay/display keep working.
  • When the primary comes back, this server hands control back.

SETUP:
  1. Run server.py on Machine A (primary)  — http://MACHINE_A_IP:8080
  2. Run server_backup.py on Machine B     — http://MACHINE_B_IP:8081
  3. In control.html on either machine, set PRIMARY_IP to Machine A's IP.
  4. Point OBS / display.html at Machine B's IP:8081 as a fallback,
     OR use the auto-redirect: http://MACHINE_B_IP:8081/control.html
     will show Machine B's control panel which auto-promotes when primary dies.

QUICK START (same machine, for testing):
  Run server.py (port 8080) and server_backup.py (port 8081) on the same PC.
"""

from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn
import json, os, threading, time, urllib.request, urllib.error

# ── Config ────────────────────────────────────────────────────────────────────
PRIMARY_HOST = os.environ.get("PRIMARY_HOST", "localhost")   # override with env var
PRIMARY_PORT = int(os.environ.get("PRIMARY_PORT", "8080"))
BACKUP_PORT  = int(os.environ.get("BACKUP_PORT",  "8081"))

SYNC_INTERVAL  = 2.0   # seconds between sync attempts
FAILOVER_AFTER = 5.0   # seconds of silence before promoting to active

# ── Shared state ──────────────────────────────────────────────────────────────
DEFAULT_STATE = {
    "verse": "John 3:16", "visible": True, "translation": "kjv",
    "font": "fancy", "background": "dark", "cardColor": "", "textSize": "large",
    "resolution": "720", "layout": "lower-third",
    "overlayLayout": "lower-third", "displayLayout": "full-screen",
    "cardPosition": None, "isCustom": False, "customTitle": "", "customSubtitle": "",
}

state_lock  = threading.Lock()
state       = dict(DEFAULT_STATE)

# ── Status tracking ───────────────────────────────────────────────────────────
status = {
    "role":           "backup",   # "backup" or "active"
    "primary_up":     False,
    "last_sync":      None,
    "last_sync_ago":  None,
    "sync_count":     0,
    "failover_count": 0,
    "primary_url":    f"http://{PRIMARY_HOST}:{PRIMARY_PORT}",
}
status_lock    = threading.Lock()
last_primary_ok = [0.0]   # mutable so inner func can write


def is_active():
    with status_lock:
        return status["role"] == "active"


def set_role(role):
    with status_lock:
        old = status["role"]
        status["role"] = role
        if role == "active" and old != "active":
            status["failover_count"] += 1
            print(f"\n  🔴 PRIMARY OFFLINE — Backup is now ACTIVE (failover #{status['failover_count']})\n")
        elif role == "backup" and old != "backup":
            print(f"\n  🟢 Primary back online — returning to backup mode\n")


# ── Sync thread: polls primary, copies state ──────────────────────────────────
def sync_loop():
    global state
    while True:
        try:
            url  = f"http://{PRIMARY_HOST}:{PRIMARY_PORT}/api/state"
            req  = urllib.request.Request(url, headers={"User-Agent": "ScripturaBackup/1.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read())

            with state_lock:
                state.update(data)

            last_primary_ok[0] = time.time()

            with status_lock:
                status["primary_up"]    = True
                status["last_sync"]     = time.strftime("%H:%M:%S")
                status["sync_count"]   += 1

            set_role("backup")

        except Exception as e:
            elapsed = time.time() - last_primary_ok[0] if last_primary_ok[0] else FAILOVER_AFTER + 1
            with status_lock:
                status["primary_up"] = False
            if elapsed >= FAILOVER_AFTER:
                set_role("active")

        time.sleep(SYNC_INTERVAL)


# ── HTTP helpers ──────────────────────────────────────────────────────────────
def send_json(handler, data, code=200):
    body = json.dumps(data).encode()
    handler.send_response(code)
    handler.send_header("Content-Type",  "application/json")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def proxy_post(path, body_bytes):
    """Forward a write request to the primary server."""
    try:
        url = f"http://{PRIMARY_HOST}:{PRIMARY_PORT}{path}"
        req = urllib.request.Request(
            url, data=body_bytes,
            headers={"Content-Type": "application/json", "User-Agent": "ScripturaBackup/1.0"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            return json.loads(resp.read()), 200
    except Exception:
        return {"error": "primary_unreachable"}, 503


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def handle_error(self, *a): pass
    def handle(self):
        try: super().handle()
        except Exception: pass

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin",  "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        url = self.path.split("?")[0]

        if url == "/api/state":
            with state_lock:
                s = dict(state)
            with status_lock:
                st = dict(status)
                st["last_sync_ago"] = round(time.time() - last_primary_ok[0], 1) if last_primary_ok[0] else None
            send_json(self, {**s, "_backup_status": st})
            return

        if url == "/api/backup_status":
            with status_lock:
                st = dict(status)
                st["last_sync_ago"] = round(time.time() - last_primary_ok[0], 1) if last_primary_ok[0] else None
            send_json(self, st)
            return

        # Serve local HTML/static files
        super().do_GET()

    def do_POST(self):
        url    = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length", 0))
        raw    = self.rfile.read(length) if length else b"{}"

        try:
            body = json.loads(raw) if raw else {}
        except Exception:
            body = {}

        # Write APIs — if active, apply locally; if backup, proxy to primary
        WRITE_APIS = {
            "/api/verse", "/api/toggle", "/api/hide", "/api/font",
            "/api/background", "/api/textSize", "/api/layout",
            "/api/overlayLayout", "/api/displayLayout",
            "/api/resolution", "/api/position", "/api/cardColor",
            "/api/cardOpacity", "/api/cardFade", "/api/style",
            "/api/logoBrightness", "/api/settings",
        }

        if url in WRITE_APIS:
            if is_active():
                # We ARE the server — apply locally
                with state_lock:
                    _apply_local(url, body)
                send_json(self, {"ok": True, "source": "backup_active"})
            else:
                # Forward to primary
                result, code = proxy_post(url, raw)
                send_json(self, result, code)
            return

        send_json(self, {"error": "not found"}, 404)


def _apply_local(path, body):
    """Apply a write operation directly to local state (when backup is active)."""
    global state
    if path == "/api/verse":
        for k in ("verse","translation","isCustom","customTitle","customSubtitle"):
            if k in body: state[k] = body[k]
        state["visible"] = True
    elif path == "/api/toggle":
        state["visible"] = not state["visible"]
    elif path == "/api/hide":
        state["visible"] = False
    elif path == "/api/font":
        if "font" in body: state["font"] = body["font"]
    elif path == "/api/background":
        if "background" in body: state["background"] = body["background"]
    elif path == "/api/textSize":
        if "textSize" in body: state["textSize"] = body["textSize"]
    elif path == "/api/layout":
        if "layout" in body: state["layout"] = body["layout"]
    elif path == "/api/overlayLayout":
        if "layout" in body: state["overlayLayout"] = body["layout"]
    elif path == "/api/displayLayout":
        if "layout" in body: state["displayLayout"] = body["layout"]
    elif path == "/api/resolution":
        if "resolution" in body: state["resolution"] = body["resolution"]
    elif path == "/api/cardColor":
        if "color" in body: state["cardColor"] = body["color"]
    elif path == "/api/position":
        state["cardPosition"] = body.get("position")


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print(f"""
  ✦ Scriptura BACKUP Server
  ─────────────────────────────────────────────────
  Backup port  : http://localhost:{BACKUP_PORT}
  Watching     : http://{PRIMARY_HOST}:{PRIMARY_PORT}  (primary)

  Status       : STANDBY — syncing from primary every {SYNC_INTERVAL}s
  Failover     : Takes over after {FAILOVER_AFTER}s of primary silence

  To set primary IP:  set PRIMARY_HOST=192.168.x.x before running
  Example:  PRIMARY_HOST=192.168.1.10 python server_backup.py

  Press Ctrl+C to stop.
""")

    # Start sync thread
    t = threading.Thread(target=sync_loop, daemon=True)
    t.start()

    # Give first sync a moment
    time.sleep(0.5)

    server = ThreadedHTTPServer(("0.0.0.0", BACKUP_PORT), Handler)
    server.serve_forever()
