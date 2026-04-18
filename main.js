const { app, BrowserWindow } = require("electron");
const { spawn } = require("child_process");
const path = require("path");

let serverProcess;

function createWindow() {
  const win = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false
    }
  });

  win.loadFile("index.html"); // or your frontend entry
}

app.whenReady().then(() => {
  // START PYTHON SERVER AUTOMATICALLY
  serverProcess = spawn("python", ["server.py"], {
    cwd: __dirname,
    detached: true,
    stdio: "ignore"
  });

  serverProcess.unref();

  createWindow();
});