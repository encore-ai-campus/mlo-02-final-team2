import type { CameraPose, Vec3 } from './types'

/** 모의 집(휴게실) 크기와 가구 자리. 방 자료가 서버에서 오면 이 값 대신 쓴다. */
export const ROOM = {
  x: [-0.66, 2.82] as [number, number],
  y: [-0.95, 6.27] as [number, number],
  height: 2.4,
  tables: [
    { x: 0.865, y: 4.77, chairs: [0.75, 2.4, 3.75, 5.25] },
    { x: 1.325, y: 0.372, chairs: [2.55, 4, 5.4, 0.75] },
  ],
}

/** yaw는 +y에서 +x 쪽으로 도는 각도 */
export type RoomCamera = { no: number; x: number; y: number; z: number; yaw: number; pitch: number }

export const CAMERAS: RoomCamera[] = [
  { no: 1, x: 0, y: 0, z: 2.3, yaw: 0.383, pitch: 0.6 },
  { no: 2, x: 0.216, y: 5.58, z: 2.3, yaw: Math.PI - 0.371, pitch: 0.6 },
  { no: 3, x: 2.62, y: 2.7, z: 2.3, yaw: -Math.PI / 2, pitch: 0.75 },
]

export const CAMERA_FOV = 60

export function poseOfCamera(c: RoomCamera): CameraPose {
  const d = 2.6
  const flat = Math.cos(c.pitch) * d
  const target: Vec3 = [c.x + Math.sin(c.yaw) * flat, c.y + Math.cos(c.yaw) * flat, c.z - Math.sin(c.pitch) * d]
  return { position: [c.x, c.y, c.z], target }
}

/** 처음 볼 때의 자리. 카메라 1 가까이에서 방 가운데를 본다. */
export const HOME_POSE: CameraPose = { position: [-0.3, -0.75, 2.36], target: [1.05, 2.2, 0.55] }
