import { spawn } from 'node:child_process'
import { mkdtemp, rm } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { _electron, chromium, expect, type Page, test as base } from '@playwright/test'

const linux = ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
export type Running = { page: Page; close(): Promise<void> }

/** 보통은 out/을 켠다. VIEWONGI_EXE를 주면 다 만들어진 프로그램을 켠다. */
export async function launch(dir: string, speed = 5): Promise<Running> {
  const env = { ...(process.env as Record<string, string>), VIEWONGI_USER_DATA: dir, VIEWONGI_FAKE_SPEED: String(speed) }
  const flags = process.platform === 'linux' ? linux : []
  if (process.env.VIEWONGI_EXE) return launchExe(process.env.VIEWONGI_EXE, flags, env)
  const app = await _electron.launch({ args: ['.', ...flags], env })
  return { page: await app.firstWindow(), close: () => app.close() }
}

/** 배포용은 Node 디버거를 막아 두어 Playwright가 바로 켜지 못한다. 화면 쪽 디버그 주소로 붙는다. */
async function launchExe(exe: string, flags: string[], env: Record<string, string>): Promise<Running> {
  const child = spawn(exe, ['--remote-debugging-port=0', ...flags], { env })
  const ended = new Promise<void>((r) => child.once('exit', () => r()))
  const url = await new Promise<string>((ok, fail) => {
    child.stderr.on('data', (d) => {
      const m = /DevTools listening on (ws:\S+)/.exec(String(d))
      if (m) ok(m[1])
    })
    void ended.then(() => fail(new Error('프로그램이 켜지자마자 꺼졌다')))
  })
  const browser = await chromium.connectOverCDP(url)
  const context = browser.contexts()[0]
  const page = context.pages()[0] ?? (await context.waitForEvent('page'))
  return {
    page,
    close: async () => {
      await page.close()
      await ended
    },
  }
}

export const trial = async (page: Page, name: string) => {
  await page.getByRole('button', { name: '시험판' }).click()
  await page.getByRole('group', { name: '상황 만들기' }).getByRole('button', { name }).click()
  await page.keyboard.press('Escape')
}
export async function signIn(page: Page): Promise<void> {
  await page.getByRole('button', { name: /어머니 댁/ }).click({ timeout: 20_000 })
  await expect(page.getByTestId('clock')).toBeVisible()
}

type Fixtures = { speed: number; dir: string; page: Page; errors: string[] }
export const test = base.extend<Fixtures>({
  speed: [5, { option: true }],
  dir: async ({}, use) => {
    const dir = await mkdtemp(path.join(os.tmpdir(), 'viewongi-'))
    await use(dir)
    await rm(dir, { recursive: true, force: true, maxRetries: 5 })
  },
  errors: async ({}, use) => {
    const errors: string[] = []
    await use(errors)
    expect(errors).toEqual([])
  },
  page: async ({ dir, speed, errors }, use, info) => {
    const { page, close } = await launch(dir, speed)
    page.on('pageerror', (e) => errors.push(e.message))
    await use(page)
    if (info.status !== info.expectedStatus) await info.attach('화면', { body: await page.screenshot(), contentType: 'image/png' })
    await close()
  },
})
export { expect }
