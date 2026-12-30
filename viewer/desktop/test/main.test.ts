import { mkdtemp, readFile } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { createCipheriv, randomBytes } from 'node:crypto'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { gapsOf, poseAt, stepTime } from '@viewer/core/timeline'
import type { Push, Result, Zone } from '@shared/types'
import { createFake } from '../fake'
import { fakeReality } from '../fake/motion'
import { SessionManager } from '../main/auth/session'
import { createHandlers, toResult } from '../main/ipc/handlers'
import { clipInfo, createDeviceKeys, openClip, sealKeyFor } from '../main/keys/clip'
import { Secrets } from '../main/keys/secrets'
import type { Api } from '../main/services/api'
import { Originals } from '../main/services/original'
import { toReplay, zonesValid } from '../main/services/toView'
import { SettingsStore } from '../main/settings/store'

const lock = { available: () => true, seal: (t: string) => Buffer.from(Buffer.from(t).map((b) => b ^ 90)), open: (b: Buffer) => Buffer.from(b.map((x) => x ^ 90)).toString() }

async function setup(wrap: (api: Api) => Api = (a) => a, dir?: string) {
  const folder = dir ?? (await mkdtemp(path.join(os.tmpdir(), 'vw-')))
  const api = wrap(createFake(100))
  const pushes: Push[] = []
  const secrets = new Secrets(path.join(folder, 'secrets.bin'), lock)
  const session: SessionManager = new SessionManager(api, secrets, { deviceName: 'PC', push: (p) => pushes.push(p), onClosed: () => originals.close(), pollMs: 15, retryMs: 15 })
  const originals = new Originals(api, session)
  const handlers = createHandlers({ api, session, originals, settings: new SettingsStore(path.join(folder, 's.json')), onTheme: () => {}, restart: () => {} })
  const call = (name: keyof typeof handlers, ...args: unknown[]) => toResult(() => handlers[name](...args)) as Promise<Result<never>>
  const until = (state: string) => vi.waitFor(() => expect(session.current.state).toBe(state), { timeout: 3000, interval: 5 })
  const signIn = async () => {
    await session.start()
    await call('login.start')
    await until('ready')
  }
  return { api, session, originals, secrets, pushes, call, until, signIn, folder }
}

describe('로그인', () => {
  it('QR 승인, 주보호자 승인을 차례로 거친다', async () => {
    const s = await setup()
    await s.session.start()
    expect(s.session.current.state).toBe('signedOut')
    expect(await s.call('login.start')).toMatchObject({ ok: true, data: { content: expect.stringContaining('user_code=') } })
    await s.until('pending')
    expect(s.session.current).toMatchObject({ confirmCode: '730264' })
    await s.until('ready')
  })
  it('거부와 만료를 알린다', async () => {
    const s = await setup()
    await s.session.start()
    s.api.trial!.run('denyQr')
    await s.call('login.start')
    await vi.waitFor(() => expect(s.pushes).toContainEqual({ type: 'login', outcome: 'denied' }))
    s.api.trial!.run('denyQr')
    s.api.trial!.run('expireQr')
    await s.call('login.start')
    await vi.waitFor(() => expect(s.pushes).toContainEqual({ type: 'login', outcome: 'expired' }))
  })
  it('껐다 켜면 로그인이 이어지고, 파일에 토큰이 그대로 보이지 않는다', async () => {
    const a = await setup()
    await a.signIn()
    const raw = await readFile(path.join(a.folder, 'secrets.bin'), 'latin1')
    expect(raw).not.toContain('trial-refresh')
    const b = await setup((x) => x, a.folder)
    await b.session.start()
    expect(b.session.current.state).toBe('ready')
  })
  it('다섯 요청이 함께 만료돼도 갱신은 한 번', async () => {
    let refreshes = 0
    const s = await setup((api) => ({ ...api, auth: { ...api.auth, refresh: (t) => (refreshes++, api.auth.refresh(t)) } }))
    await s.signIn()
    s.api.trial!.run('tokenOld')
    const all = await Promise.all(Array.from({ length: 5 }, () => s.call('homes.list')))
    expect(all.every((r) => r.ok)).toBe(true)
    expect(refreshes).toBe(1)
  })
  it('차단되면 키와 토큰을 지운다. 로그아웃은 키를 남긴다', async () => {
    const s = await setup()
    await s.signIn()
    await s.call('session.logout')
    expect(s.secrets.current).toMatchObject({ refreshToken: null, device: { userId: 'user-1' } })
    await s.call('login.start')
    await s.until('ready')
    s.api.trial!.run('block')
    expect(await s.call('homes.list')).toEqual({ ok: false, code: 'device_blocked' })
    expect(s.session.current).toEqual({ state: 'signedOut', reason: 'blocked' })
    await vi.waitFor(() => expect(s.secrets.current).toEqual({ refreshToken: null, device: null }))
  })
  it('끊기면 읽기는 세 번, 저장은 한 번만 보낸다', async () => {
    const n = { list: 0, send: 0 }
    const s = await setup((api) => ({
      ...api,
      events: { ...api.events, list: (...a) => (n.list++, api.events.list(...a)) },
      feedback: { send: (...a) => (n.send++, api.feedback.send(...a)) },
    }))
    await s.signIn()
    s.api.trial!.run('offline')
    expect(await s.call('events.list', 'home-1')).toEqual({ ok: false, code: 'unavailable' })
    expect(await s.call('feedback.send', 'evt-fall', 'danger')).toEqual({ ok: false, code: 'unavailable' })
    expect(n).toEqual({ list: 3, send: 1 })
  })
})

