const { app, BrowserWindow, Menu, Tray, dialog, shell } = require("electron")
const path = require("path")
const { spawn } = require("child_process")

let mainWindow = null
let tray = null
let backendProcess = null
let backendRestartCount = 0
const MAX_RESTART = 3

const isDev = process.env.NODE_ENV === "development" || process.argv.includes("--dev")
const BACKEND_PORT = 8000
const FRONTEND_DEV_PORT = 5173

function getBackendPath() {
  const fs = require("fs")

  // 生产模式（electron-builder 打包后）：extraResources 在 process.resourcesPath
  const resourcesBackend = path.join(process.resourcesPath, "backend")
  const exePath = path.join(resourcesBackend, "财智通后端.exe")
  const runPy = path.join(resourcesBackend, "run.py")

  if (fs.existsSync(exePath)) {
    return { exec: exePath, args: [], cwd: resourcesBackend }
  }
  if (fs.existsSync(runPy)) {
    return { exec: "python", args: [runPy], cwd: resourcesBackend }
  }

  // 开发模式 fallback
  const devRunPy = path.join(__dirname, "../backend/run.py")
  if (fs.existsSync(devRunPy)) {
    return { exec: "python", args: [devRunPy], cwd: path.join(__dirname, "../backend") }
  }
  return null
}

function getLogPath() {
  const appData = process.env.APPDATA || path.join(require("os").homedir(), "AppData", "Roaming")
  const logDir = path.join(appData, "财智通", "logs")
  const fs = require("fs")
  if (!fs.existsSync(logDir)) {
    fs.mkdirSync(logDir, { recursive: true })
  }
  return path.join(logDir, "backend.log")
}

function startBackend() {
  const cfg = getBackendPath()
  if (!cfg) {
    dialog.showErrorBox("启动失败", "找不到后端服务，请确认 backend/run.py 存在")
    app.quit()
    return
  }

  const logPath = getLogPath()
  const logStream = require("fs").createWriteStream(logPath, { flags: "a" })
  logStream.write(`\n=== 财智通后端启动 ${new Date().toISOString()} ===\n`)
  logStream.write(`命令: ${cfg.exec} ${cfg.args.join(" ")}\n`)
  logStream.write(`工作目录: ${cfg.cwd}\n\n`)

  console.log(`[财智通] 启动后端: ${cfg.exec} ${cfg.args.join(" ")}`)
  console.log(`[财智通] 日志文件: ${logPath}`)

  backendProcess = spawn(cfg.exec, cfg.args, {
    cwd: cfg.cwd,
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true
  })

  backendProcess.stdout.on("data", (data) => {
    const msg = data.toString().trim()
    console.log(`[后端] ${msg}`)
    logStream.write(`[stdout] ${msg}\n`)
  })

  backendProcess.stderr.on("data", (data) => {
    const msg = data.toString().trim()
    console.log(`[后端] ${msg}`)
    logStream.write(`[stderr] ${msg}\n`)
  })

  backendProcess.on("error", (err) => {
    console.error("[财智通] 后端启动失败:", err.message)
    logStream.write(`[错误] ${err.message}\n`)
    dialog.showErrorBox("后端启动失败", `无法启动 Python 后端:\n${err.message}\n\n请确认 Python 已安装且 dependencies 已就绪。\n\n日志文件: ${logPath}`)
    app.quit()
  })

  backendProcess.on("exit", (code) => {
    console.log(`[财智通] 后端已退出 (code=${code})`)
    logStream.write(`[退出] code=${code} ${new Date().toISOString()}\n`)
    logStream.end()
    backendProcess = null

    if (app.isQuitting) return

    backendRestartCount++
    if (backendRestartCount <= MAX_RESTART) {
      console.log(`[财智通] 后端意外退出，${2}秒后自动重启 (${backendRestartCount}/${MAX_RESTART})`)
      setTimeout(() => {
        startBackend()
        waitForBackend().then(() => {
          console.log("[财智通] 后端重启成功")
          if (mainWindow) {
            mainWindow.loadURL(`http://127.0.0.1:${BACKEND_PORT}`)
          }
        }).catch(() => {
          console.log("[财智通] 后端重启后仍无法连接")
        })
      }, 2000)
    } else {
      dialog.showErrorBox("后端已停止", `Python 后端多次重启失败 (已尝试 ${MAX_RESTART} 次)。\n\n请查看日志:\n${logPath}`)
      app.quit()
    }
  })
}

function stopBackend() {
  if (backendProcess) {
    console.log("[财智通] 正在停止后端...")
    if (process.platform === "win32") {
      spawn("taskkill", ["/pid", backendProcess.pid.toString(), "/f", "/t"])
    } else {
      backendProcess.kill("SIGTERM")
    }
    backendProcess = null
  }
}

