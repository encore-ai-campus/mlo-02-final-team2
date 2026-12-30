import type { TrialAction, UpdateState } from '@shared/types'
import { type Api, ApiError, type EventRow, type RawBody, type Signal, type TokenSet, type ZonesBody } from '../main/services/api'
import { readSample, sealSample } from './clip'
import { fakeReality, type Scene } from './motion'

const MIN = 60_000
const HOUR = 60 * MIN
const DAY = 24 * HOUR

type FakeEvent = EventRow & { home_id: string; scene: Scene | null; assets: boolean }

function seedEvents(now: number): FakeEvent[] {
  const row = (e: Partial<FakeEvent> & Pick<FakeEvent, 'event_id' | 'event_code' | 'severity' | 'event_ts_ms'>): FakeEvent => ({
    home_id: 'home-1', description: null, camera_no: null, feedback_code: null, replay_status: 'READY', raw_status: 'NONE',
    raw_expires_ts_ms: null, scene: null, assets: false, ...e,
  })
  const until = (at: number) => ({ raw_expires_ts_ms: at + 30 * DAY })
  const fall = now - 42 * MIN
  const old = now - 3 * DAY + 5 * HOUR
  return [
    row({
      event_id: 'evt-fall', event_code: 'EVT_FALL', severity: 'SEV_URGENT', event_ts_ms: fall, camera_no: 2, raw_status: 'READY', ...until(fall),
      description: '걷다가 앞으로 넘어졌고, 그 뒤 10초 동안 일어나지 않았어요.', scene: 'fall', assets: true,
    }),
    row({
      event_id: 'evt-covered', event_code: 'EVT_UNOBSERVED', severity: 'SEV_CAUTION', event_ts_ms: now - 3.4 * HOUR, camera_no: 2,
      description: '카메라 2가 무언가에 가려졌어요. 가려진 동안에는 자세를 알 수 없어요.', scene: 'covered',
    }),
    row({
      event_id: 'evt-still', event_code: 'EVT_INACTIVE', severity: 'SEV_URGENT', event_ts_ms: now - 1.3 * DAY, camera_no: 1, raw_status: 'EXPIRED',
      description: '바닥에 누운 채로 오래 움직이지 않았어요.', feedback_code: 'FB_FALSE_ALARM', scene: 'still',
    }),
    row({
      event_id: 'evt-fall-old', event_code: 'EVT_FALL', severity: 'SEV_URGENT', event_ts_ms: old, camera_no: 1, raw_status: 'PENDING',
      feedback_code: 'FB_TRUE', scene: 'fall',
    }),
    row({
      event_id: 'evt-edge', event_code: 'EVT_EDGE', severity: 'SEV_INFO', event_ts_ms: now - 3.6 * DAY, replay_status: 'NONE',
      description: '끊겼던 집 엣지가 다시 연결됐어요.',
    }),
  ]
}

const seedZones = (): ZonesBody => ({
  version: 7,
  zones: [
    { zone_id: 'zone-1', name: '창가 탁자 의자', type: 'CHAIR', height_m: 0.45, points: [[2.1, 4.4], [2.2, 5.5], [1.1, 6.0], [-0.1, 5.6], [-0.3, 4.4], [0.8, 3.6]] },
    { zone_id: 'zone-2', name: '문 쪽 의자', type: 'CHAIR', height_m: 0.45, points: [[2.6, 0.6], [1.6, 1.5], [0.3, 0.9], [0.4, -0.6], [2.1, -0.7]] },
    { zone_id: 'zone-3', name: '이불 자리', type: 'BED', height_m: 0.1, points: [[0.2, 1.95], [1.7, 1.9], [1.75, 3.05], [0.3, 3.15]] },
  ],
})

