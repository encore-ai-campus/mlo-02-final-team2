import type { Frame, Joint, ReplayData } from './types'

export const STEP = 0.1

const mix = (a: number, b: number, k: number) => a + (b - a) * k

function mixJoint(a: Joint | null, b: Joint | null, k: number): Joint | null {
  // 한쪽이라도 못 봤으면 지어내지 않는다.
  if (!a || !b) return k < 0.001 ? a : null
  return { x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), z: mix(a.z, b.z, k), score: Math.min(a.score, b.score) }
}

/** t초의 관절. 추정할 수 없는 순간이면 null */
export function poseAt(data: ReplayData, t: number): (Joint | null)[] | null {
  const pos = Math.min(Math.max(t, 0), data.duration) / STEP
  const i = Math.min(Math.floor(pos + 1e-6), data.frames.length - 1)
  const a = data.frames[i]
  const b = data.frames[i + 1] ?? a
  if (!a?.observable) return null
  const k = Math.max(0, pos - i)
  if (k < 0.001) return a.joints
  if (!b.observable) return null
  return a.joints.map((j, n) => mixJoint(j, b.joints[n], k))
}

export type Gap = { from: number; to: number }

/** 타임라인에 빗금으로 그릴 추정 불가 구간 */
export function gapsOf(frames: Frame[]): Gap[] {
  const gaps: Gap[] = []
  for (const f of frames) {
    if (f.observable) continue
    const last = gaps.at(-1)
    if (last && f.t - last.to < STEP * 1.5) last.to = f.t
    else gaps.push({ from: f.t, to: f.t })
  }
  return gaps.map((g) => ({ from: g.from, to: g.to + STEP }))
}

export const clampTime = (t: number, duration: number) => Math.min(Math.max(t, 0), duration)
/** 한 칸 이동은 0.1초 눈금에 맞춘다. */
export const stepTime = (t: number, dir: 1 | -1, duration: number) =>
  clampTime(Math.round(t / STEP + dir) * STEP, duration)
