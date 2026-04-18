#!/usr/bin/env python3
"""
Scriptura — Desktop App Launcher
Entry point used by the packaged .exe / .app / Linux binary.

Handles:
  - Resolving bundled asset paths under PyInstaller (_MEIPASS)
  - Starting the HTTP server in a background thread
  - Opening the control panel in the default browser
  - Showing a system-tray icon so the app can be quit cleanly
"""

import os
import sys
import threading
import webbrowser
import time

# ── PyInstaller path helper ─────────────────────────────────────────────────
def resource_path(relative: str) -> str:
    """Return the absolute path to a bundled resource.

    When frozen by PyInstaller the files live under sys._MEIPASS.
    When running from source they live next to this script.
    """
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


# ── Patch server.py to use resource_path ───────────────────────────────────
# We set the working directory to the resource root so that the HTTP server's
# SimpleHTTPRequestHandler can serve static files (HTML, JS, logo.png, etc.)
# from the correct location whether frozen or not.
os.chdir(resource_path("."))

# Now import the server module (it uses __file__ internally; we patch it below)
import importlib.util

_server_path = resource_path("server.py")
_spec = importlib.util.spec_from_file_location("server", _server_path)
_server_module = importlib.util.module_from_spec(_spec)

# Patch __file__ inside the server module so its os.path.dirname(__file__)
# calls resolve to the resource root, not the temp extraction dir.
_server_module.__file__ = _server_path
_spec.loader.exec_module(_server_module)

PORT = 8080
CONTROL_URL = f"http://localhost:{PORT}/control.html"


# ── Start server in background thread ──────────────────────────────────────
def run_server():
    server = _server_module.ThreadedHTTPServer(
        (_server_module.BIND_HOST, PORT),
        _server_module.Handler,
    )
    server.serve_forever()


server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()

# Brief pause so the server is ready before the browser opens
time.sleep(0.8)

# Open control panel in the default browser
webbrowser.open(CONTROL_URL)


# ── System tray icon ────────────────────────────────────────────────────────
def build_tray():
    """Try to show a system-tray icon (requires pystray + Pillow).
    Falls back to a blocking keep-alive if the libs aren't available."""
    try:
        import pystray
        from PIL import Image, ImageDraw

        # Generate a simple icon if no icon file is bundled
        icon_path = resource_path("icon.png")
        if os.path.isfile(icon_path):
            img = Image.open(icon_path).convert("RGBA")
        else:
            # Draw a small gold circle on dark background
            size = 64
            img = Image.new("RGBA", (size, size), (12, 11, 9, 255))
            draw = ImageDraw.Draw(img)
            margin = 8
            draw.ellipse(
                [margin, margin, size - margin, size - margin],
                fill=(201, 168, 76, 255),
            )

        def on_open(_icon, _item):
            webbrowser.open(CONTROL_URL)

        def on_quit(icon, _item):
            icon.stop()
            os._exit(0)

        menu = pystray.Menu(
            pystray.MenuItem("Open Control Panel", on_open, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(f"Running on port {PORT}", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit Scriptura", on_quit),
        )

        tray = pystray.Icon("Scriptura", img, "Scriptura", menu)
        tray.run()

    except Exception:
        # pystray not available — just keep the process alive
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass


build_tray()
