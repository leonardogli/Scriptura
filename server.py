#!/usr/bin/env python3
"""
Scriptura Server v3  (formerly Christ City Topaz / Aquamarine)
Run this file, then open http://localhost:8080/control.html
"""

from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn
import json, os, threading, errno

# Maximum request body size (10 MB) — prevents memory exhaustion from huge uploads
MAX_BODY_BYTES = 10 * 1024 * 1024

# ── Always bind to all interfaces so network devices can connect ────────────
# No restart needed — just open the IP shown in the terminal on any device.
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
BIND_HOST = "0.0.0.0"

# ── When running as packaged Electron app, use the writable userData dir ────
# Electron sets SCRIPTURA_DATA to app.getPath('userData') so state.json and
# config.json are written there, not inside the read-only app bundle.
_data_dir = os.environ.get("SCRIPTURA_DATA", os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(_data_dir, "config.json")

import socket
def get_lan_ip():
    """Return the machine's LAN IP (the one other devices on the same WiFi use)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

LAN_IP = get_lan_ip()

state_lock   = threading.Lock()
sse_lock     = threading.Lock()
sse_clients  = []          # list of open SSE response sockets (display/overlay/stage)
ctrl_lock    = threading.Lock()
ctrl_clients = []          # list of open SSE response sockets (control panel)

STATE_FILE = os.path.join(_data_dir, "state.json")

# ── Default state ──────────────────────────────────────────────────────────
DEFAULT_STATE = {
    "verse":         "John 3:16",
    "visible":       True,
    "translation":   "kjv",
    "font":          "modern",
    "displayFont":   "",
    "background":    "dark",
    "cardColor":     "",
    "textSize":      "large",
    "titleSize":     "medium",
    "resolution":    "720",
    "layout":        "lower-third",
    "overlayLayout": "lower-third",
    "displayLayout": "full-screen",
    "displayImage":  {"active": False, "image": "", "caption": ""},
    "displayVideo":  {"active": False, "video": "", "caption": "", "loop": True, "muted": True},
    "cardPosition":  None,
    "isCustom":      False,
    "customTitle":   "",
    "customSubtitle":"",
    "customImage":   "",
    "verseHtml":      "",
    "overlayVisible": True,
    "displayVisible": True,
    "stageVisible":   True,
    "textShadow":    False,
    "textOutline":   False,
    "countdown":     {"seconds": 0, "running": False, "startedAt": None},
    "stageMessage":  "",
    "blackout":      "off",
    "ccli":          {"enabled": False, "text": ""},
    "operatorNotes": "",
    "chordChart":    "",
    "customSlide":   None,
    "autoAdvance":   0,
}

def load_state():
    """Load persisted state from disk, falling back to defaults."""
    import time as _time
    try:
        with open(STATE_FILE) as f:
            saved = json.load(f)
        merged = dict(DEFAULT_STATE)
        merged.update(saved)
        # If a countdown was running when the server stopped, recompute remaining time
        cd = merged.get("countdown", {})
        if cd.get("running") and cd.get("startedAt"):
            elapsed = _time.time() - cd["startedAt"]
            remaining = max(0, cd.get("seconds", 0) - int(elapsed))
            cd["seconds"]   = remaining
            cd["running"]   = False
            cd["startedAt"] = None
            merged["countdown"] = cd
        return merged
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULT_STATE)

def save_state():
    """Persist current state to disk atomically (called inside state_lock)."""
    try:
        tmp_path = STATE_FILE + ".tmp"
        with open(tmp_path, "w") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp_path, STATE_FILE)   # atomic on all major OSes
    except Exception as e:
        print(f"  ⚠ Could not save state: {e}")

def broadcast_sse():
    """Push current state to all connected SSE clients."""
    with state_lock:
        payload = "data: " + json.dumps(state) + "\n\n"
    payload_bytes = payload.encode()
    dead = []
    with sse_lock:
        for wfile in sse_clients:
            try:
                wfile.write(payload_bytes)
                wfile.flush()
            except Exception:
                dead.append(wfile)
        for wfile in dead:
            sse_clients.remove(wfile)
            try: wfile.close()
            except Exception: pass

def broadcast_ctrl():
    """Push current state to control panel SSE clients."""
    with state_lock:
        payload = "data: " + json.dumps(state) + "\n\n"
    payload_bytes = payload.encode()
    dead = []
    with ctrl_lock:
        for wfile in ctrl_clients:
            try:
                wfile.write(payload_bytes)
                wfile.flush()
            except Exception:
                dead.append(wfile)
        for wfile in dead:
            ctrl_clients.remove(wfile)
            try: wfile.close()
            except Exception: pass

state = load_state()


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads  = True
    block_on_close  = False   # don't wait for SSE threads on shutdown


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Silence request logs

    def handle_error(self, request, client_address):
        pass  # Silenced — real errors surface via handle() below

    def handle(self):
        try:
            super().handle()
        except OSError as e:
            # Silently ignore expected client-disconnect errors (WinError 10053, ECONNRESET, EPIPE)
            if e.errno not in (errno.ECONNRESET, errno.EPIPE, 10053):
                raise

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        if self.path == "/api/serverinfo":
            self.send_json({"lan_ip": LAN_IP, "port": 8080})

        elif self.path.startswith("/api/state"):
            with state_lock:
                snapshot = dict(state)
            self.send_json(snapshot)

        elif self.path.startswith("/api/control-events"):
            # SSE for control panel — real-time state push after every action
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            # Set socket timeout so dead clients are detected within one heartbeat cycle
            try:
                self.connection.settimeout(25)
            except Exception:
                pass
            with state_lock:
                initial = "data: " + json.dumps(state) + "\n\n"
            stop = threading.Event()
            try:
                self.wfile.write(initial.encode())
                self.wfile.flush()
                with ctrl_lock:
                    ctrl_clients.append(self.wfile)
                while not stop.wait(20):   # returns True immediately if set, else waits 20s
                    self.wfile.write(b": heartbeat\n\n")
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                with ctrl_lock:
                    if self.wfile in ctrl_clients:
                        ctrl_clients.remove(self.wfile)

        elif self.path.startswith("/api/events"):
            # Server-Sent Events — keep connection open and stream state changes
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            try:
                self.connection.settimeout(20)
            except Exception:
                pass
            with state_lock:
                initial = "data: " + json.dumps(state) + "\n\n"
            stop = threading.Event()
            try:
                self.wfile.write(initial.encode())
                self.wfile.flush()
                with sse_lock:
                    sse_clients.append(self.wfile)
                while not stop.wait(15):
                    self.wfile.write(b": heartbeat\n\n")
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                with sse_lock:
                    if self.wfile in sse_clients:
                        sse_clients.remove(self.wfile)

        elif self.path.startswith("/custom_font"):
            # Serve uploaded custom font file
            base_dir = os.path.dirname(os.path.abspath(__file__))
            # Find any custom_font.* file
            font_file = None
            for ext in ["woff2", "woff", "ttf", "otf"]:
                candidate = os.path.join(base_dir, f"custom_font.{ext}")
                if os.path.isfile(candidate):
                    font_file = candidate
                    break
            if font_file:
                mime_map = {"woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf", "otf": "font/otf"}
                ext = font_file.rsplit(".", 1)[-1]
                mime = mime_map.get(ext, "application/octet-stream")
                with open(font_file, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_json({"error": "No custom font uploaded"}, 404)

        else:
            super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_BODY_BYTES:
            self.send_json({"error": "Request body too large"}, 413)
            return
        try:
            body = json.loads(self.rfile.read(length)) if length else {}
            if not isinstance(body, dict):
                self.send_json({"error": "Body must be a JSON object"}, 400)
                return
        except (json.JSONDecodeError, ValueError):
            self.send_json({"error": "Invalid JSON"}, 400)
            return

        # Mutate state under lock, then send response and broadcast outside the lock
        try:
            response = self._handle_post(body)
        except Exception as e:
            print(f"  ⚠ Internal error: {e}")
            response = None
        if response is None:
            response = ({"error": "internal error — unhandled route"}, 500)
        self.send_json(response[0], response[1])
        if response[1] == 200:
            broadcast_sse()
            broadcast_ctrl()

    def _handle_post(self, body):
        """Mutates state under lock, returns (response_data, status_code)."""
        with state_lock:

            if self.path == "/api/verse":
                state["verse"]         = str(body.get("verse", state["verse"]))
                state["translation"]   = str(body.get("translation", state.get("translation", "kjv")))
                state["isCustom"]      = bool(body.get("isCustom", False))
                state["customTitle"]   = str(body.get("customTitle", ""))
                state["customSubtitle"]= str(body.get("customSubtitle", ""))
                state["customImage"]   = str(body.get("customImage", ""))
                state["verseHtml"]     = str(body.get("verseHtml", ""))  # formatted HTML from preview
                state["visible"]       = True
                if state["isCustom"]:
                    print(f"  ✦ Custom message → {state['customTitle']}: {state['customSubtitle']}")
                else:
                    print(f"  ✦ Verse updated → {state['verse']}  [{state['translation'].upper()}]")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/toggle":
                state["visible"] = not state["visible"]
                state["overlayVisible"] = state["visible"]
                state["displayVisible"] = state["visible"]
                print(f"  ✦ Overlay {'shown' if state['visible'] else 'hidden'}")
                save_state()
                return ({"visible": state["visible"]}, 200)

            elif self.path == "/api/hide":
                state["visible"] = False
                state["overlayVisible"] = False
                state["displayVisible"] = False
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/blackout":
                mode = str(body.get("mode", "off"))  # "black", "white", "off"
                state["blackout"] = mode
                print(f"  ❆ Blackout → {mode}")
                save_state()
                return ({"ok": True, "mode": mode}, 200)

            elif self.path == "/api/overlayVisible":
                state["overlayVisible"] = bool(body.get("visible", True))
                print(f"  ✦ OBS overlay {'shown' if state['overlayVisible'] else 'hidden'}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/displayVisible":
                state["displayVisible"] = bool(body.get("visible", True))
                print(f"  ✦ Room display {'shown' if state['displayVisible'] else 'hidden'}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/stageVisible":
                state["stageVisible"] = bool(body.get("visible", True))
                print(f"  ✦ Stage display {'shown' if state['stageVisible'] else 'hidden'}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/resolution":
                state["resolution"] = str(body.get("resolution", "720"))
                print(f"  ✦ Resolution → {state['resolution']}p")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/font":
                state["font"] = str(body.get("font", state.get("font", "modern")))
                print(f"  ✦ Font changed → {state['font']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/displayFont":
                state["displayFont"] = str(body.get("displayFont", state.get("displayFont", "")))
                print(f"  ✦ Display font → {state['displayFont']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/background":
                state["background"] = str(body.get("background", state.get("background", "dark")))
                print(f"  ✦ Background   → {state['background']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/textSize":
                state["textSize"] = str(body.get("textSize", state.get("textSize", "large")))
                print(f"  ✦ Text size    → {state['textSize']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/titleSize":
                state["titleSize"] = str(body.get("titleSize", state.get("titleSize", "medium")))
                print(f"  ✦ Title size   → {state['titleSize']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/layout":
                state["layout"] = str(body.get("layout", state.get("layout", "lower-third")))
                print(f"  ✦ Layout → {state['layout']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/overlayLayout":
                state["overlayLayout"] = str(body.get("layout", state.get("overlayLayout", "lower-third")))
                print(f"  ✦ Overlay layout → {state['overlayLayout']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/displayLayout":
                state["displayLayout"] = str(body.get("layout", state.get("displayLayout", "full-screen")))
                print(f"  ✦ Display layout → {state['displayLayout']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/position":
                state["cardPosition"] = body.get("position", None)
                print(f"  ✦ Position → {state['cardPosition']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/cardColor":
                state["cardColor"] = str(body.get("color", ""))
                state.pop("cardOpacity", None)   # clear opacity so colors don't conflict
                print(f"  ✦ Card color → {state['cardColor']}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/style":
                if "textBold"   in body: state["textBold"]   = bool(body["textBold"])
                if "textItalic" in body: state["textItalic"] = bool(body["textItalic"])
                if "textColor"  in body: state["textColor"]  = str(body["textColor"])
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/cardOpacity":
                opacity = body.get("opacity", 82)
                if not isinstance(opacity, (int, float)) or not (0 <= opacity <= 100):
                    return ({"error": "opacity must be 0–100"}, 400)
                state["cardOpacity"] = opacity
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/fadeSpeed":
                state["fadeSpeed"] = int(body.get("speed", 5))
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/cardBorder":
                state["cardBorder"] = bool(body.get("border", True))
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/logoVisible":
                state["logoVisible"] = bool(body.get("visible", True))
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/logoSize":
                state["logoSize"] = int(body.get("size", 58))
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/branding":
                state["branding"] = {
                    "churchName":  str(body.get("churchName", "Christ City Church")),
                    "accentColor": str(body.get("accentColor", "#C9A84C")),
                }
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/displayImage":
                state["displayImage"] = {
                    "active":  bool(body.get("active", False)),
                    "image":   str(body.get("image", "")),
                    "caption": str(body.get("caption", "")),
                }
                save_state()
                print(f"  ✦ Display image {'ON' if state['displayImage']['active'] else 'OFF'}")
                return ({"ok": True}, 200)

            elif self.path == "/api/ccli":
                state["ccli"] = {"enabled": bool(body.get("enabled", False)), "text": str(body.get("text", ""))}
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/networkMode":
                # Network mode is always on now — this endpoint kept for compatibility
                return ({"ok": True, "restart_required": False, "lan_ip": LAN_IP}, 200)

            elif self.path == "/api/refreshDisplay":
                state["_refresh"]      = (state.get("_refresh", 0) % 9999) + 1
                state["_refreshStage"] = (state.get("_refreshStage", 0) % 9999) + 1
                print(f"  ✦ Refresh signal sent to display & stage")
                return ({"ok": True}, 200)

            elif self.path == "/api/textShadow":
                state["textShadow"] = bool(body.get("enabled", False))
                print(f"  ✦ Text shadow {'ON' if state['textShadow'] else 'OFF'}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/textOutline":
                state["textOutline"] = bool(body.get("enabled", False))
                print(f"  ✦ Text outline {'ON' if state['textOutline'] else 'OFF'}")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/countdown":
                import time as _time
                action = str(body.get("action", ""))
                cd = state.get("countdown", {"seconds": 0, "running": False, "startedAt": None})
                if action == "set":
                    cd["seconds"] = int(body.get("seconds", 0))
                    cd["running"] = False
                    cd["startedAt"] = None
                    print(f"  ✦ Countdown set to {cd['seconds']}s")
                elif action == "start":
                    if cd["seconds"] > 0:
                        cd["running"] = True
                        cd["startedAt"] = _time.time()
                        print(f"  ✦ Countdown started")
                elif action == "pause":
                    if cd["running"] and cd["startedAt"]:
                        elapsed = _time.time() - cd["startedAt"]
                        cd["seconds"] = max(0, cd["seconds"] - int(elapsed))
                        cd["startedAt"] = None
                    cd["running"] = False
                    print(f"  ✦ Countdown paused at {cd['seconds']}s")
                elif action == "reset":
                    cd["seconds"] = 0
                    cd["running"] = False
                    cd["startedAt"] = None
                    print(f"  ✦ Countdown reset")
                state["countdown"] = cd
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/displayVideo":
                state["displayVideo"] = {
                    "active":  bool(body.get("active", False)),
                    "video":   str(body.get("video", "")),
                    "caption": str(body.get("caption", "")),
                    "loop":    bool(body.get("loop", True)),
                    "muted":   bool(body.get("muted", True)),
                }
                save_state()
                print(f"  ✦ Display video {'ON' if state['displayVideo']['active'] else 'OFF'}")
                return ({"ok": True}, 200)

            elif self.path == "/api/uploadFont":
                import base64 as _b64
                font_data = body.get("data", "")
                ext = str(body.get("ext", "woff2"))
                ALLOWED_FONT_EXTS = {"woff2", "woff", "ttf", "otf"}
                if ext not in ALLOWED_FONT_EXTS:
                    return ({"error": "Invalid font extension"}, 400)
                if font_data:
                    # Save font file next to server.py
                    font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"custom_font.{ext}")
                    # Handle base64 data URL
                    if "," in font_data:
                        font_data = font_data.split(",", 1)[1]
                    with open(font_path, "wb") as f:
                        f.write(_b64.b64decode(font_data))
                    state["_customFont"] = ext
                    save_state()
                    print(f"  ✦ Custom font uploaded (.{ext})")
                return ({"ok": True}, 200)

            elif self.path == "/api/stageMessage":
                state["stageMessage"] = str(body.get("message", ""))
                if state["stageMessage"]:
                    print(f"  ✦ Stage message → {state['stageMessage'][:40]}")
                else:
                    print(f"  ✦ Stage message cleared")
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/operatorNotes":
                state["operatorNotes"] = str(body.get("notes", ""))
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/chordChart":
                state["chordChart"] = str(body.get("chords", ""))
                save_state()
                return ({"ok": True}, 200)

            elif self.path == "/api/customSlide":
                state["customSlide"] = body.get("slide", None)
                save_state()
                print(f"  ✦ Custom slide {'sent' if state['customSlide'] else 'cleared'}")
                return ({"ok": True}, 200)

            elif self.path == "/api/autoAdvance":
                state["autoAdvance"] = int(body.get("seconds", 0))
                print(f"  ✦ Auto-advance: {state['autoAdvance']}s")
                save_state()
                return ({"ok": True}, 200)


            elif self.path == "/api/show":
                state["visible"] = True
                state["overlayVisible"] = True
                state["displayVisible"] = True
                save_state()
                return ({"ok": True}, 200)

            else:
                return ({"error": "Not found"}, 404)


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    port = 8080
    print(f"\n  ✦ Scriptura Server v3")
    print(f"  ✦ Listening on all network interfaces (0.0.0.0:{port})")
    print(f"")
    print(f"  ┌─ THIS COMPUTER ──────────────────────────────────────────")
    print(f"  │  Control Panel : http://localhost:{port}/control.html")
    print(f"  │  Room Display  : http://localhost:{port}/display.html")
    print(f"  │  OBS Overlay   : http://localhost:{port}/overlay.html")
    print(f"  │  Stage Display : http://localhost:{port}/stage.html")
    print(f"  │")
    print(f"  ├─ OTHER DEVICES (phones, tablets, TVs on same WiFi) ──────")
    print(f"  │  Control Panel : http://{LAN_IP}:{port}/control.html")
    print(f"  │  Room Display  : http://{LAN_IP}:{port}/display.html")
    print(f"  │  Stage Display : http://{LAN_IP}:{port}/stage.html")
    print(f"  │  Mobile Remote : http://{LAN_IP}:{port}/remote.html")
    print(f"  │")
    print(f"  │  ⚠ Windows Firewall: if other devices can't connect, run:")
    print(f"  │    netsh advfirewall firewall add rule name=\"Scriptura\" protocol=TCP dir=in localport={port} action=allow")
    print(f"  └──────────────────────────────────────────────────────────")
    print(f"\n  Press Ctrl+C to stop.\n")
    ThreadedHTTPServer((BIND_HOST, port), Handler).serve_forever()

