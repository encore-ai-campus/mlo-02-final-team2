import { type Api, ApiError } from './api'

// 서버가 준비되면 업무 하나씩 여기에 채운다. 그 전에는 모두 "연결할 수 없음"이다.
const later = async (): Promise<never> => {
  throw new ApiError('unavailable')
}

const none = { state: 'none', version: '' } as const

export const server: Api = {
  auth: { startDevice: later, pollDevice: later, refresh: later },
  account: { registerDevice: later, device: later, homes: later, zones: later, saveZones: later },
  events: { list: later, listen: () => () => {} },
  replay: { reality: later, raw: later, download: later },
  feedback: { send: later },
  // electron-updater는 업데이트 파일을 둘 곳과 서명 방법이 정해지면 붙인다.
  update: { get: () => none, check: async () => none, listen: () => () => {} },
  trial: null,
}
