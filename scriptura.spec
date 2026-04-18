# scriptura.spec
# PyInstaller build spec for Scriptura — works on Windows, macOS, and Linux.
#
# HOW TO BUILD
# ------------
# Install deps first (once):
#   pip install pyinstaller pystray pillow
#
# Then run from the project root:
#   pyinstaller scriptura.spec
#
# Output lands in  dist/Scriptura/   (folder mode, fastest / most compatible)
# On macOS you also get  dist/Scriptura.app
#
# For a single-file exe (slower launch, ~2s extract on first run):
#   Change onedir=False → onefile=True  in the EXE / BUNDLE blocks below.

import sys
import os

block_cipher = None

# All static assets that need to be bundled alongside the Python code
# Format: (source_path, destination_folder_inside_bundle)
DATAS = [
    ("control.html",        "."),
    ("display.html",        "."),
    ("overlay.html",        "."),
    ("stage.html",          "."),
    ("remote.html",         "."),
    ("index.html",          "."),
    ("shared.js",           "."),
    ("server.py",           "."),
    ("server_backup.py",    "."),
    ("logo.png",            "."),
    ("state.json",          "."),
    ("config.json",         "."),
]

# Include icon.png if it exists
if os.path.isfile("icon.png"):
    DATAS.append(("icon.png", "."))

a = Analysis(
    ["app.py"],
    pathex=["."],
    binaries=[],
    datas=DATAS,
    hiddenimports=[
        "pystray",
        "pystray._util",
        # Platform-specific pystray backends
        "pystray._win32",    # Windows
        "pystray._darwin",   # macOS
        "pystray._xorg",     # Linux X11
        "pystray._gtk",      # Linux GTK
        "PIL",
        "PIL.Image",
        "PIL.ImageDraw",
        # Standard lib modules PyInstaller sometimes misses
        "http.server",
        "socketserver",
        "json",
        "threading",
        "webbrowser",
        "socket",
        "importlib.util",
        "email.utils",
        "email.message",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
        "pytest",
        "unittest",
        "xmlrpc",
        "pydoc",
        "doctest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# ── Windows / Linux EXE ─────────────────────────────────────────────────────
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,          # onedir mode (set True for onefile)
    name="Scriptura",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,                  # No terminal window on launch
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # Windows icon (create a .ico from logo.png — see README-BUILD.md)
    icon="icon.ico" if os.path.isfile("icon.ico") else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Scriptura",
)

# ── macOS .app bundle ───────────────────────────────────────────────────────
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Scriptura.app",
        icon="icon.icns" if os.path.isfile("icon.icns") else None,
        bundle_identifier="com.scriptura.app",
        info_plist={
            "CFBundleName":                "Scriptura",
            "CFBundleDisplayName":         "Scriptura",
            "CFBundleVersion":             "2.0.0",
            "CFBundleShortVersionString":  "2.0",
            "NSHighResolutionCapable":     True,
            "NSRequiresAquaSystemAppearance": False,  # supports dark mode
            "LSUIElement":                 True,   # hides from Dock (tray-only app)
            "NSHumanReadableCopyright":    "Scriptura v2",
        },
    )
