import { randomUUID } from 'node:crypto'
import type { Channel } from '@shared/bridge'
import type { ErrorCode, FeedbackKind, Result, Settings, ZoneSet } from '@shared/types'
import type { SessionManager } from '../auth/session'
import { type Api, ApiError } from '../services/api'
import type { Originals } from '../services/original'
import { fromZone, toEvents, toFeedbackCode, toHome, toReplay, toZones, zonesValid } from '../services/toView'
import type { SettingsStore } from '../settings/store'

type Deps = {
  api: Api; session: SessionManager; originals: Originals; settings: SettingsStore
  onTheme(s: Settings): void; restart(): void
}
const bad = (): never => {
  throw new ApiError('bad_request')
}
const id = (v: unknown): string => (typeof v === 'string' && /^[\w-]{1,64}$/.test(v) ? v : bad())
const isObject = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null
const answer = (v: unknown): FeedbackKind => (v === 'danger' || v === 'false_alarm' || v === 'unsure' ? v : bad())
const zoneSet = (v: unknown): ZoneSet => {
  if (!isObject(v) || !Number.isInteger(v.version) || !Array.isArray(v.zones)) return bad()
  const shaped = v.zones.every((z) => isObject(z) && typeof z.id === 'string' && typeof z.name === 'string' && Array.isArray(z.points))
  if (!shaped || !zonesValid((v as ZoneSet).zones)) throw new ApiError('schema_error')
  return v as ZoneSet
}

/** 화면의 부탁 하나에 함수 하나. 값 검사는 여기서 끝낸다. */
export function createHandlers({ api, session, originals, settings, onTheme, restart }: Deps): Record<Channel, (...args: unknown[]) => unknown> {
  return {
    'session.get': () => session.current,
    'session.logout': () => session.logout(),
    'login.start': () => session.startLogin(),
    'login.cancel': () => session.cancelLogin(),
    'confirm.start': () => session.startConfirm(),
    'confirm.cancel': () => session.cancelConfirm(),
    'homes.list': async () => (await session.call((t) => api.account.homes(t))).map(toHome),
    'events.list': async (home) => toEvents(await session.call((t) => api.events.list(t, id(home)))),
    'replay.load': async (event) => toReplay(await session.call((t) => api.replay.reality(t, id(event)))),
    'original.open': (event) => originals.open(id(event)),
    'original.close': () => originals.close(),
    'feedback.send': (event, a) => {
      const body = { request_id: randomUUID(), feedback_code: toFeedbackCode(answer(a)) }
      return session.call((t) => api.feedback.send(t, id(event), body), 'write')
    },
    'zones.get': async (home) => toZones(await session.call((t) => api.account.zones(t, id(home)))),
    'zones.save': async (home, set) => {
      const { version, zones } = zoneSet(set)
      const body = { base_version: version, zones: zones.map(fromZone) }
      return toZones(await session.call((t) => api.account.saveZones(t, id(home), body), 'write'))
    },
    'settings.get': () => settings.current,
    'settings.set': async (next) => {
      if (!isObject(next) || (next.theme !== 'light' && next.theme !== 'dark')) return bad()
      const saved = await settings.set({ theme: next.theme })
      onTheme(saved)
      return saved
    },
    'update.get': () => api.update.get(),
    'update.check': () => api.update.check(),
    'update.restart': () => restart(),
    'trial.list': () => api.trial?.list() ?? [],
    'trial.run': (name) => {
      api.trial?.run(id(name))
      return api.trial?.list() ?? []
    },
  }
}

/** 오류도 값으로 넘긴다. 예외로 넘기면 Electron이 문구만 남긴다. */
export async function toResult(run: () => unknown): Promise<Result<unknown>> {
  try {
    return { ok: true, data: (await run()) ?? null }
  } catch (e) {
    const code: ErrorCode = e instanceof ApiError ? e.code : 'unknown'
    if (code === 'unknown') console.error('[ipc]', e instanceof Error ? e.name : typeof e)
    return { ok: false, code }
  }
}
