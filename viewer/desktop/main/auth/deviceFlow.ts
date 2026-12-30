import type { QrOutcome, QrTicket } from '@shared/types'
import { ApiError, type AuthApi, type TokenSet } from '../services/api'

/** QR 하나의 일생: 띄우기 → 폰 승인 기다리기 → 끝. 로그인과 본인 확인이 함께 쓴다. */
export class DeviceFlow {
  private run = 0
  private timer: NodeJS.Timeout | undefined

  constructor(private readonly auth: AuthApi) {}

  async start(done: (outcome: QrOutcome, tokens: TokenSet | null) => void): Promise<QrTicket> {
    this.cancel()
    const run = this.run
    const code = await this.auth.startDevice()
    if (run !== this.run) throw new ApiError('cancelled')
    const expiresAt = Date.now() + code.expires_in * 1000
    let wait = code.interval
    const finish = (o: QrOutcome, t: TokenSet | null = null) => {
      if (run !== this.run) return
      this.cancel()
      done(o, t)
    }
    const poll = async () => {
      if (run !== this.run) return
      if (Date.now() >= expiresAt) return finish('expired')
      try {
        const r = await this.auth.pollDevice(code.device_code)
        if (r.status === 'approved') return finish('approved', r.tokens)
        if (r.status === 'denied' || r.status === 'expired') return finish(r.status)
        if (r.status === 'slow_down') wait += 5
      } catch (e) {
        // 잠깐 끊긴 것이면 QR이 살아 있는 동안 계속 묻는다.
        if (!(e instanceof ApiError && e.code === 'unavailable')) return finish('failed')
      }
      if (run === this.run) this.timer = setTimeout(poll, wait * 1000)
    }
    this.timer = setTimeout(poll, wait * 1000)
    return { content: code.verification_uri_complete, expiresAt }
  }

  cancel(): void {
    this.run++
    clearTimeout(this.timer)
  }
}
