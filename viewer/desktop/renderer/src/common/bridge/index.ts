import type { Bridge } from '@shared/bridge'
import type { ErrorCode, Result } from '@shared/types'

declare global {
  interface Window {
    viewongi: Bridge
  }
}
export const bridge: Bridge = window.viewongi

export class BridgeError extends Error {
  constructor(readonly code: ErrorCode) {
    super(code)
  }
}
/** 값이면 돌려주고 오류면 던진다. TanStack Query가 오류를 받게 하려는 것이다. */
export async function take<T>(asked: Promise<Result<T>>): Promise<T> {
  const r = await asked
  if (r.ok) return r.data
  throw new BridgeError(r.code)
}
export const codeOf = (e: unknown): ErrorCode => (e instanceof BridgeError ? e.code : 'unknown')
