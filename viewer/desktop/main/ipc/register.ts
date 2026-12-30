import { ipcMain, type WebFrameMain } from 'electron'
import { type Channel, CHANNELS } from '@shared/bridge'
import { toResult } from './handlers'

export function registerIpc(handlers: Record<Channel, (...args: unknown[]) => unknown>, trusted: (frame: WebFrameMain | null) => boolean): void {
  for (const channel of CHANNELS) {
    ipcMain.handle(channel, (e, ...args) => (trusted(e.senderFrame) ? toResult(() => handlers[channel](...args)) : { ok: false, code: 'forbidden' }))
  }
}
