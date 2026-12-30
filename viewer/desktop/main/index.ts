import os from 'node:os'
import path from 'node:path'
import { app, BrowserWindow, safeStorage } from 'electron'
import { PUSH } from '@shared/bridge'
import type { Push } from '@shared/types'
import { SessionManager } from './auth/session'
import { createHandlers } from './ipc/handlers'
import { registerIpc } from './ipc/register'
import { Secrets } from './keys/secrets'
import { api } from './services'
import { Originals } from './services/original'
import { SettingsStore } from './settings/store'
import { createWindow, lockDownSession, paintWindow } from './window/createWindow'
import { declareScheme, HOST, serveApp } from './window/protocol'

const here = import.meta.dirname
// 개발 주소는 설치된 프로그램에서 무시한다.
const dev = app.isPackaged ? undefined : process.env.ELECTRON_RENDERER_URL
const origin = dev ? new URL(dev).origin : `app://${HOST}`

if (__FAKE__) {
  app.setPath('userData', process.env.VIEWONGI_USER_DATA ?? path.join(app.getPath('appData'), 'ViewongiTrial'))
}
declareScheme()

async function main(): Promise<void> {
  let win: BrowserWindow | null = null
  const push = (p: Push) => {
    if (win && !win.isDestroyed()) win.webContents.send(PUSH, p)
  }
  const data = (name: string) => path.join(app.getPath('userData'), name)
  const settings = new SettingsStore(data('settings.json'))
  const secrets = new Secrets(data('secrets.bin'), {
    // 리눅스의 basic_text는 잠근 것이 아니므로 쓰지 않는다.
    available: () => safeStorage.isEncryptionAvailable() && (process.platform !== 'linux' || safeStorage.getSelectedStorageBackend() !== 'basic_text'),
    seal: (text) => safeStorage.encryptString(text),
    open: (buf) => safeStorage.decryptString(buf),
  })
  // 세션이 닫히면 풀린 원본부터 버린다.
  const session: SessionManager = new SessionManager(api, secrets, { deviceName: os.hostname(), push, onClosed: () => originals.close() })
  const originals = new Originals(api, session)

  await settings.load()
  lockDownSession()
  serveApp(path.join(here, '../renderer'), originals, dev)
  registerIpc(
    createHandlers({
      api, session, originals, settings,
      onTheme: (s) => win && paintWindow(win, s.theme),
      restart: () => {
        app.relaunch()
        app.quit()
      },
    }),
    (frame) => !!frame && frame === win?.webContents.mainFrame && frame.url.startsWith(`${origin}/`),
  )
  api.events.listen((s) => {
    if (s.type === 'online') return session.setOnline(s.online)
    if (session.current.state === 'ready') push({ type: 'event', eventId: s.event_id, isNew: s.is_new })
  })
  api.update.listen((update) => push({ type: 'update', update }))

  win = createWindow(path.join(here, '../preload/index.cjs'), settings.current.theme)
  win.on('closed', () => originals.close())
  void session.start()
  await win.loadURL(`${dev ?? origin}/`)
}

if (app.requestSingleInstanceLock()) {
  app.on('second-instance', () => {
    // 이미 켜져 있으면 그 창을 앞으로 가져온다.
    const [w] = BrowserWindow.getAllWindows()
    if (w?.isMinimized()) w.restore()
    w?.focus()
  })
  app.on('window-all-closed', () => app.quit())
  void app.whenReady().then(main)
} else app.quit()
