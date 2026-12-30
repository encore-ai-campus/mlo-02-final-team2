import { JOINT_COUNT } from '@viewer/core/joints'
import { STEP } from '@viewer/core/timeline'
import type { EventGrade, EventItem, EventKind, FeedbackKind, Frame, Home, ReplayData, Zone, ZoneSet, ZoneType } from '@shared/types'
import { ApiError, type EventRow, type HomeRow, type RealityBody, type ZoneRow, type ZonesBody } from './api'

const KIND: Record<string, { kind: EventKind; title: string }> = {
  EVT_FALL: { kind: 'fall', title: '넘어짐 의심' },
  EVT_INACTIVE: { kind: 'still', title: '오래 움직임 없음' },
  EVT_FIRE: { kind: 'fire', title: '불이나 연기 의심' },
  EVT_UNOBSERVED: { kind: 'unseen', title: '화면을 볼 수 없음' },
  EVT_EDGE: { kind: 'edge', title: '집 엣지 다시 연결' },
}
const GRADE: Record<string, EventGrade> = { SEV_URGENT: 'urgent', SEV_CAUTION: 'caution', SEV_INFO: 'info' }
const FEEDBACK: Record<FeedbackKind, string> = { danger: 'FB_TRUE', false_alarm: 'FB_FALSE_ALARM', unsure: 'FB_UNSURE' }
const REPLAY: Record<string, EventItem['replay']> = { READY: 'ready', PENDING: 'waiting', NONE: 'none' }
const RAW: Record<string, EventItem['original']['state']> = { READY: 'ready', PENDING: 'waiting', EXPIRED: 'expired', NONE: 'none' }

export const toFeedbackCode = (f: FeedbackKind) => FEEDBACK[f]
const fromFeedbackCode = (code: string | null) =>
  (Object.keys(FEEDBACK) as FeedbackKind[]).find((k) => FEEDBACK[k] === code) ?? null

export const toHome = (r: HomeRow): Home => ({
  id: r.home_id,
  name: r.name,
  role: r.role === 'PRIMARY' ? 'primary' : 'family',
  edge: { online: r.edge_online, lastSeenAt: r.edge_last_seen_ts_ms },
  openEvents: r.open_event_count,
})

export function toEvent(r: EventRow): EventItem {
  const known = KIND[r.event_code] ?? { kind: 'unseen' as const, title: '확인이 필요한 사건' }
  const title = r.event_code === 'EVT_UNOBSERVED' && r.camera_no ? `카메라 ${r.camera_no} 가려짐` : known.title
  return {
    id: r.event_id,
    kind: known.kind,
    grade: GRADE[r.severity] ?? 'caution',
    at: r.event_ts_ms,
    title,
    description: r.description,
    cameraNo: r.camera_no,
    feedback: fromFeedbackCode(r.feedback_code),
    replay: REPLAY[r.replay_status] ?? 'none',
    original: { state: RAW[r.raw_status] ?? 'none', until: r.raw_expires_ts_ms },
  }
}

export const toEvents = (rows: EventRow[]) => rows.map(toEvent).sort((a, b) => b.at - a.at)

/** 받은 좌표를 0.1초 칸에 놓는다. 빠진 칸은 추정 불가로 남긴다. */
export function toReplay(body: RealityBody): ReplayData {
  const rows = body.frames
  if (rows.length < 2) throw new ApiError('broken_data')
  const startedAt = rows[0].ts_ms
  const count = Math.round((rows[rows.length - 1].ts_ms - startedAt) / 1000 / STEP) + 1
  if (!(count >= 2 && count <= 1000)) throw new ApiError('broken_data')
  const frames: Frame[] = Array.from({ length: count }, (_, i) => ({ t: round(i * STEP), observable: false, joints: emptyJoints() }))
  let before = -Infinity
  for (const row of rows) {
    if (row.joints.length !== JOINT_COUNT || row.ts_ms <= before) throw new ApiError('broken_data')
    before = row.ts_ms
    const f = frames[Math.round((row.ts_ms - startedAt) / 1000 / STEP)]
    if (!f) throw new ApiError('broken_data')
    f.joints = row.joints.map((j) => (j?.every(Number.isFinite) ? { x: j[0], y: j[1], z: j[2], score: j[3] } : null))
    f.observable = row.observable && f.joints.some(Boolean)
  }
  const duration = round((count - 1) * STEP)
  return {
    eventId: body.event_id,
    startedAt,
    duration,
    eventAt: Math.min(Math.max((body.event_ts_ms - startedAt) / 1000, 0), duration),
    frames,
    assets: body.assets && { room: body.assets.room_version, person: body.assets.person_version },
  }
}
const emptyJoints = () => Array.from({ length: JOINT_COUNT }, () => null)
const round = (n: number) => Math.round(n * 1000) / 1000

const ZONE_TYPES: ZoneType[] = ['BED', 'CHAIR', 'DOOR', 'DANGER']
export const toZones = (b: ZonesBody): ZoneSet => ({
  version: b.version,
  zones: b.zones.map((z): Zone => ({
    id: z.zone_id,
    name: z.name,
    type: ZONE_TYPES.find((t) => t === z.type) ?? 'DANGER',
    height: z.height_m,
    points: z.points,
  })),
})
export const fromZone = (z: Zone): ZoneRow => ({ zone_id: z.id, name: z.name.trim(), type: z.type, height_m: z.height, points: z.points })

/** 서버에 보내기 전에 room_zones 규칙을 먼저 본다. */
export const zonesValid = (zones: Zone[]) =>
  zones.length <= 50 &&
  zones.every(
    (z) =>
      z.name.trim().length > 0 && z.name.length <= 40 && ZONE_TYPES.includes(z.type) &&
      Number.isFinite(z.height) && z.height >= 0 && z.height <= 5 &&
      z.points.length >= 3 && z.points.length <= 32 &&
      z.points.every((p) => p.length === 2 && p.every((n) => Number.isFinite(n) && Math.abs(n) <= 50)),
  )
