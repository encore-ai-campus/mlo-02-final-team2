import path from 'node:path'
import { BrowserWindow, session } from 'electron'
import type { Theme } from '@shared/types'

// 창 단추 자리의 색은 CSS가 닿지 않아 tokens.css의 panel, sub 값을 옮겨 적는다.
const BAR = { light: { color: '#ffffff', symbolColor: '#53607a' }, dark: { color: '#151e31', symbolColor: '#a5b1c8' } }
const BACK = { light: '#eceff5', dark: '#0c1322' }

export function lockDownSession(): void {
  // 켜 두면 Chromium이 맞춤법 사전을 바깥에서 받아 온다.
  session.defaultSession.setSpellCheckerEnabled(false)
  session.defaultSession.setPermissionRequestHandler((_w, _p, done) => done(false))
  session.defaultSession.setPermissionCheckHandler(() => false)
}

export function createWindow(preload: string, theme: Theme): BrowserWindow {
  const win = new BrowserWindow({
    width: 1440, height: 900, minWidth: 1180, minHeight: 720, show: false, title: '뷰엉이',
    backgroundColor: BACK[theme], titleBarStyle: 'hidden', titleBarOverlay: { ...BAR[theme], height: 47 },
    webPreferences: { preload: path.resolve(preload), sandbox: true, contextIsolation: true, nodeIntegration: false, spellcheck: false },
  })
  win.once('ready-to-show', () => win.show())
  win.removeMenu()
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }))
  win.webContents.on('will-navigate', (e) => e.preventDefault())
  win.webContents.on('will-attach-webview', (e) => e.preventDefault())
  return win
}

export function paintWindow(win: BrowserWindow, theme: Theme): void {
  win.setBackgroundColor(BACK[theme])
  win.setTitleBarOverlay({ ...BAR[theme], height: 47 })
}