describe('사건과 답변', () => {
  it('목록은 최신순이고 답변이 남는다', async () => {
    const s = await setup()
    await s.signIn()
    const list = async () => ((await s.call('events.list', 'home-1')) as unknown as { data: { id: string; at: number; feedback: string }[] }).data
    const a = await list()
    expect(a.map((e) => e.at)).toEqual(a.map((e) => e.at).toSorted((x, y) => y - x))
    await s.call('feedback.send', 'evt-fall', 'unsure')
    expect((await list()).find((e) => e.id === 'evt-fall')?.feedback).toBe('unsure')
  })
  it('엉뚱한 값은 서버로 보내지 않는다', async () => {
    const s = await setup()
    await s.signIn()
    for (const args of [[3], ['../x'], [undefined]]) expect(await s.call('events.list', ...args)).toEqual({ ok: false, code: 'bad_request' })
    expect(await s.call('feedback.send', 'evt-fall', 'FB_TRUE')).toEqual({ ok: false, code: 'bad_request' })
    expect(await s.call('zones.save', 'home-1', { version: 7, zones: [{ id: 'a', name: 'a', points: [[0, 0]] }] })).toEqual({ ok: false, code: 'schema_error' })
  })
})

describe('방 구역', () => {
  it('다른 곳에서 먼저 저장했으면 덮어쓰지 않는다', async () => {
    const s = await setup()
    await s.signIn()
    const set = ((await s.call('zones.get', 'home-1')) as unknown as { data: { version: number; zones: Zone[] } }).data
    s.api.trial!.run('saveConflict')
    expect(await s.call('zones.save', 'home-1', set)).toEqual({ ok: false, code: 'version_conflict' })
    expect(await s.call('zones.get', 'home-1')).toMatchObject({ data: { version: 8 } })
    expect(await s.call('zones.save', 'home-1', { ...set, version: 8 })).toMatchObject({ data: { version: 9 } })
  })
  it('점 개수와 높이를 본다', () => {
    const z: Zone = { id: 'a', name: '침대', type: 'BED', height: 0.5, points: [[0, 0], [1, 0], [1, 1]] }
    expect(zonesValid([z])).toBe(true)
    expect(zonesValid([{ ...z, points: z.points.slice(1) }])).toBe(false)
    expect(zonesValid([{ ...z, height: 7.2 }])).toBe(false)
  })
})

