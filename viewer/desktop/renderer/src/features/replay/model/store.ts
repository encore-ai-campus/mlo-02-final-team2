import { create } from 'zustand'
import { clampTime, stepTime } from '@viewer/core/timeline'
import { CAMERAS, HOME_POSE, poseOfCamera } from '@viewer/core/room'
import type { CameraPose, ReplayData } from '@viewer/core/types'

export type ViewKind = 'skeleton' | 'reality' | 'original'
export const SPEEDS = [0.25, 0.5, 1, 1.5, 2]

type State = {
  data: ReplayData | null
  t: number
  playing: boolean
  speed: number
  view: ViewKind
  pose: CameraPose
  cameraNo: number | null
  joints: boolean
  /** 원본 영상이 돌 때는 영상이 시계를 맡는다. */
  videoLeads: boolean
  /** 다른 보기로 바꿔 보여 준 까닭 */
  notice: string | null
}
const START: State = {
  data: null, t: 0, playing: false, speed: 1, view: 'skeleton', pose: HOME_POSE, cameraNo: null, joints: false, videoLeads: false, notice: null,
}

/** 재생 상태는 여기 하나뿐이다. 세 보기와 타임라인이 같은 t를 본다. */
export const useReplay = create<State>(() => START)
const { getState: get, setState: set } = useReplay
const duration = () => get().data?.duration ?? 20

export const replay = {
  /** 새 사건을 열면 사건 시점 1초 전에 멈춰 둔다. 밝기나 속도처럼 고른 것은 남긴다. */
  open: (data: ReplayData) => set({ data, t: Math.max(0, data.eventAt - 1), playing: false, notice: null }),
  leave: () => set((s) => ({ ...START, speed: s.speed, joints: s.joints })),
  seek: (t: number) => set({ t: clampTime(t, duration()) }),
  step: (dir: 1 | -1) => set((s) => ({ playing: false, t: stepTime(s.t, dir, duration()) })),
  toEvent: () => set((s) => ({ t: s.data?.eventAt ?? 10 })),
  toggle: () => set((s) => (!s.data ? s : { playing: !s.playing, t: !s.playing && s.t >= duration() ? 0 : s.t })),
  pause: () => set({ playing: false }),
  tick: (seconds: number) => set((s) => {
    const t = clampTime(s.t + seconds * s.speed, duration())
    return { t, playing: t < duration() }
  }),
  setSpeed: (speed: number) => set({ speed }),
  show: (view: ViewKind) => set({ view, notice: null }),
  fallback: (notice: string) => set({ view: 'skeleton', notice }),
  closeNotice: () => set({ notice: null }),
  moved: (pose: CameraPose) => set({ pose, cameraNo: null }),
  toCamera: (no: number) => {
    const c = CAMERAS.find((x) => x.no === no)
    if (c) set((s) => ({ cameraNo: no, pose: poseOfCamera(c), view: s.view === 'original' ? 'skeleton' : s.view }))
  },
  resetPose: () => set({ pose: HOME_POSE, cameraNo: null }),
  toggleJoints: () => set((s) => ({ joints: !s.joints })),
  videoLeads: (on: boolean) => set({ videoLeads: on }),
}