/** speed를 올리면 시험이 빨리 끝난다. */
export function createFake(speed = Number(process.env.VIEWONGI_FAKE_SPEED) || 1): Api {
  const on = { slow: false, offline: false, denyQr: false, expireQr: false, saveConflict: false, feedbackFail: false }
  const events = seedEvents(Date.now())
  const zones = new Map<string, ZonesBody>([['home-1', seedZones()], ['home-2', { version: 1, zones: [] }]])
  const devices = new Map<string, { status: 'PENDING' | 'ACTIVE' | 'BLOCKED'; since: number; code: string }>()
  const codes = new Map<string, number>()
  const listeners = new Set<(s: Signal) => void>()
  const updateListeners = new Set<(s: UpdateState) => void>()
  const clips = new Map<string, Buffer>()
  const seen = new Set<string>()
  let update: UpdateState = { state: 'latest', version: '0.1.0' }
  let serial = 0
  let authAt = 0
  let valid = ''
  let blocked = false
  let myKey: string | null = null

  const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms / speed))
  const gate = async () => {
    await wait(on.slow ? 2000 : 120)
    if (on.offline) throw new ApiError('unavailable')
  }
  const guard = async (token: string) => {
    await gate()
    if (blocked) throw new ApiError('device_blocked')
    if (token !== valid) throw new ApiError('unauthorized')
  }
  const tokens = (): TokenSet => {
    valid = `trial-access-${++serial}`
    return { access_token: valid, refresh_token: `trial-refresh-${serial}`, expires_in: 900, user_id: 'user-1', display_name: '보호자' }
  }
  const tell = (event_id: string, is_new: boolean) => listeners.forEach((cb) => cb({ type: 'event', event_id, is_new }))
  const eventOf = (id: string) => events.find((e) => e.event_id === id) ?? fail('not_found')
  const fail = (code: ConstructorParameters<typeof ApiError>[0]): never => {
    throw new ApiError(code)
  }

  async function newEvent() {
    const id = `evt-new-${++serial}`
    const e: FakeEvent = {
      home_id: 'home-1', event_id: id, event_code: 'EVT_FALL', severity: 'SEV_URGENT', event_ts_ms: Date.now(), description: null, camera_no: 1,
      feedback_code: null, replay_status: 'PENDING', raw_status: 'PENDING', raw_expires_ts_ms: null, scene: 'fall', assets: false,
    }
    events.push(e)
    tell(id, true)
    // 설명과 자료는 알림보다 늦게 온다.
    await wait(4000)
    e.description = '방 가운데에서 앞으로 넘어졌어요.'
    tell(id, false)
    await wait(6000)
    Object.assign(e, { replay_status: 'READY', raw_status: 'READY', raw_expires_ts_ms: e.event_ts_ms + 30 * DAY })
    tell(id, false)
  }

  const toggles: Record<keyof typeof on, string> = {
    slow: '느린 응답 2초', offline: '연결 끊김', denyQr: 'QR 거부', expireQr: 'QR 만료', saveConflict: '구역 저장 충돌', feedbackFail: '답변 저장 실패',
  }
  const actions: Record<string, [string, () => void]> = {
    newEvent: ['새 사건 보내기', () => void newEvent()],
    tokenOld: ['로그인 만료', () => void (valid = '')],
    authOld: ['본인 확인 다시 하기', () => void (authAt = 0)],
    block: ['이 PC 차단', () => void (blocked = true)],
    update: ['새 버전 있음', () => {
      update = { state: 'ready', version: '0.2.0' }
      updateListeners.forEach((cb) => cb(update))
    }],
  }

  return {
    auth: {
      async startDevice() {
        await gate()
        const device_code = `code-${++serial}`
        codes.set(device_code, Date.now())
        const verification_uri_complete = `https://login.example.invalid/device?user_code=TRIAL-${String(serial).padStart(4, '0')}`
        return { device_code, verification_uri_complete, expires_in: on.expireQr ? 4 / speed : 120, interval: 1 / speed }
      },
      async pollDevice(code) {
        await gate()
        const since = codes.get(code)
        if (since === undefined) return { status: 'expired' }
        if (on.denyQr) return { status: 'denied' }
        if (on.expireQr || Date.now() - since < 3000 / speed) return { status: 'pending' }
        codes.delete(code)
        authAt = Date.now()
        blocked = false
        return { status: 'approved', tokens: tokens() }
      },
      async refresh(refresh) {
        await gate()
        if (blocked) throw new ApiError('device_blocked')
        return refresh.startsWith('trial-refresh-') ? tokens() : fail('unauthorized')
      },
    },
    account: {
      async registerDevice(token, body) {
        await guard(token)
        // 껐다 켜도 이 PC의 공개키를 알 수 있게 기기 번호에 담아 둔다.
        const id = `pc_${Buffer.from(body.public_key, 'base64').toString('base64url')}`
        const code = '730264'
        devices.set(id, { status: 'PENDING', since: Date.now(), code })
        myKey = body.public_key
        return { client_device_id: id, status: 'PENDING', confirm_code: code }
      },
      async device(token, id) {
        await guard(token)
        myKey = Buffer.from(id.slice(3), 'base64url').toString('base64')
        const d = devices.get(id)
        // 프로그램을 껐다 켜면 더미의 기억은 사라진다. 전에 승인된 것으로 본다.
        if (!d) return { client_device_id: id, status: 'ACTIVE', confirm_code: null }
        if (d.status === 'PENDING' && Date.now() - d.since > 5000 / speed) d.status = 'ACTIVE'
        return { client_device_id: id, status: d.status, confirm_code: d.code }
      },
      async homes(token) {
        await guard(token)
        const open = events.filter((e) => e.severity === 'SEV_URGENT' && !e.feedback_code).length
        return [
          { home_id: 'home-1', name: '어머니 댁', role: 'PRIMARY', edge_online: true, edge_last_seen_ts_ms: Date.now(), open_event_count: open },
          { home_id: 'home-2', name: '이모 댁', role: 'FAMILY', edge_online: false, edge_last_seen_ts_ms: Date.now() - 3 * HOUR, open_event_count: 0 },
        ]
      },
      async zones(token, home) {
        await guard(token)
        return structuredClone(zones.get(home) ?? fail('forbidden'))
      },
      async saveZones(token, home, body) {
        await guard(token)
        const now = zones.get(home) ?? fail('forbidden')
        if (home !== 'home-1') return fail('forbidden')
        if (on.saveConflict) {
          // 다른 PC가 먼저 저장한 것처럼 만든다.
          on.saveConflict = false
          now.version++
          now.zones = now.zones.map((z, i) => (i === 0 ? { ...z, name: '창가 자리' } : z))
        }
        if (body.base_version !== now.version) return fail('version_conflict')
        const next = { version: now.version + 1, zones: structuredClone(body.zones) }
        zones.set(home, next)
        return structuredClone(next)
      },
    },
    events: {
      async list(token, home) {
        await guard(token)
        return events.filter((e) => e.home_id === home).map(({ scene: _s, assets: _a, home_id: _h, ...row }) => ({ ...row }))
      },
      listen(cb) {
        listeners.add(cb)
        return () => listeners.delete(cb)
      },
    },
    replay: {
      async reality(token, id) {
        await guard(token)
        const e = eventOf(id)
        if (e.replay_status === 'PENDING') return fail('not_ready')
        if (!e.scene) return fail('not_found')
        return fakeReality(id, e.event_ts_ms, e.scene, e.assets ? { room_version: 3, person_version: 1 } : null)
      },
      async raw(token, id): Promise<RawBody> {
        await guard(token)
        const e = eventOf(id)
        if (e.raw_status === 'PENDING') return fail('not_ready')
        if (e.raw_status === 'EXPIRED') return fail('expired')
        if (e.raw_status !== 'READY') return fail('not_found')
        if (Date.now() - authAt > 10 * MIN) return fail('insufficient_user_authentication')
        const sample = await readSample()
        if (!sample || !myKey) return fail('not_found')
        const { cipher, ...keys } = await sealSample(sample, id, myKey)
        const clip_url = `trial://clip/${++serial}`
        clips.set(clip_url, cipher)
        return { clip_url, camera_no: e.camera_no ?? 1, ...keys }
      },
      async download(url, signal) {
        await gate()
        if (signal.aborted) return fail('cancelled')
        const cipher = clips.get(url) ?? fail('expired')
        clips.delete(url)
        return cipher
      },
    },
    feedback: {
      async send(token, id, body) {
        await guard(token)
        if (on.feedbackFail) return fail('unavailable')
        if (seen.has(body.request_id)) return
        seen.add(body.request_id)
        eventOf(id).feedback_code = body.feedback_code
      },
    },
    update: {
      get: () => update,
      async check() {
        await wait(900)
        return update
      },
      listen(cb) {
        updateListeners.add(cb)
        return () => updateListeners.delete(cb)
      },
    },
    trial: {
      list: (): TrialAction[] => [
        ...(Object.keys(toggles) as (keyof typeof on)[]).map((id) => ({ id, label: toggles[id], on: on[id] })),
        ...Object.entries(actions).map(([id, [label]]) => ({ id, label, on: null })),
      ],
      run(id) {
        if (id in toggles) {
          const k = id as keyof typeof on
          on[k] = !on[k]
          if (k === 'offline') listeners.forEach((cb) => cb({ type: 'online', online: !on.offline }))
        } else actions[id]?.[1]()
      },
    },
  }
}
