import { expect, test } from 'vitest'
import { type Draft, EMPTY, errorsOf, isDirty, openOf, reduce, toZones } from '../renderer/src/features/zones/model/draft'

const saved = [{ id: 'a', name: '의자', type: 'CHAIR' as const, height: 0.45, points: [[0, 0], [1, 0], [1, 1]] as [number, number][] }]
const loaded = reduce(EMPTY, { type: 'load', zones: saved })
const draw = (d: Draft, n: number) => Array.from({ length: n }).reduce<Draft>((x, _, i) => reduce(x, { type: 'point', at: [i, i * i] }), d)

test('불러온 그대로면 고친 것이 아니다', () => {
  expect(isDirty(loaded, saved)).toBe(false)
  expect(toZones(loaded)).toEqual(saved)
})
test('점이 셋이 안 되면 닫히지 않고, 32개에서 멈춘다', () => {
  const d = reduce(loaded, { type: 'start', id: 'b' })
  expect(openOf(reduce(draw(d, 2), { type: 'close' }))).toBeDefined()
  expect(openOf(reduce(draw(d, 3), { type: 'close' }))).toBeUndefined()
  expect(openOf(draw(d, 40))?.points).toHaveLength(32)
})
test('그리는 중에는 다른 구역을 고르거나 새로 시작하지 않는다', () => {
  const d = draw(reduce(loaded, { type: 'start', id: 'b' }), 1)
  expect(reduce(d, { type: 'select', id: 'a' })).toBe(d)
  expect(reduce(d, { type: 'start', id: 'c' })).toBe(d)
})
test('지운 것도 되돌릴 수 있다', () => {
  const gone = reduce(loaded, { type: 'remove' })
  expect(gone.zones).toHaveLength(0)
  const back = reduce(gone, { type: 'undo' })
  expect(toZones(back)).toEqual(saved)
  expect(isDirty(back, saved)).toBe(false)
})
test('이름과 높이 규칙', () => {
  const z = loaded.zones[0]
  expect(errorsOf({ ...z, name: ' ' }).name).toBeTruthy()
  for (const height of ['', 'abc', '-1', '5.1']) expect(errorsOf({ ...z, height }).height).toBeTruthy()
  expect(errorsOf({ ...z, height: '5' })).toEqual({})
})
