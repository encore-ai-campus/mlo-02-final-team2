import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { CAMERA_FOV } from '../core/room'
import { poseAt } from '../core/timeline'
import type { CameraPose, ReplayData, SceneView } from '../core/types'
import { Person } from './person'
import { createRoom } from './room'
import { Stage } from './stage'

type Events = { onCamera?: (pose: CameraPose) => void; onLost?: () => void }

/** 3D 모델링 뷰. 스스로 시간을 재지 않고 seek(t)로 받은 순간만 그린다. */
export class SkeletonView implements SceneView {
  private readonly stage: Stage
  private readonly controls: OrbitControls
  private readonly person = new Person()
  private readonly spot: THREE.Mesh
  private data: ReplayData | null = null
  private t = 0

  constructor(box: HTMLElement, events: Events = {}) {
    this.stage = new Stage(box, { fov: CAMERA_FOV, background: 0x0c1322, onLost: events.onLost })
    this.spot = new THREE.Mesh(
      new THREE.CircleGeometry(0.75, 64),
      new THREE.MeshBasicMaterial({ color: 0xd1242f, transparent: true, opacity: 0.32, depthWrite: false }),
    )
    this.stage.scene.add(createRoom(), this.person.group, this.spot)
    this.controls = new OrbitControls(this.stage.camera, this.stage.canvas)
    this.controls.minDistance = 0.6
    this.controls.maxDistance = 9
    this.controls.maxPolarAngle = Math.PI / 2 - 0.03
    this.controls.addEventListener('change', () => this.stage.draw())
    this.controls.addEventListener('end', () => events.onCamera?.(this.pose()))
    this.person.group.visible = this.spot.visible = false
  }

  async open(data: ReplayData): Promise<void> {
    this.data = data
    this.seek(this.t)
  }

  seek(t: number): void {
    this.t = t
    if (!this.data) return
    const joints = poseAt(this.data, t)
    this.person.update(joints)
    const seen = joints?.filter((j) => j !== null) ?? []
    // 사건 시점부터 쓰러진 자리를 붉게 표시한다.
    this.spot.visible = seen.length > 0 && t >= this.data.eventAt
    if (this.spot.visible) {
      const avg = (k: 'x' | 'y') => seen.reduce((s, j) => s + j[k], 0) / seen.length
      this.spot.position.set(avg('x'), avg('y'), 0.006)
    }
    this.stage.draw()
  }

  showJoints(on: boolean): void {
    this.person.showJoints(on)
    this.seek(this.t)
  }

  setCamera(pose: CameraPose): void {
    this.stage.camera.position.set(...pose.position)
    this.controls.target.set(...pose.target)
    this.controls.update()
    this.stage.draw()
  }

  zoom(factor: number): CameraPose {
    const { camera } = this.stage
    const off = camera.position.clone().sub(this.controls.target)
    off.setLength(THREE.MathUtils.clamp(off.length() * factor, this.controls.minDistance, this.controls.maxDistance))
    camera.position.copy(this.controls.target).add(off)
    this.controls.update()
    this.stage.draw()
    return this.pose()
  }

  private pose(): CameraPose {
    return { position: this.stage.camera.position.toArray(), target: this.controls.target.toArray() }
  }

  close(): void {
    this.data = null
    this.controls.dispose()
    this.stage.dispose()
  }
}
