import type { Push, QrTicket, Session } from '@shared/types'
import { createDeviceKeys } from '../keys/clip'
import type { Secrets } from '../keys/secrets'
import { type Api, ApiError, type TokenSet } from '../services/api'
import { DeviceFlow } from './deviceFlow'

type Options = { deviceName: string; push(p: Push): void; onClosed(): void; pollMs?: number; retryMs?: number }

/** 로그인 상태와 토큰. 모든 서버 요청은 call()을 지난다. */
export class SessionManager {
  private session: Session = { state: 'starting', offline: false }
  private access: string | null = null
  private user: { id: string; name: string } | null = null
  private refreshing: Promise<void> | null = null
  private online = true
  private round = 0
  private timer: NodeJS.Timeout | undefined
  private readonly login: DeviceFlow
  private readonly confirm: DeviceFlow

  constructor(private readonly api: Api, private readonly secrets: Secrets, private readonly opt: Options) {
    this.login = new DeviceFlow(api.auth)
    this.confirm = new DeviceFlow(api.auth)
  }

  get current(): Session {
    return this.session
  }
  get privateKey(): string | null {
    return this.secrets.current.device?.privateKey ?? null
  }

  async start(): Promise<void> {
    await this.secrets.load()
    await this.resume()
  }

  private async resume(): Promise<void> {
    const saved = this.secrets.current.refreshToken
    if (!saved) return this.set({ state: 'signedOut' })
    try {
      await this.enter(await this.api.auth.refresh(saved))
    } catch (e) {
      if (e instanceof ApiError && e.code === 'unavailable') {
        this.set({ state: 'starting', offline: true })
        this.timer = setTimeout(() => void this.resume(), this.opt.retryMs ?? 5000)
      } else await this.fail(e)
    }
  }

  startLogin(): Promise<QrTicket> {
    return this.login.start(async (outcome, tokens) => {
      if (!tokens) return this.opt.push({ type: 'login', outcome })
      try {
        await this.enter(tokens)
      } catch (e) {
        await this.fail(e)
        this.opt.push({ type: 'login', outcome: 'failed' })
      }
    })
  }
  cancelLogin(): void {
    this.login.cancel()
  }

  startConfirm(): Promise<QrTicket> {
    return this.confirm.start(async (outcome, tokens) => {
      if (tokens) {
        // 다른 사람의 폰으로 승인했으면 새 토큰을 버린다.
        if (tokens.user_id !== this.user?.id) return this.opt.push({ type: 'confirm', outcome: 'denied' })
        await this.keep(tokens)
      }
      this.opt.push({ type: 'confirm', outcome })
    })
  }
  cancelConfirm(): void {
    this.confirm.cancel()
  }

  /** 로그아웃은 개인키를 남긴다. 다시 로그인할 때 승인을 또 받지 않게 하려는 것이다. */
  async logout(): Promise<void> {
    await this.leave({ state: 'signedOut' }, false)
  }

  async call<T>(fn: (token: string) => Promise<T>, kind: 'read' | 'write' = 'read'): Promise<T> {
    const round = this.round
    let refreshed = false
    for (let attempt = 0; ; attempt++) {
      if (!this.access || round !== this.round) throw new ApiError('unauthorized')
      try {
        const r = await fn(this.access)
        this.setOnline(true)
        // 기다리는 사이 로그아웃했으면 이전 사람의 자료를 넘기지 않는다.
        if (round !== this.round) throw new ApiError('cancelled')
        return r
      } catch (e) {
        const code = e instanceof ApiError ? e.code : 'unknown'
        if (code !== 'unavailable') this.setOnline(true)
        if (code === 'unauthorized' && !refreshed && round === this.round) {
          refreshed = true
          await this.refreshOnce()
        } else if (code === 'device_blocked') {
          if (round === this.round) await this.leave({ state: 'signedOut', reason: 'blocked' }, true)
          throw e
        } else if (code === 'unavailable') {
          if (kind === 'write' || attempt >= 2) {
            this.setOnline(false)
            throw e
          }
          await new Promise((r) => setTimeout(r, 200 * 3 ** attempt))
        } else throw e
      }
    }
  }

  setOnline(online: boolean): void {
    if (online === this.online) return
    this.online = online
    this.opt.push({ type: 'online', online })
  }

  /** 여러 요청이 함께 만료돼도 갱신은 한 번만 한다. */
  private refreshOnce(): Promise<void> {
    this.refreshing ??= (async () => {
      try {
        const saved = this.secrets.current.refreshToken
        if (!saved) throw new ApiError('unauthorized')
        await this.keep(await this.api.auth.refresh(saved))
      } catch (e) {
        if (!(e instanceof ApiError && e.code === 'unavailable')) await this.fail(e)
        throw e
      } finally {
        this.refreshing = null
      }
    })()
    return this.refreshing
  }

  private async keep(t: TokenSet): Promise<void> {
    this.access = t.access_token
    this.user = { id: t.user_id, name: t.display_name }
    await this.secrets.save({ refreshToken: t.refresh_token })
  }

  private async enter(t: TokenSet): Promise<void> {
    const round = ++this.round
    await this.keep(t)
    let device = this.secrets.current.device
    if (device?.userId !== t.user_id) {
      device = { userId: t.user_id, id: null, ...(await createDeviceKeys()) }
      await this.secrets.save({ device })
    }
    const status = device.id
      ? await this.call((token) => this.api.account.device(token, device.id!))
      : await this.call((token) =>
          this.api.account.registerDevice(token, { public_key: device.publicKey, name: this.opt.deviceName, client_type: 'PC' }), 'write')
    if (round !== this.round) return
    if (!device.id) await this.secrets.save({ device: { ...device, id: status.client_device_id } })
    if (status.status === 'BLOCKED') return this.leave({ state: 'signedOut', reason: 'blocked' }, true)
    if (status.status === 'ACTIVE') return this.ready()
    this.set({ state: 'pending', userName: t.display_name, deviceName: this.opt.deviceName, confirmCode: status.confirm_code })
    this.waitApproval(status.client_device_id, round)
  }

  private waitApproval(id: string, round: number): void {
    this.timer = setTimeout(async () => {
      if (round !== this.round) return
      try {
        const s = await this.call((token) => this.api.account.device(token, id))
        if (round !== this.round) return
        if (s.status === 'ACTIVE') return this.ready()
        if (s.status === 'BLOCKED') return await this.leave({ state: 'signedOut', reason: 'blocked' }, true)
      } catch {
        // 끊김은 call()이 알렸다. 계속 묻는다.
      }
      if (round === this.round) this.waitApproval(id, round)
    }, this.opt.pollMs ?? 5000)
  }

  private ready(): void {
    this.set({ state: 'ready', userName: this.user!.name, deviceName: this.opt.deviceName })
  }

  private async fail(e: unknown): Promise<void> {
    if (e instanceof ApiError && e.code === 'device_blocked') return
    await this.leave({ state: 'signedOut', reason: 'expired' }, false)
  }

  private async leave(next: Session, wipeKeys: boolean): Promise<void> {
    this.round++
    clearTimeout(this.timer)
    this.login.cancel()
    this.confirm.cancel()
    this.access = null
    this.user = null
    this.opt.onClosed()
    this.set(next)
    await this.secrets.save(wipeKeys ? { refreshToken: null, device: null } : { refreshToken: null })
  }

  private set(s: Session): void {
    this.session = s
    this.opt.push({ type: 'session', session: s })
  }
}
