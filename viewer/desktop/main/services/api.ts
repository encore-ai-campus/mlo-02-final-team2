import type { ErrorCode, TrialAction, UpdateState } from '@shared/types'

/**
 * 서버가 주는 모양 그대로다. 4단계 문서의 제안을 따랐고, 서버 형식이 정해지면
 * 여기와 toView.ts만 고친다. 화면은 이 모양을 모른다.
 */
export type DeviceCode = { device_code: string; verification_uri_complete: string; expires_in: number; interval: number }
export type TokenSet = { access_token: string; refresh_token: string; expires_in: number; user_id: string; display_name: string }
export type DevicePoll =
  | { status: 'pending' | 'slow_down' | 'denied' | 'expired' }
  | { status: 'approved'; tokens: TokenSet }

export type RegisteredDevice = { client_device_id: string; status: 'PENDING' | 'ACTIVE' | 'BLOCKED'; confirm_code: string | null }

export type HomeRow = {
  home_id: string; name: string; role: 'PRIMARY' | 'FAMILY'; edge_online: boolean; edge_last_seen_ts_ms: number; open_event_count: number
}

export type EventRow = {
  event_id: string; event_code: string; severity: string; event_ts_ms: number; description: string | null; camera_no: number | null
  feedback_code: string | null; replay_status: string; raw_status: string; raw_expires_ts_ms: number | null
}

export type RealityBody = {
  event_id: string; event_ts_ms: number
  frames: { ts_ms: number; observable: boolean; joints: ([number, number, number, number] | null)[] }[]
  assets: { room_version: number; person_version: number | null } | null
}

/** enc와 wrapped_key는 HPKE 결과, nonce는 영상 암호용. 모두 base64 */
export type RawBody = { clip_url: string; camera_no: number; enc: string; wrapped_key: string; nonce: string }

export type ZoneRow = { zone_id: string; name: string; type: string; height_m: number; points: [number, number][] }
export type ZonesBody = { version: number; zones: ZoneRow[] }

export type Signal = { type: 'event'; event_id: string; is_new: boolean } | { type: 'online'; online: boolean }

export class ApiError extends Error {
  constructor(readonly code: ErrorCode) {
    super(code)
  }
}

export interface AuthApi {
  startDevice(): Promise<DeviceCode>
  pollDevice(deviceCode: string): Promise<DevicePoll>
  refresh(refreshToken: string): Promise<TokenSet>
}
export interface AccountApi {
  registerDevice(token: string, body: { public_key: string; name: string; client_type: 'PC' }): Promise<RegisteredDevice>
  device(token: string, deviceId: string): Promise<RegisteredDevice>
  homes(token: string): Promise<HomeRow[]>
  zones(token: string, homeId: string): Promise<ZonesBody>
  saveZones(token: string, homeId: string, body: { base_version: number; zones: ZoneRow[] }): Promise<ZonesBody>
}
export interface EventApi {
  list(token: string, homeId: string): Promise<EventRow[]>
  /** 새 사건과 자료 도착을 알리는 신호. 사건 번호만 온다. */
  listen(cb: (signal: Signal) => void): () => void
}
export interface ReplayApi {
  reality(token: string, eventId: string): Promise<RealityBody>
  raw(token: string, eventId: string): Promise<RawBody>
  download(url: string, signal: AbortSignal): Promise<Uint8Array>
}
export interface FeedbackApi {
  send(token: string, eventId: string, body: { request_id: string; feedback_code: string }): Promise<void>
}
export interface UpdateApi {
  get(): UpdateState
  check(): Promise<UpdateState>
  listen(cb: (state: UpdateState) => void): () => void
}
export interface TrialApi {
  list(): TrialAction[]
  run(id: string): void
}

export type Api = {
  auth: AuthApi; account: AccountApi; events: EventApi; replay: ReplayApi; feedback: FeedbackApi; update: UpdateApi; trial: TrialApi | null
}