describe('원본 영상', () => {
  const sample = randomBytes(5000)
  const seal = async (eventId: string, pub: string) => {
    const [key, nonce] = [randomBytes(32), randomBytes(12)]
    const c = createCipheriv('aes-256-gcm', key, nonce)
    c.setAAD(clipInfo(eventId))
    return { cipher: Buffer.concat([c.update(sample), c.final(), c.getAuthTag()]), nonce: nonce.toString('base64'), ...(await sealKeyFor(pub, eventId, key)) }
  }
  it('이 PC의 키로만, 그 사건으로만 풀린다', async () => {
    const [mine, other] = [await createDeviceKeys(), await createDeviceKeys()]
    const s = await seal('e1', mine.publicKey)
    expect((await openClip({ eventId: 'e1', privateKey: mine.privateKey, ...s })).equals(sample)).toBe(true)
    await expect(openClip({ eventId: 'e1', privateKey: other.privateKey, ...s })).rejects.toThrow()
    await expect(openClip({ eventId: 'e2', privateKey: mine.privateKey, ...s })).rejects.toThrow()
    s.cipher[100] ^= 1
    await expect(openClip({ eventId: 'e1', privateKey: mine.privateKey, ...s })).rejects.toThrow()
  })
  it('본인 확인이 오래되면 막고, 닫으면 주소가 죽는다', async () => {
    const device: { key: string } = { key: '' }
    const s = await setup((api) => ({
      ...api,
      account: { ...api.account, registerDevice: (t, b) => ((device.key = b.public_key), api.account.registerDevice(t, b)) },
      replay: {
        ...api.replay,
        raw: async (t, id) => {
          await api.replay.raw(t, id).catch((e) => {
            if (e.code !== 'not_found') throw e
          })
          const { enc, wrappedKey, nonce, cipher } = await seal(id, device.key)
          blob = cipher
          return { clip_url: 'x', camera_no: 2, enc, wrapped_key: wrappedKey, nonce }
        },
        download: async () => blob,
      },
    }))
    let blob: Uint8Array = Buffer.alloc(0)
    await s.signIn()
    s.api.trial!.run('authOld')
    expect(await s.call('original.open', 'evt-fall')).toEqual({ ok: false, code: 'insufficient_user_authentication' })
    await s.call('confirm.start')
    await vi.waitFor(() => expect(s.pushes).toContainEqual({ type: 'confirm', outcome: 'approved' }))
    const r = (await s.call('original.open', 'evt-fall')) as unknown as { ok: true; data: { url: string } }
    expect(r.ok).toBe(true)
    const token = r.data.url.split('/').at(-1)!
    const part = s.originals.serve(token, 'bytes=10-19')
    expect(part.status).toBe(206)
    expect(Buffer.from(await part.arrayBuffer()).equals(sample.subarray(10, 20))).toBe(true)
    expect(s.originals.serve(token, 'bytes=9000-').status).toBe(416)
    await s.call('original.close')
    expect(s.originals.serve(token, null).status).toBe(404)
  })
  it('푸는 중에 닫으면 주소를 만들지 않는다', async () => {
    const s = await setup()
    await s.signIn()
    const opening = s.call('original.open', 'evt-fall')
    await s.call('original.close')
    expect(await opening).toEqual({ ok: false, code: 'cancelled' })
  })
  it('아직 안 온 것과 기한이 지난 것을 나눠 알린다', async () => {
    const s = await setup()
    await s.signIn()
    expect(await s.call('original.open', 'evt-fall-old')).toEqual({ ok: false, code: 'not_ready' })
    expect(await s.call('original.open', 'evt-still')).toEqual({ ok: false, code: 'expired' })
  })
})

describe('20초 좌표', () => {
  const at = 1_800_000_000_000
  const body = () => fakeReality('e', at, 'fall', null)
  let data: ReturnType<typeof toReplay>
  beforeEach(() => void (data = toReplay(body())))
  it('사건 시점은 10초, 추정 불가 구간은 그대로 남는다', () => {
    expect(data).toMatchObject({ duration: 20, eventAt: 10, startedAt: at - 10_000 })
    expect(gapsOf(data.frames).map((g) => [g.from, Number(g.to.toFixed(1))])).toEqual([[3, 4.4]])
  })
  it('두 칸 사이만 잇고 못 본 관절은 지어내지 않는다', () => {
    const [a, b, mid] = [poseAt(data, 1)![0]!, poseAt(data, 1.1)![0]!, poseAt(data, 1.05)![0]!]
    expect(mid.x).toBeCloseTo((a.x + b.x) / 2)
    expect(poseAt(data, 3.5)).toBeNull()
    expect(poseAt(data, 2.95)).toBeNull()
    expect(poseAt(data, 12.4)![9]).toBeNull()
    expect(poseAt(data, 12.4)![0]).not.toBeNull()
  })
  it('빠진 칸은 추정 불가로 둔다', () => {
    const b = body()
    b.frames.splice(50, 3)
    expect(toReplay(b).frames.slice(50, 53).every((f) => !f.observable)).toBe(true)
    expect(toReplay(b).frames).toHaveLength(201)
  })
  it('관절 수나 순서가 틀리면 열지 않는다', () => {
    const b = body()
    b.frames[5].joints.pop()
    expect(() => toReplay(b)).toThrow('broken_data')
    const c = body()
    c.frames.reverse()
    expect(() => toReplay(c)).toThrow('broken_data')
  })
  it('넘어지는 동안 바닥 아래로 가거나 순간 이동하지 않는다', () => {
    data.frames.forEach((f, i) => {
      if (!f.observable) return
      for (const [n, j] of f.joints.entries()) {
        if (!j) continue
        expect(j.z).toBeGreaterThan(0)
        const p = data.frames[i - 1]?.joints[n]
        if (p) expect(Math.hypot(j.x - p.x, j.y - p.y, j.z - p.z)).toBeLessThan(0.45)
      }
    })
  })
  it('한 칸 이동은 0.1초 눈금에 맞고 끝을 넘지 않는다', () => {
    expect(stepTime(12.44, 1, 20)).toBeCloseTo(12.5)
    expect(stepTime(20, 1, 20)).toBe(20)
    expect(stepTime(0, -1, 20)).toBe(0)
  })
})
