import { expect, launch, signIn, test, trial } from './app'

test('QR로 로그인하고 승인을 거쳐 사건 화면까지 간다', async ({ page }) => {
  await expect(page.getByRole('img', { name: '폰으로 스캔할 QR 코드' })).toBeVisible()
  await expect(page.getByText('730 264')).toBeVisible()
  await signIn(page)
  await expect(page.getByRole('heading', { name: '넘어짐 의심' })).toBeVisible()
})

test.describe('제 속도로', () => {
  test.use({ speed: 1 })
  test('폰에서 거부하면 알리고 다시 시도할 수 있다', async ({ page }) => {
    await trial(page, 'QR 거부')
    await expect(page.getByText('폰에서 로그인을 거부했어요')).toBeVisible()
    await trial(page, 'QR 거부')
    await page.getByRole('button', { name: '다시 로그인' }).click()
    await signIn(page)
  })
})

test('껐다 켜도 고른 밝기가 남고, 다시 로그인하면 이어서 쓴다', async ({ dir }) => {
  const first = await launch(dir)
  await signIn(first.page)
  await first.page.getByRole('link', { name: '설정' }).click()
  await first.page.getByRole('button', { name: '어두운 화면' }).click()
  await expect(first.page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await first.close()
  const second = await launch(dir)
  await expect(second.page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await signIn(second.page)
  await second.close()
})

test('차단되면 곧바로 로그인 화면으로 나온다', async ({ page }) => {
  await signIn(page)
  await trial(page, '이 PC 차단')
  await page.getByRole('link', { name: '방 구역' }).click()
  await expect(page.getByText('이 기기는 사용이 차단됐어요')).toBeVisible()
  await page.getByRole('button', { name: '로그인 화면으로' }).click()
  await expect(page.getByText('폰으로 QR을 스캔해')).toBeVisible()
})