function waitForBackend(retries = 30) {
  return new Promise((resolve, reject) => {
    const http = require("http")
    function check() {
      const req = http.get(`http://127.0.0.1:${BACKEND_PORT}/docs`, (res) => {
        resolve()
      })
      req.on("error", () => {
        retries--
        if (retries <= 0) {
          reject(new Error("后端启动超时"))
        } else {
          setTimeout(check, 1000)
        }
      })
      req.setTimeout(2000, () => { req.destroy(); check() })
    }
    check()
  })
}

function createMenu() {
  const template = [
    {
      label: "文件",
      submenu: [
        { label: "导出报告", accelerator: "CmdOrCtrl+E", click: () => mainWindow?.webContents.send("menu-export") },
        { type: "separator" },
        { label: "退出", accelerator: "CmdOrCtrl+Q", click: () => { app.isQuitting = true; app.quit() } }
      ]
    },
    {
      label: "视图",
      submenu: [
        { label: "总览仪表盘", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/`) },
        { label: "行情市场", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/market`) },
        { label: "金融分析", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/analysis`) },
        { label: "风险预警", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/alerts`) },
        { label: "AI分析", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/ai`) },
        { label: "选股器", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/screener`) },
        { label: "策略回测", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/backtest`) },
        { label: "模拟交易", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/papertrade`) },
        { label: "AI基金经理", click: () => mainWindow?.loadURL(`http://127.0.0.1:${BACKEND_PORT}/fundmanager`) },
        { type: "separator" },
        { label: "开发者工具", accelerator: "F12", click: () => mainWindow?.webContents.toggleDevTools() },
        { label: "重新加载", accelerator: "CmdOrCtrl+R", click: () => mainWindow?.reload() }
      ]
    },
    {
      label: "帮助",
      submenu: [
        {
          label: "使用手册",
          click: () => {
            const docsPath = path.join(__dirname, "../docs/USER_MANUAL.md")
            shell.openPath(docsPath)
          }
        },
        { label: "关于财智通", click: showAbout }
      ]
    }
  ]

  if (isDev) {
    template.push({
      label: "开发",
      submenu: [
        { label: "打开后端API文档", click: () => shell.openExternal(`http://127.0.0.1:${BACKEND_PORT}/docs`) }
      ]
    })
  }

  const menu = Menu.buildFromTemplate(template)
  Menu.setApplicationMenu(menu)
}

function showAbout() {
  dialog.showMessageBox(mainWindow, {
    type: "info",
    title: "关于财智通",
    message: "财智通 v1.3.0",
    detail: "智能金融数据分析软件\n\n基于 DeepSeek AI 提供智能投资分析与风险评估\n\n技术栈: Python/FastAPI + Vue 3 + Electron",
    buttons: ["确定"]
  })
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1024,
    minHeight: 680,
    title: "财智通 - 智能金融数据分析",
    icon: path.join(__dirname, "../frontend/public/logo.jpg"),
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      webSecurity: !isDev
    },
    show: false,
    backgroundColor: "#f1f5f9"
  })

  mainWindow.once("ready-to-show", () => {
    mainWindow.show()
  })

  mainWindow.on("close", (e) => {
    if (tray && !app.isQuitting) {
      e.preventDefault()
      mainWindow.hide()
    }
  })

  if (isDev) {
    mainWindow.loadURL(`http://localhost:${FRONTEND_DEV_PORT}`)
    mainWindow.webContents.openDevTools({ mode: "detach" })
  } else {
    // 生产模式：用后端托管的静态文件
    mainWindow.loadURL(`http://127.0.0.1:${BACKEND_PORT}`)
  }
}

function createTray() {
  const iconPath = path.join(__dirname, "../frontend/public/logo.jpg")
  try {
    tray = new Tray(iconPath)
    const contextMenu = Menu.buildFromTemplate([
      { label: "显示主窗口", click: () => mainWindow?.show() },
      { label: "隐藏窗口", click: () => mainWindow?.hide() },
      { type: "separator" },
      {
        label: "退出",
        click: () => {
          app.isQuitting = true
          app.quit()
        }
      }
    ])
    tray.setToolTip("财智通")
    tray.setContextMenu(contextMenu)
    tray.on("double-click", () => mainWindow?.show())
  } catch (e) {
    console.log("[财智通] 系统托盘创建失败:", e.message)
  }
}

app.whenReady().then(async () => {
  createMenu()

  if (!isDev) {
    startBackend()
    try {
      await waitForBackend()
      console.log("[财智通] 后端已就绪")
    } catch (e) {
      dialog.showErrorBox("启动超时", "后端未能在30秒内启动，请检查 Python 环境和依赖。")
      app.quit()
      return
    }
  }

  createWindow()

  if (!isDev) {
    createTray()
  }
})

app.on("before-quit", () => {
  app.isQuitting = true
})

app.on("will-quit", () => {
  stopBackend()
})

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit()
  }
})

app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow()
  } else {
    mainWindow?.show()
  }
})

app.commandLine.appendSwitch("disable-gpu-sandbox")
