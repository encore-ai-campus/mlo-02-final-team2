import { readFile, rename, writeFile } from 'node:fs/promises'
import type { DeviceKeys } from './clip'

export type Saved = { refreshToken: string | null; device: ({ userId: string; id: string | null } & DeviceKeys) | null }

export interface Lock {
  available(): boolean
  seal(text: string): Buffer
  open(data: Buffer): string
}
const EMPTY: Saved = { refreshToken: null, device: null }

/** 갱신 토큰과 개인키. Windows 보호 저장소로 잠근 것만 디스크에 쓴다. */
export class Secrets {
  private value: Saved = EMPTY
  private writing: Promise<void> = Promise.resolve()

  constructor(private readonly file: string, private readonly lock: Lock) {}

  get current(): Saved {
    return this.value
  }

  async load(): Promise<void> {
    if (!this.lock.available()) return
    try {
      this.value = { ...EMPTY, ...(JSON.parse(this.lock.open(await readFile(this.file))) as Saved) }
    } catch {
      // 없거나, 다른 Windows 계정에서 만든 파일이다. 새로 로그인하면 덮어쓴다.
      this.value = EMPTY
    }
  }

  save(patch: Partial<Saved>): Promise<void> {
    this.value = { ...this.value, ...patch }
    // 잠글 수 없으면 디스크에 남기지 않는다. 다시 켜면 로그인부터 한다.
    if (!this.lock.available()) return Promise.resolve()
    const data = this.lock.seal(JSON.stringify(this.value))
    this.writing = this.writing.catch(() => {}).then(async () => {
      await writeFile(this.file + '.tmp', data, { mode: 0o600 })
      await rename(this.file + '.tmp', this.file)
    })
    return this.writing
  }
}
