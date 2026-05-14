import { app, BrowserWindow, shell } from 'electron';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import path from 'path';
import http from 'http';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PYTHON_PORT = 8741;

let mainWindow = null;
let pythonProcess = null;

function startPython() {
  const isPackaged = app.isPackaged;
  let pythonCmd;
  let args;
  let cwd;

  if (isPackaged) {
    // In production, Python is bundled in extraResources
    const backendDir = path.join(process.resourcesPath, 'backend');
    pythonCmd = path.join(backendDir, '.venv', 'bin', 'python3');
    args = ['-m', 'uvicorn', 'main:app', '--port', String(PYTHON_PORT), '--host', '127.0.0.1'];
    cwd = backendDir;
  } else {
    // In development, use uv run
    const backendDir = path.join(__dirname, '..', 'backend');
    pythonCmd = 'uv';
    args = ['run', 'uvicorn', 'main:app', '--port', String(PYTHON_PORT), '--host', '127.0.0.1'];
    cwd = backendDir;
  }

  console.log(`Starting Python: ${pythonCmd} ${args.join(' ')}`);
  pythonProcess = spawn(pythonCmd, args, {
    cwd,
    stdio: ['pipe', 'pipe', 'pipe'],
  });

  pythonProcess.stdout.on('data', (data) => {
    console.log(`[Python] ${data}`);
  });

  pythonProcess.stderr.on('data', (data) => {
    console.log(`[Python] ${data}`);
  });

  pythonProcess.on('error', (err) => {
    console.error('Failed to start Python:', err);
  });

  pythonProcess.on('exit', (code) => {
    console.log(`Python exited with code ${code}`);
    pythonProcess = null;
  });

  return waitForPython();
}

function waitForPython(retries = 30, delay = 500) {
  return new Promise((resolve, reject) => {
    function check() {
      http.get(`http://127.0.0.1:${PYTHON_PORT}/api/health`, (res) => {
        if (res.statusCode === 200) {
          console.log('Python backend ready');
          resolve();
        } else {
          retry();
        }
      }).on('error', () => retry());
    }

    function retry() {
      if (retries-- > 0) {
        setTimeout(check, delay);
      } else {
        reject(new Error('Python backend failed to start'));
      }
    }

    check();
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 420,
    height: 750,
    title: 'FCAgent',
    webPreferences: {
      preload: path.join(__dirname, 'electron-preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mainWindow.setMinimumSize(360, 600);

  if (process.env.VITE_DEV_SERVER_URL) {
    mainWindow.loadURL(process.env.VITE_DEV_SERVER_URL);
  } else {
    mainWindow.loadFile(path.join(__dirname, 'dist', 'index.html'));
  }

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

app.whenReady().then(async () => {
  try {
    await startPython();
  } catch (e) {
    console.error(e.message);
  }
  createWindow();
});

app.on('window-all-closed', () => {
  if (pythonProcess) {
    pythonProcess.kill();
    pythonProcess = null;
  }
  app.quit();
});

app.on('before-quit', () => {
  if (pythonProcess) {
    pythonProcess.kill();
    pythonProcess = null;
  }
});
