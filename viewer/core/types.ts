/** 방 좌표계: 단위 m, 바닥 z=0 */
export type Joint = { x: number; y: number; z: number; score: number }

/** 0.1초 한 칸. joints는 COCO 17점 순서이고, 못 본 관절은 null이다. */
export type Frame = { t: number; observable: boolean; joints: (Joint | null)[] }

export type ReplayData = {
  eventId: string
  /** 첫 칸의 시각. UTC 밀리초 */
  startedAt: number
  /** 전체 길이와 사건 시점. 초 */
  duration: number
  eventAt: number
  frames: Frame[]
  assets: { room: number; person: number | null } | null
}

export type Vec3 = [number, number, number]
export type CameraPose = { position: Vec3; target: Vec3 }

/** 3D 모델링 뷰와 리얼리티뷰가 지킬 약속 */
export interface SceneView {
  open(data: ReplayData): Promise<void>
  seek(t: number): void
  setCamera(pose: CameraPose): void
  close(): void
}
