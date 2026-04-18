const { app, BrowserWindow, Tray, Menu, nativeImage, shell, dialog } = require('electron');
const { spawn }    = require('child_process');
const path         = require('path');
const fs           = require('fs');
const http         = require('http');

const PORT         = 8080;
const CONTROL_URL  = `http://localhost:${PORT}/control.html`;
const IS_MAC       = process.platform === 'darwin';
const IS_WIN       = process.platform === 'win32';
const IS_PACKED    = app.isPackaged;

function resourcePath(...parts) {
  const base = IS_PACKED
    ? path.join(process.resourcesPath, 'app')
    : __dirname;
  return path.join(base, ...parts);
}

const USER_DATA = app.getPath('userData');

function ensureUserData() {
  if (!fs.existsSync(USER_DATA)) fs.mkdirSync(USER_DATA, { recursive: true });
  for (const f of ['state.json', 'config.json']) {
    const dest = path.join(USER_DATA, f);
    if (!fs.existsSync(dest)) {
      const src = resourcePath(f);
      if (fs.existsSync(src)) fs.copyFileSync(src, dest);
    }
  }
}

function getServerPath() {
  if (IS_PACKED) {
    const ext = IS_WIN ? '.exe' : '';
    return path.join(process.resourcesPath, 'server', `server${ext}`);
  }
  return resourcePath('server.py');
}

let serverProcess = null;

function startServer() {
  ensureUserData();
  const serverBin = getServerPath();
  const isPy      = serverBin.endsWith('.py');
  const args      = isPy ? [serverBin] : [];
  const command   = isPy ? (IS_WIN ? 'python' : 'python3') : serverBin;
  const env       = { ...process.env, SCRIPTURA_DATA: USER_DATA };

  serverProcess = spawn(command, args, {
    cwd: IS_PACKED ? path.join(process.resourcesPath, 'app') : __dirname,
    env,
    stdio: IS_PACKED ? 'ignore' : 'inherit',
    windowsHide: true,
  });

  serverProcess.on('error', (err) => {
    dialog.showErrorBox('Scriptura — Server Error', `Could not start server:\n${err.message}`);
  });
}

function waitForServer(retries = 20, delay = 300) {
  return new Promise((resolve, reject) => {
    const attempt = (n) => {
      http.get(CONTROL_URL, (res) => { res.resume(); resolve(); })
        .on('error', () => {
          if (n <= 0) return reject(new Error('Server timed out'));
          setTimeout(() => attempt(n - 1), delay);
        });
    };
    attempt(retries);
  });
}

let mainWindow = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280, height: 820, minWidth: 900, minHeight: 600,
    title: 'Scriptura',
    icon: resourcePath('logo.png'),
    backgroundColor: '#0c0b09',
    webPreferences: { nodeIntegration: false, contextIsolation: true },
    show: false,
  });

  mainWindow.loadURL(CONTROL_URL);
  mainWindow.once('ready-to-show', () => mainWindow.show());

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (!url.startsWith(`http://localhost:${PORT}`)) {
      shell.openExternal(url);
      return { action: 'deny' };
    }
    return { action: 'allow' };
  });

  mainWindow.on('close', (e) => {
    if (IS_MAC && !app.isQuiting) { e.preventDefault(); mainWindow.hide(); }
  });

  mainWindow.on('closed', () => { mainWindow = null; });
}

let tray = null;

function createTray() {
  const iconFile = IS_WIN ? 'logo.ico' : 'logo.png';
  let icon;
  try {
    icon = nativeImage.createFromPath(resourcePath(iconFile));
    if (IS_MAC) icon = icon.resize({ width: 16, height: 16 });
  } catch { icon = nativeImage.createEmpty(); }

  tray = new Tray(icon);
  tray.setToolTip('Scriptura');

  const menu = Menu.buildFromTemplate([
    { label: 'Open Control Panel', click: () => { if (mainWindow) { mainWindow.show(); mainWindow.focus(); } else createWindow(); } },
    { type: 'separator' },
    { label: 'Open Display Window',  click: () => shell.openExternal(`http://localhost:${PORT}/display.html`) },
    { label: 'Open Stage Display',   click: () => shell.openExternal(`http://localhost:${PORT}/stage.html`) },
    { label: 'Copy OBS Overlay URL', click: () => { require('electron').clipboard.writeText(`http://localhost:${PORT}/overlay.html`); } },
    { type: 'separator' },
    { label: `Server: localhost:${PORT}`, enabled: false },
    { type: 'separator' },
    { label: 'Quit Scriptura', click: () => { app.isQuiting = true; app.quit(); } },
  ]);

  tray.setContextMenu(menu);
  tray.on('click', () => { if (mainWindow) { mainWindow.show(); mainWindow.focus(); } else createWindow(); });
}

app.whenReady().then(async () => {
  const gotLock = app.requestSingleInstanceLock();
  if (!gotLock) { app.quit(); return; }

  app.on('second-instance', () => { if (mainWindow) { mainWindow.show(); mainWindow.focus(); } });

  startServer();

  try {
    await waitForServer();
  } catch {
    dialog.showErrorBox('Scriptura — Startup Error',
      'The server failed to start.\n\nPort 8080 may be in use by another app.');
    app.quit();
    return;
  }

  createTray();
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
    else { mainWindow?.show(); mainWindow?.focus(); }
  });
});

app.on('window-all-closed', () => { /* stay alive in tray */ });

app.on('before-quit', () => {
  if (serverProcess) { serverProcess.kill(); serverProcess = null; }
});
