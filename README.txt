SCRIPTURA — v1
================

WHAT'S IN THIS FOLDER
----------------------
  server.py              The local server — run this first
  control.html           Operator control panel (opens automatically)
  overlay.html           OBS browser source URL
  display.html           Room display / projector / confidence monitor
  logo.png               Church logo — keep in this folder
  START (Windows).bat    Double-click to launch everything


STARTING UP (every service)
----------------------------
  Windows  : Double-click START (Windows).bat
             The server starts, control panel opens automatically.

  Mac/Linux: Open Terminal, drag START (Mac-Linux).sh in, press Enter.
             Then open http://localhost:8080/control.html in Chrome.

  Close the server window when service is done.


OBS SETUP (one-time)
---------------------
  1. In OBS, click + under Sources → Browser Source
  2. URL:    http://localhost:8080/overlay.html
  3. Width:  1280   Height: 720
     (switch to 1920 × 1080 if your stream is 1080p — match the Resolution
      setting in the control panel sidebar)
  4. Tick   "Refresh browser when scene becomes active"
  5. Untick "Use custom frame rate"

  To reposition the overlay in OBS:
    Click the source → Ctrl+E (Edit Transform) → set X/Y exactly
    Or drag it in the scene preview.

  You can also reposition it from inside the control panel:
    Drag the card in the Stream Preview box → click Apply Position.


ROOM DISPLAY (display.html)
----------------------------
  Open http://localhost:8080/display.html on any screen connected
  to the same computer — projector, TV, confidence monitor.
  It shows verses full-screen and reacts to the same control panel.
  Press F11 in the browser for true fullscreen.


USING THE CONTROL PANEL
------------------------
  Bible tab   Type a verse (e.g. Romans 8:28 or rom 8:28) and click
              Send to Stream. Use Prev/Next to step through verses.
              Supports ranges: John 3:16-18.

  Lyrics tab  Paste full song lyrics, separate sections with a blank
              line, then step through with Prev/Next and Send.
              Songs are saved to a library for quick re-use.
              Search the library by typing in the search box.

  Custom & Image tab
              Send any title + body text to the screen, with or without
              a background image. Full-screen image mode also available.
              "+ Save Slide (Text + Image)" bundles all three as one
              saved item you can recall later.

  Slides tab  Build multi-layer slides with text, images, shapes, and
              backgrounds. Toolbar buttons are labeled (Text, Image,
              Box, Circle, Line, alignment, Undo/Redo, Front/Back, etc).
              What you see in the editor matches the display output.

  Sidebar     Change font, background, text size, resolution, layout.
              Drag the Stream Preview card to reposition on OBS.

  Settings ⚙  Control panel theme, default translation, logo upload,
              poll rate, compact sidebar, confirm-before-hide.


KEYBOARD SHORTCUTS
------------------
  Ctrl + Enter      Send current tab to stream
  Ctrl + ← / →      Prev / Next verse
  Ctrl + ↑ / ↓      Prev / Next lyrics section (↓ also sends)
  Ctrl + H          Hide / show overlay
  Ctrl + 1 / 2 / 3  Switch to Bible / Lyrics / Custom tab
  Esc               Close settings panel


TRANSLATIONS SUPPORTED
-----------------------
  KJV  ASV  NIV  ESV  AMP  NKJV  NLT
  (NIV, ESV, AMP, NKJV, NLT via bolls.life — requires internet)
  (KJV, ASV via bible-api.com — requires internet)

  Offline fallback: previously fetched verses are cached locally
  and served automatically if the internet is unavailable.


REQUIREMENTS
------------
  Python 3  — most computers already have it.
              Check: open Command Prompt, type  python --version
              Install from: https://python.org/downloads

  Chrome or Edge (not Internet Explorer)
  Internet connection for Bible lookups


TROUBLESHOOTING
---------------
  "Server offline" in control panel
    Make sure START (Windows).bat is still running.

  Verse won't load
    Check internet. Try a different translation.
    Make sure the reference is formatted correctly: John 3:16

  Logo not showing
    Keep logo.png in the same folder as the other files.
    You can upload a custom logo in the Settings panel.

  Overlay flickers in OBS
    Untick "Use custom frame rate" in the Browser Source settings.

  WinError 10053 in the server window
    Normal on Windows — the server handles it silently.
    If the control panel stops responding, refresh the browser tab.


VERSION HISTORY
---------------
  Scriptura v1       Apr 2026 — rebranded from Christ City Topaz.
                     WYSIWYG slides fixed, slide toolbar labeled,
                     unified save for text+image, clear buttons now
                     fully reset state, sends auto-unhide overlay.
  Christ City Topaz  previous generation (v1–v13)
  Christ City Lapis  prior generation (v1–v8)
  Christ City Aquamarine  original generation
