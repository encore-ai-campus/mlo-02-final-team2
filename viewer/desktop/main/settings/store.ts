import { readFile, writeFile } from 'node:fs/promises'
import type { Settings } from '@shared/types'

export class SettingsStore {
  private value: Settings = { theme: 'light' }
  constructor(private readonly file: string) {}

  get current(): Settings {
    return this.value
  }
  async load(): Promise<void> {
    try {
      const v = JSON.parse(await readFile(this.file, 'utf8')) as Partial<Settings>
      if (v.theme === 'dark') this.value = { theme: 'dark' }
    } catch {
      // 처음 켰거나 파일이 깨졌다. 기본값으로 시작한다.
    }
  }
  async set(next: Settings): Promise<Settings> {
    this.value = next
    await writeFile(this.file, JSON.stringify(next))
    return next
  }
}
