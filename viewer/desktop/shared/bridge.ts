import type {
  EventItem, FeedbackKind, Home, OriginalClip, Push, QrTicket, ReplayData, Result, Session, Settings, TrialAction, UpdateState, ZoneSet,
} from './types'

/** 화면이 메인에 부탁할 수 있는 전부. 토큰, 키, 서버 주소는 여기로 나오지 않는다. */
export interface Bridge {
  session: { get(): Promise<Result<Session>>; logout(): Promise<Result<null>> }
  login: { start(): Promise<Result<QrTicket>>; cancel(): Promise<Result<null>> }
  confirm: { start(): Promise<Result<QrTicket>>; cancel(): Promise<Result<null>> }
  homes: { list(): Promise<Result<Home[]>> }
  events: { list(homeId: string): Promise<Result<EventItem[]>> }
  replay: { load(eventId: string): Promise<Result<ReplayData>> }
  original: { open(eventId: string): Promise<Result<OriginalClip>>; close(): Promise<Result<null>> }
  feedback: { send(eventId: string, answer: FeedbackKind): Promise<Result<null>> }
  zones: { get(homeId: string): Promise<Result<ZoneSet>>; save(homeId: string, set: ZoneSet): Promise<Result<ZoneSet>> }
  settings: { get(): Promise<Result<Settings>>; set(next: Partial<Settings>): Promise<Result<Settings>> }
  update: { get(): Promise<Result<UpdateState>>; check(): Promise<Result<UpdateState>>; restart(): Promise<Result<null>> }
  /** 시험판에서만 값이 있다. */
  trial: { list(): Promise<Result<TrialAction[]>>; run(id: string): Promise<Result<TrialAction[]>> }
  onPush(cb: (push: Push) => void): () => void
}

export const CHANNELS = [
  'session.get', 'session.logout', 'login.start', 'login.cancel', 'confirm.start', 'confirm.cancel', 'homes.list',
  'events.list', 'replay.load', 'original.open', 'original.close', 'feedback.send', 'zones.get', 'zones.save',
  'settings.get', 'settings.set', 'update.get', 'update.check', 'update.restart', 'trial.list', 'trial.run',
] as const
export type Channel = (typeof CHANNELS)[number]
export const PUSH = 'push'
