import type { RealityBody } from '../main/services/api'

/** 지어낸 20초 움직임. 좌표는 방 좌표계(m)이고 COCO 17점으로 낸다. */
type P = [number, number, number]
type Body = Record<'pel' | 'nek' | 'hed' | 'sL' | 'sR' | 'eL' | 'eR' | 'hL' | 'hR' | 'pL' | 'pR' | 'kL' | 'kR' | 'aL' | 'aR', P>

// 몸을 기준으로 한 자세. 앞은 -x, 왼쪽은 -y
const STUMBLE: Body = {
  pel: [0.55, 0, 0.78], nek: [0.28, 0, 1.18], hed: [0.17, 0, 1.29], sL: [0.32, -0.17, 1.12], sR: [0.32, 0.17, 1.12],
  eL: [0.08, -0.28, 1.02], eR: [0.12, 0.3, 0.97], hL: [-0.14, -0.3, 1.1], hR: [-0.1, 0.33, 1], pL: [0.55, -0.09, 0.76], pR: [0.55, 0.09, 0.76],
  kL: [0.36, -0.1, 0.42], kR: [0.72, 0.09, 0.4], aL: [0.46, -0.1, 0.07], aR: [1.04, 0.09, 0.16],
}
const FALL: Body = {
  pel: [0.3, 0, 0.46], nek: [-0.14, 0, 0.65], hed: [-0.27, 0, 0.7], sL: [-0.09, -0.17, 0.58], sR: [-0.09, 0.17, 0.58],
  eL: [-0.3, -0.25, 0.4], eR: [-0.26, 0.27, 0.42], hL: [-0.47, -0.26, 0.15], hR: [-0.42, 0.28, 0.18], pL: [0.31, -0.09, 0.44], pR: [0.31, 0.09, 0.44],
  kL: [0.4, -0.12, 0.08], kR: [0.46, 0.1, 0.12], aL: [0.8, -0.12, 0.07], aR: [0.86, 0.1, 0.1],
}
const LIE: Body = {
  pel: [0, 0, 0.14], nek: [-0.5, -0.01, 0.15], hed: [-0.66, -0.05, 0.12], sL: [-0.42, -0.13, 0.1], sR: [-0.41, 0.12, 0.21],
  eL: [-0.63, -0.3, 0.06], eR: [-0.26, -0.2, 0.2], hL: [-0.87, -0.36, 0.045], hR: [-0.42, -0.4, 0.05], pL: [0.01, -0.06, 0.11], pR: [0.02, 0.05, 0.19],
  kL: [0.38, -0.2, 0.075], kR: [0.31, -0.3, 0.17], aL: [0.78, -0.1, 0.06], aR: [0.68, -0.2, 0.08],
}

const mix = (a: number, b: number, k: number) => a + (b - a) * k
const mixP = (a: P, b: P, k: number): P => [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)]
const ease = (k: number) => k * k * (3 - 2 * k)
const mixBody = (a: Body, b: Body, k: number) => Object.fromEntries(Object.keys(a).map((n) => [n, mixP(a[n as keyof Body], b[n as keyof Body], k)])) as Body

/** 천천히 걷는 자세. phase는 걸음 위상 */
function walk(phase: number): Body {
  const s = Math.sin(phase)
  const lift = (v: number) => Math.max(0, v) * 0.09
  const c = Math.cos(phase)
  const bob = 0.012 * Math.cos(2 * phase)
  const leg = (dir: 1 | -1, y: number): [P, P, P] => [
    [0.75, y, 0.86 + bob], [0.72 - 0.13 * s * dir - 0.05 * Math.max(0, c * dir), y, 0.47 + lift(c * dir) * 0.5], [0.77 - 0.24 * s * dir, y, 0.08 + lift(c * dir)],
  ]
  const arm = (dir: 1 | -1, y: number): [P, P, P] => [
    [0.7, y, 1.28 + bob], [0.72 + 0.1 * s * dir, y * 1.3, 1.02 + bob], [0.62 + 0.17 * s * dir, y * 1.25, 0.8 + bob],
  ]
  const [pL, kL, aL] = leg(1, -0.09)
  const [pR, kR, aR] = leg(-1, 0.09)
  const [sL, eL, hL] = arm(1, -0.17)
  const [sR, eR, hR] = arm(-1, 0.17)
  return { pel: [0.75, 0, 0.88 + bob], nek: [0.69, 0, 1.36 + bob], hed: [0.65, 0, 1.5 + bob], sL, eL, hL, sR, eR, hR, pL, kL, aL, pR, kR, aR }
}

const FACING = (152 * Math.PI) / 180
const SPOT: [number, number] = [0.8, 2.3]
const PEL = 0.75

