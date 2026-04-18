README-BUILD.md
================

HOW TO BUILD SCRIPTURA AS A STANDALONE APP
-------------------------------------------

Option A — GitHub Actions (recommended, builds all 3 platforms automatically)
Option B — Build locally on your own machine


═══════════════════════════════════════════
OPTION A: GITHUB ACTIONS (easiest)
═══════════════════════════════════════════

1. Push this project to a GitHub repository.

2. Go to your repo → Actions tab.
   The workflow will appear as "Build Scriptura".

3. To trigger a build manually:
   Click "Build Scriptura" → "Run workflow" → Run.

4. To trigger a release build (creates a GitHub Release with download links):
   Push a version tag:
     git tag v2.0
     git push origin v2.0

5. When the build finishes, download the artifacts from the Actions run,
   or find them attached to the Release.


═══════════════════════════════════════════
OPTION B: BUILD LOCALLY
═══════════════════════════════════════════

You must build on the target OS:
  • Windows .exe  → run on Windows
  • macOS .app    → run on Mac
  • Linux binary  → run on Linux

─── Prerequisites ───────────────────────

  pip install pyinstaller pystray pillow

  Linux only (for system tray support):
    sudo apt-get install libgtk-3-dev libappindicator3-dev

─── Build ───────────────────────────────

  From the project root folder, run:

    pyinstaller scriptura.spec

  Output lands in:
    dist/Scriptura/          ← folder with the exe/binary inside
    dist/Scriptura.app/      ← macOS only

─── Distribute ──────────────────────────

  Windows:
    Zip the entire dist/Scriptura/ folder.
    The user extracts it and runs Scriptura/Scriptura.exe.
    The .exe must stay in its folder — do not move it out.

  macOS:
    Zip dist/Scriptura.app
    The user extracts it and double-clicks Scriptura.app.
    On first launch: right-click → Open (to bypass Gatekeeper).

  Linux:
    tar -czf Scriptura-Linux.tar.gz dist/Scriptura/
    The user extracts it and runs ./Scriptura/Scriptura
    (chmod +x first if needed)


═══════════════════════════════════════════
ICONS (optional but recommended)
═══════════════════════════════════════════

Windows needs icon.ico, macOS needs icon.icns.
Both are auto-generated from logo.png by the GitHub Actions workflow.

To generate them locally:

  Windows icon.ico:
    python3 -c "
    from PIL import Image
    img = Image.open('logo.png').convert('RGBA')
    img.save('icon.ico', format='ICO', sizes=[(16,16),(32,32),(48,48),(256,256)])
    "

  macOS icon.icns:
    mkdir icon.iconset
    # resize logo.png to various sizes into icon.iconset/
    # then: iconutil -c icns icon.iconset -o icon.icns


═══════════════════════════════════════════
HOW THE APP WORKS
═══════════════════════════════════════════

app.py is the entry point. It:
  1. Resolves bundled file paths (sys._MEIPASS when frozen)
  2. Sets the working directory to the resource root
  3. Imports and starts server.py in a background thread
  4. Opens http://localhost:8080/control.html in the default browser
  5. Shows a system-tray icon (right-click → Quit to exit)

All HTML, JS, and asset files are bundled into the package by
scriptura.spec and are served directly by the embedded HTTP server.

State (state.json) and config (config.json) are written to the same
folder as the executable so settings persist between launches.


═══════════════════════════════════════════
TROUBLESHOOTING
═══════════════════════════════════════════

"App opens but browser shows nothing"
  → Wait 2–3 seconds and refresh. The server needs a moment to start.

"Port 8080 already in use"
  → Another instance of Scriptura (or another app) is using port 8080.
    Quit all instances and try again.

"Windows Defender blocked the app"
  → Click "More info" → "Run anyway". This happens because the exe
    is not code-signed. Signing requires a paid certificate.

"macOS says app is from unidentified developer"
  → Right-click the app → Open → Open. Only needed on first launch.

"System tray icon doesn't appear on Linux"
  → Install: sudo apt-get install libappindicator3-dev
    Some minimal desktop environments don't support tray icons at all.
    The app still works — just use Ctrl+C in the terminal to quit.
