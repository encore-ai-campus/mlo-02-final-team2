import { expect, signIn, test, trial } from './app'

test.beforeEach(async ({ page }) => {
  await signIn(page)
  await page.getByRole('link', { name: '방 구역' }).click()
  await expect(page.getByText('구역 3개')).toBeVisible()
})

test('점을 찍어 구역을 만들고 저장한다', async ({ page }) => {
  await page.getByRole('button', { name: '점 찍기' }).click()
  const box = (await page.getByTestId('zone-canvas').boundingBox())!
  const spot = (x: number, y: number) => page.mouse.click(box.x + box.width * x, box.y + box.height * y)
  for (const [x, y] of [[0.42, 0.62], [0.58, 0.62], [0.58, 0.72], [0.42, 0.72]]) await spot(x, y)
  await expect(page.getByText('점 4개 · 그리는 중')).toBeVisible()
  await page.getByRole('button', { name: '되돌리기' }).click()
  await expect(page.getByText('점 3개 · 그리는 중')).toBeVisible()
  await spot(0.42, 0.62)
  await expect(page.getByText('침대 · 점 3개 · 높이 0.10 m')).toBeVisible()
  await page.getByLabel('이름').fill('낮잠 자리')
  await page.getByLabel('높이').fill('9')
  await expect(page.getByText('0에서 5 사이의 숫자로 적어 주세요.')).toBeVisible()
  await expect(page.getByRole('button', { name: '저장', exact: true })).toBeDisabled()
  await page.getByLabel('높이').fill('0.2')
  await page.getByRole('button', { name: '저장', exact: true }).click()
  await expect(page.getByText('저장했어요.')).toBeVisible()
  await page.getByRole('link', { name: '사건', exact: true }).click()
  await page.getByRole('link', { name: '방 구역' }).click()
  await expect(page.getByRole('button', { name: /낮잠 자리/ })).toBeVisible()
})

test('다른 기기가 먼저 저장했으면 고르게 한다', async ({ page }) => {
  await trial(page, '구역 저장 충돌')
  await page.getByLabel('이름').fill('내가 고친 이름')
  await page.getByRole('button', { name: '저장', exact: true }).click()
  await expect(page.getByRole('heading', { name: '다른 기기에서 먼저 바뀌었어요' })).toBeVisible()
  await page.getByRole('button', { name: '내 내용으로 저장' }).click()
  await expect(page.getByText('저장했어요.')).toBeVisible()
  await expect(page.getByRole('button', { name: /내가 고친 이름/ })).toBeVisible()
})

test('저장하지 않고 떠나려 하면 묻는다', async ({ page }) => {
  await page.getByLabel('이름').fill('바꾸다 만 이름')
  await page.getByRole('link', { name: '사건', exact: true }).click()
  await page.getByRole('button', { name: '계속 고치기' }).click()
  await expect(page.getByLabel('이름')).toHaveValue('바꾸다 만 이름')
  await page.getByRole('link', { name: '사건', exact: true }).click()
  await page.getByRole('button', { name: '저장하지 않고 나가기' }).click()
  await expect(page.getByTestId('clock')).toBeVisible()
})
