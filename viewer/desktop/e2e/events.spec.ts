import { existsSync } from 'node:fs'
import { expect, signIn, test, trial } from './app'

const at = (page: import('@playwright/test').Page) => page.getByRole('slider', { name: '재생 위치' })
const now = async (page: import('@playwright/test').Page) => Number(await at(page).inputValue())

test.beforeEach(({ page }) => signIn(page))

test('재생, 0.1초 이동, 사건 시점, 속도', async ({ page }) => {
  await expect(page.getByText('사건 1.0초 전')).toBeVisible()
  await page.getByRole('button', { name: '0.1초 뒤로' }).click()
  await expect(page.getByText('사건 1.1초 전')).toBeVisible()
  await page.getByRole('button', { name: '사건 시점으로' }).click()
  await expect(at(page)).toHaveValue('10')
  await page.getByLabel('속도').selectOption('2')
  await page.keyboard.press('Tab')
  await page.getByRole('button', { name: '재생', exact: true }).click()
  await expect.poll(() => now(page)).toBeGreaterThan(11)
  await page.getByRole('button', { name: '멈춤' }).click()
  const t = await now(page)
  await page.waitForTimeout(300)
  expect(await now(page)).toBe(t)
})

test('추정할 수 없는 구간에는 사람을 지어내지 않고 알린다', async ({ page }) => {
  await at(page).fill('3.5')
  await expect(page.getByText('이 구간은 자세를 추정할 수 없어요.')).toBeVisible()
})

test('리얼리티뷰가 없으면 시각을 지킨 채 3D 모델링 뷰로 돌아온다', async ({ page }) => {
  await at(page).fill('12')
  await page.getByRole('button', { name: '리얼리티뷰' }).click()
  await expect(page.getByText('실사 자료가 없어')).toBeVisible()
  await expect(page.getByRole('button', { name: '3D 모델링 뷰' })).toHaveAttribute('aria-pressed', 'true')
  await expect(at(page)).toHaveValue('12')
})

test('답변을 저장하고, 실패하면 저장된 척하지 않는다', async ({ page }) => {
  await trial(page, '답변 저장 실패')
  const yes = page.getByRole('button', { name: '위험이 맞았어요', exact: true })
  await yes.click()
  await expect(page.getByText('저장하지 못했어요. 다시 눌러 주세요.')).toBeVisible()
  await expect(yes).toHaveAttribute('aria-pressed', 'false')
  await trial(page, '답변 저장 실패')
  await yes.click()
  await expect(page.getByText('답변을 저장했어요.')).toBeVisible()
  await expect(yes).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByLabel('사건 목록').getByText('답변을 기다려요')).toHaveCount(0)
})

test('새 사건이 오면 띠로 알리고, 자료가 도착하면 저절로 열린다', async ({ page }) => {
  await trial(page, '새 사건 보내기')
  await page.getByRole('alert').getByRole('button', { name: '보기' }).click()
  await expect(page.getByText('자료가 아직 도착하지 않았어요')).toBeVisible()
  await expect(page.getByText('방 가운데에서 앞으로 넘어졌어요.')).toBeVisible()
  await expect(page.getByTestId('clock')).toBeVisible()
})

test('연결이 끊기면 알리고, 이어지면 사라진다', async ({ page }) => {
  await trial(page, '연결 끊김')
  await expect(page.getByText('연결이 끊겼어요.')).toBeVisible()
  await trial(page, '연결 끊김')
  await expect(page.getByText('연결이 끊겼어요.')).toBeHidden()
})

test('지워진 원본은 까닭을 알려 준다', async ({ page }) => {
  await page.getByLabel('사건 목록').getByRole('button', { name: /오래 움직임 없음/ }).click()
  await page.getByRole('button', { name: '원본 영상' }).click()
  await expect(page.getByText('볼 수 있는 기간이 지났어요')).toBeVisible()
})

test.describe('시험 영상이 있을 때', () => {
  test.skip(!process.env.VIEWONGI_EXE && !existsSync('fake/assets/original.mp4'), '시험 영상은 저장소에 없다')

  test('본인 확인을 다시 거쳐 원본이 재생되고 타임라인이 따라온다', async ({ page }) => {
    await trial(page, '본인 확인 다시 하기')
    await page.getByRole('button', { name: '원본 영상' }).click()
    await expect(page.getByRole('heading', { name: '본인 확인을 한 번 더 해 주세요' })).toBeVisible()
    const video = page.locator('video')
    await expect(video).toBeVisible({ timeout: 15_000 })
    await expect.poll(() => video.evaluate((v: HTMLVideoElement) => v.readyState)).toBeGreaterThan(1)
    await page.getByRole('button', { name: '재생', exact: true }).click()
    await expect.poll(() => now(page)).toBeGreaterThan(9.5)
    await at(page).fill('5')
    await expect.poll(() => video.evaluate((v: HTMLVideoElement) => v.currentTime)).toBeLessThan(8)
    // 닫으면 주소가 바로 죽는다.
    const src = await video.getAttribute('src')
    await page.getByRole('button', { name: '이 카메라 시점으로 3D 보기' }).click()
    await expect(page.getByRole('button', { name: '카메라 2 자리에서 보기' })).toHaveAttribute('aria-pressed', 'true')
    expect(await page.evaluate((u) => fetch(u).then((r) => r.status), src!)).toBe(404)
  })
})
