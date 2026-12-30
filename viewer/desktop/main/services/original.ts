import { randomUUID } from 'node:crypto'
import type { OriginalClip } from '@shared/types'
import type { SessionManager } from '../auth/session'
import { openClip } from '../keys/clip'
import { type Api, ApiError } from './api'

export const CLIP_ORIGIN = 'app://viewongi'

/** 풀린 원본은 여기 메모리에만, 한 번에 하나만 있다. */
export class Originals {
  private open_: { token: string; data: Buffer } | null = null
  private job: AbortController | null = null

  constructor(private readonly api: Api, private readonly session: SessionManager) {}

  async open(eventId: string): Promise<OriginalClip> {
    this.close()
    const job = (this.job = new AbortController())
    try {
      return await this.fetchAndOpen(eventId, job)
    } catch (e) {
      // 닫은 뒤에 온 오류는 보여 줄 필요가 없다.
      throw job.signal.aborted ? new ApiError('cancelled') : e
    }
  }

  private async fetchAndOpen(eventId: string, job: AbortController): Promise<OriginalClip> {
    const check = () => {
      if (job.signal.aborted) throw new ApiError('cancelled')
    }
    const raw = await this.session.call((t) => this.api.replay.raw(t, eventId))
    check()
    const privateKey = this.session.privateKey
    if (!privateKey) throw new ApiError('no_key')
    const cipher = await this.api.replay.download(raw.clip_url, job.signal)
    check()
    let data: Buffer
    try {
      data = await openClip({ eventId, privateKey, enc: raw.enc, wrappedKey: raw.wrapped_key, nonce: raw.nonce, cipher })
    } catch {
      throw new ApiError('broken_data')
    }
    if (job.signal.aborted) data.fill(0)
    check()
    const token = randomUUID()
    this.open_ = { token, data }
    return { url: `${CLIP_ORIGIN}/clip/${token}`, cameraNo: raw.camera_no }
  }

  close(): void {
    this.job?.abort()
    this.job = null
    this.open_?.data.fill(0)
    this.open_ = null
  }

  /** <video>는 필요한 부분만 나눠 달라고 한다(Range). */
  serve(token: string, range: string | null): Response {
    if (!this.open_ || this.open_.token !== token) return new Response(null, { status: 404 })
    const { data } = this.open_
    const headers: Record<string, string> = { 'content-type': 'video/mp4', 'accept-ranges': 'bytes', 'cache-control': 'no-store' }
    const m = /^bytes=(\d+)-(\d*)$/.exec(range ?? '')
    if (!m) return new Response(new Uint8Array(data), { headers: { ...headers, 'content-length': String(data.length) } })
    const from = Number(m[1])
    const to = Math.min(m[2] ? Number(m[2]) : Infinity, data.length - 1)
    if (from > to) return new Response(null, { status: 416, headers: { 'content-range': `bytes */${data.length}` } })
    return new Response(new Uint8Array(data.subarray(from, to + 1)), {
      status: 206,
      headers: { ...headers, 'content-length': String(to - from + 1), 'content-range': `bytes ${from}-${to}/${data.length}` },
    })
  }
}
