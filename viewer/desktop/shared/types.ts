export type { CameraPose, Frame, Joint, ReplayData } from '@viewer/core/types'

/** 화면이 알아야 할 오류 이름. 서버의 error.code에 PC 안에서 생기는 것을 더했다. */
export type ErrorCode =
  | 'unauthorized'
  | 'insufficient_user_authentication'
  | 'forbidden'
  | 'device_blocked'
  | 'user_suspended'
  | 'not_found'
  | 'version_conflict'
  | 'schema_error'
  | 'rate_limited'
  | 'unavailable'
  | 'not_ready'
  | 'expired'
  | 'no_key'
  | 'broken_data'
  | 'cancelled'
  | 'bad_request'
  | 'unknown'

export type Result<T> = { ok: true; data: T } | { ok: false; code: ErrorCode }

export type Theme = 'light' | 'dark'

export type Session =
  | { state: 'starting'; offline: boolean }
  | { state: 'signedOut'; reason?: 'blocked' | 'expired' }
  | { state: 'pending'; userName: string; deviceName: string; confirmCode: string | null }
  | { state: 'ready'; userName: string; deviceName: string }

/** 화면에는 QR에 담을 글자와 남은 시간만 준다. */
export type QrTicket = { content: string; expiresAt: number }
export type QrOutcome = 'approved' | 'expired' | 'denied' | 'failed'

export type Home = {
  id: string
  name: string
  role: 'primary' | 'family'
  edge: { online: boolean; lastSeenAt: number }
  openEvents: number
}

export type EventKind = 'fall' | 'still' | 'fire' | 'unseen' | 'edge'
export type EventGrade = 'urgent' | 'caution' | 'info'
export type FeedbackKind = 'danger' | 'false_alarm' | 'unsure'

export type EventItem = {
  id: string
  kind: EventKind
  grade: EventGrade
  at: number
  title: string
  description: string | null
  cameraNo: number | null
  feedback: FeedbackKind | null
  replay: 'ready' | 'waiting' | 'none'
  original: { state: 'ready' | 'waiting' | 'expired' | 'none'; until: number | null }
}

export type OriginalClip = { url: string; cameraNo: number }

export type ZoneType = 'BED' | 'CHAIR' | 'DOOR' | 'DANGER'
export type Zone = { id: string; name: string; type: ZoneType; height: number; points: [number, number][] }
export type ZoneSet = { version: number; zones: Zone[] }

export type Settings = { theme: Theme }
export type UpdateState = { state: 'none' | 'checking' | 'latest' | 'ready'; version: string }

/** 메인이 화면에 먼저 알리는 것 */
export type Push =
  | { type: 'session'; session: Session }
  | { type: 'login'; outcome: QrOutcome }
  | { type: 'confirm'; outcome: QrOutcome }
  | { type: 'event'; eventId: string; isNew: boolean }
  | { type: 'online'; online: boolean }
  | { type: 'update'; update: UpdateState }

export type TrialAction = { id: string; label: string; on: boolean | null }