/** 문 쪽에서 들어와 방 가운데로 돌아 걷는 길 */
function path(k: number): { x: number; y: number; dir: number } {
  const end: [number, number] = [SPOT[0] - Math.cos(FACING) * PEL, SPOT[1] - Math.sin(FACING) * PEL]
  const a: [number, number] = [2.3, 0.1]
  const b: [number, number] = [end[0] + 0.75, end[1] - 0.45]
  const q = (i: 0 | 1) => (1 - k) ** 2 * a[i] + 2 * k * (1 - k) * b[i] + k * k * end[i]
  const d = (i: 0 | 1) => 2 * (1 - k) * (b[i] - a[i]) + 2 * k * (end[i] - b[i])
  return { x: q(0), y: q(1), dir: Math.atan2(d(1), d(0)) }
}

function place(b: Body, x: number, y: number, dir: number, offset: number): Body {
  const a = dir - Math.PI
  const [c, s] = [Math.cos(a), Math.sin(a)]
  return Object.fromEntries(
    Object.entries(b).map(([n, [px, py, pz]]) => [n, [c * (px - offset) - s * py + x, s * (px - offset) + c * py + y, pz]]),
  ) as Body
}

function fallAt(t: number): Body {
  if (t < 8.6) {
    const p = path(t / 8.6)
    return place(walk(t * 4.2), p.x, p.y, p.dir, PEL)
  }
  const last = path(1).dir
  const dir = mix(last, FACING, Math.min(1, (t - 8.6) / 0.6))
  const at = (b: Body) => place(b, SPOT[0], SPOT[1], dir, 0)
  if (t < 9.3) return at(mixBody(walk(8.6 * 4.2), STUMBLE, ease((t - 8.6) / 0.7)))
  if (t < 9.75) return at(mixBody(STUMBLE, FALL, (t - 9.3) / 0.45))
  if (t < 10.15) return at(mixBody(FALL, LIE, ease((t - 9.75) / 0.4)))
  // 넘어진 뒤에는 숨과 손만 조금 움직인다.
  const lie = structuredClone(LIE)
  const breath = 0.006 * Math.sin(t * 1.7)
  for (const n of ['nek', 'sL', 'sR'] as const) lie[n][2] += breath
  lie.hR[0] += 0.03 * Math.max(0, Math.sin(t * 0.9))
  return at(lie)
}

function stillAt(t: number): Body {
  const b = structuredClone(LIE)
  b.sR[2] += 0.006 * Math.sin(t * 1.5)
  return place(b, 1.7, 2.5, Math.PI / 2, 0)
}

function toCoco(b: Body): P[] {
  const up = sub(b.hed, b.nek)
  const side = sub(b.sR, b.sL)
  const fwd = norm(cross(side, up)).map((v) => -v) as P
  const right = norm(side)
  const at = (f: number, r: number, u: number): P => [0, 1, 2].map((i) => b.hed[i] + fwd[i] * f + right[i] * r + norm(up)[i] * u) as P
  return [at(0.1, 0, 0), at(0.08, -0.035, 0.03), at(0.08, 0.035, 0.03), at(0, -0.08, 0.01), at(0, 0.08, 0.01), b.sL, b.sR, b.eL, b.eR, b.hL, b.hR, b.pL, b.pR, b.kL, b.kR, b.aL, b.aR]
}
const sub = (a: P, b: P): P => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const cross = (a: P, b: P): P => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const norm = (a: P): P => {
  const l = Math.hypot(...a) || 1
  return [a[0] / l, a[1] / l, a[2] / l]
}

export type Scene = 'fall' | 'still' | 'covered'

export function fakeReality(eventId: string, eventTs: number, scene: Scene, assets: RealityBody['assets']): RealityBody {
  const from = eventTs - 10_000
  const r3 = (n: number) => Math.round(n * 1000) / 1000
  const frames = Array.from({ length: 201 }, (_, i) => {
    const t = i / 10
    const points = toCoco(scene === 'still' ? stillAt(t) : fallAt(t))
    const gap = scene === 'fall' ? t >= 3 && t < 4.4 : scene === 'covered' ? t >= 2 : false
    // 가려진 쪽 팔은 잠깐 못 본 것으로 둔다.
    const lost = scene === 'fall' && t >= 12 && t < 12.8 ? [7, 9] : []
    return {
      ts_ms: from + i * 100,
      observable: !gap,
      joints: points.map((p, n) => (gap || lost.includes(n) ? null : ([r3(p[0]), r3(p[1]), r3(p[2]), 0.9] as [number, number, number, number]))),
    }
  })
  return { event_id: eventId, event_ts_ms: eventTs, frames, assets }
}
