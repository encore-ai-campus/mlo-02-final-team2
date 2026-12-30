export const JOINT_COUNT = 17

export const J = {
  nose: 0, eyeL: 1, eyeR: 2, earL: 3, earR: 4,
  shoulderL: 5, shoulderR: 6, elbowL: 7, elbowR: 8, wristL: 9, wristR: 10,
  hipL: 11, hipR: 12, kneeL: 13, kneeR: 14, ankleL: 15, ankleR: 16,
} as const

export const BONES: [number, number][] = [
  [J.shoulderL, J.elbowL], [J.elbowL, J.wristL], [J.shoulderR, J.elbowR], [J.elbowR, J.wristR],
  [J.hipL, J.kneeL], [J.kneeL, J.ankleL], [J.hipR, J.kneeR], [J.kneeR, J.ankleR],
  [J.shoulderL, J.shoulderR], [J.hipL, J.hipR], [J.shoulderL, J.hipL], [J.shoulderR, J.hipR],
]
