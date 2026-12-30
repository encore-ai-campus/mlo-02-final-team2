import { contextBridge, ipcRenderer } from 'electron'
import { type Bridge, type Channel, CHANNELS, PUSH } from '@shared/bridge'
import type { Push } from '@shared/types'

// 약속한 이름만 연다. ipcRenderer 자체는 화면에 넘기지 않는다.
const api: Record<string, Record<string, unknown> | unknown> = {}
for (const channel of CHANNELS) {
  const [group, name] = channel.split('.')
  const box = (api[group] ??= {}) as Record<string, unknown>
  box[name] = (...args: unknown[]) => ipcRenderer.invoke(channel satisfies Channel, ...args)
}
api.onPush = (cb: (push: Push) => void) => {
  const on = (_e: unknown, push: Push) => cb(push)
  ipcRenderer.on(PUSH, on)
  return () => ipcRenderer.off(PUSH, on)
}
contextBridge.exposeInMainWorld('viewongi', api as unknown as Bridge)
