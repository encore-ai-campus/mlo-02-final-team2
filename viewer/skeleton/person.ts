import * as THREE from 'three'
import { BONES, J } from '../core/joints'
import type { Joint } from '../core/types'

const UP = new THREE.Vector3(0, 1, 0)
const RADIUS: Record<string, [number, number]> = {
  upperArm: [0.052, 0.043], foreArm: [0.042, 0.032], thigh: [0.082, 0.058], shin: [0.055, 0.04],
}

/** 관절 좌표로 사람 모양을 그린다. 못 본 관절에 이어진 부분은 그리지 않는다. */
export class Person {
  readonly group = new THREE.Group()
  private readonly body = new THREE.Group()
  private readonly dots = new THREE.Group()
  private readonly skin = new THREE.MeshStandardMaterial({ color: 0xe9edf5, roughness: 0.55 })
  private readonly dotMat = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false })
  private readonly lineMat = new THREE.MeshBasicMaterial({ color: 0x1a56db, depthTest: false })
  private readonly limbs: { a: number; b: number; mesh: THREE.Mesh; r: [number, number] }[] = []
  private readonly balls = new Map<number, THREE.Mesh>()
  private readonly head = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), this.skin)
  private readonly neck = this.tube(0.05, 0.05)
  private readonly torso: THREE.Mesh[] = []
  private readonly sticks: THREE.Mesh[] = []
  private readonly marks: THREE.Mesh[] = []

  constructor() {
    const parts: [number, number, keyof typeof RADIUS][] = [
      [J.shoulderL, J.elbowL, 'upperArm'], [J.elbowL, J.wristL, 'foreArm'], [J.shoulderR, J.elbowR, 'upperArm'], [J.elbowR, J.wristR, 'foreArm'],
      [J.hipL, J.kneeL, 'thigh'], [J.kneeL, J.ankleL, 'shin'], [J.hipR, J.kneeR, 'thigh'], [J.kneeR, J.ankleR, 'shin'],
    ]
    for (const [a, b, k] of parts) this.limbs.push({ a, b, r: RADIUS[k], mesh: this.tube(...RADIUS[k]) })
    const ball = (n: number, r: number) => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), this.skin)
      this.balls.set(n, m)
      this.body.add(m)
    }
    for (const [n, r] of [
      [J.shoulderL, 0.062], [J.shoulderR, 0.062], [J.elbowL, 0.043], [J.elbowR, 0.043], [J.wristL, 0.042], [J.wristR, 0.042],
      [J.hipL, 0.09], [J.hipR, 0.09], [J.kneeL, 0.058], [J.kneeR, 0.058], [J.ankleL, 0.052], [J.ankleR, 0.052],
    ]) ball(n, r)
    for (let i = 0; i < 4; i++) this.torso.push(this.tube(0.1, 0.1))
    this.body.add(this.head)
    this.body.traverse((o) => void ((o as THREE.Mesh).castShadow = true))
    for (let i = 0; i < BONES.length; i++) {
      const s = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 1, 8), this.lineMat)
      s.renderOrder = 10
      this.sticks.push(s)
      this.dots.add(s)
    }
    for (let i = 0; i < 17; i++) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(i > 0 && i < 5 ? 0.012 : 0.026, 14, 10), this.dotMat)
      m.renderOrder = 11
      this.marks.push(m)
      this.dots.add(m)
    }
    this.dots.visible = false
    this.group.add(this.body, this.dots)
  }

  showJoints(on: boolean): void {
    this.dots.visible = on
    this.skin.transparent = on
    this.skin.opacity = on ? 0.55 : 1
    this.skin.needsUpdate = true
  }

  update(joints: (Joint | null)[] | null): void {
    this.group.visible = joints !== null
    if (!joints) return
    const p = joints.map((j) => j && new THREE.Vector3(j.x, j.y, j.z))
    for (const l of this.limbs) this.span(l.mesh, p[l.a], p[l.b])
    for (const [n, m] of this.balls) put(m, p[n])
    const sh = middle(p[J.shoulderL], p[J.shoulderR])
    const hp = middle(p[J.hipL], p[J.hipR])
    // 몸통: 좌우 옆선 둘, 가운데 하나, 어깨선 하나
    this.span(this.torso[0], toward(p[J.shoulderL], sh, 0.35), p[J.hipL], 0.105)
    this.span(this.torso[1], toward(p[J.shoulderR], sh, 0.35), p[J.hipR], 0.105)
    this.span(this.torso[2], sh, hp, 0.12)
    this.span(this.torso[3], p[J.shoulderL], p[J.shoulderR], 0.062)
    const ears = middle(p[J.earL], p[J.earR])
    put(this.head, ears)
    if (ears && p[J.nose] && sh) {
      this.head.scale.set(0.085, 0.105, 0.125)
      const m = new THREE.Matrix4()
      const z = p[J.nose]!.clone().sub(ears).normalize()
      const side = new THREE.Vector3().crossVectors(p[J.earL] && p[J.earR] ? ears.clone().sub(sh) : UP, z).normalize()
      const y = new THREE.Vector3().crossVectors(z, side)
      this.head.quaternion.setFromRotationMatrix(m.makeBasis(side, y, z))
      this.head.scale.set(0.082, 0.115, 0.1)
    }
    this.span(this.neck, sh, ears)
    if (!this.dots.visible) return
    BONES.forEach(([a, b], i) => this.span(this.sticks[i], p[a], p[b]))
    this.marks.forEach((m, i) => put(m, p[i]))
  }

  private tube(r0: number, r1: number): THREE.Mesh {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, 1, 20, 1), this.skin)
    this.body.add(m)
    return m
  }

  private span(m: THREE.Mesh, a: THREE.Vector3 | null, b: THREE.Vector3 | null, r?: number): void {
    m.visible = !!a && !!b
    if (!a || !b) return
    const d = b.clone().sub(a)
    const len = d.length()
    m.position.copy(a).addScaledVector(d, 0.5)
    m.scale.set(r ? r / 0.1 : 1, Math.max(len, 1e-4), r ? r / 0.1 : 1)
    if (len > 1e-4) m.quaternion.setFromUnitVectors(UP, d.normalize())
  }
}

const put = (m: THREE.Mesh, p: THREE.Vector3 | null) => {
  m.visible = !!p
  if (p) m.position.copy(p)
}
const middle = (a: THREE.Vector3 | null, b: THREE.Vector3 | null) => a && b && a.clone().add(b).multiplyScalar(0.5)
const toward = (a: THREE.Vector3 | null, b: THREE.Vector3 | null, k: number) => a && b && a.clone().lerp(b, k)
