import * as THREE from 'three'
import { ROOM } from '../core/room'
import { createRoom } from './room'
import { Stage } from './stage'

export type Floor = [number, number]
export type ZoneShape = { id: string; color: string; points: Floor[]; closed: boolean; active: boolean; label: string }
export type Label = { id: string; text: string; color: string; x: number; y: number }
type Events = { onFloor(p: Floor): void; onFirstPoint(): void; onLabels(labels: Label[]): void }

/** 위에서 비스듬히 본 방. 바닥을 누르면 방 좌표(m)를 알려 준다. */
export class ZoneView {
  private readonly stage: Stage
  private readonly zones = new THREE.Group()
  private readonly ray = new THREE.Raycaster()
  private shapes: ZoneShape[] = []

  constructor(private readonly box: HTMLElement, private readonly events: Events) {
    this.stage = new Stage(box, { fov: 34, background: 0xa9b0bc })
    this.stage.scene.add(createRoom({ cutaway: true }), this.zones)
    const [cx, cy] = [(ROOM.x[0] + ROOM.x[1]) / 2, (ROOM.y[0] + ROOM.y[1]) / 2]
    this.stage.onBeforeDraw = () => {
      // 창 모양에 맞춰 방 전체가 들어오게 물러선다. 방의 긴 쪽(y)을 가로로 둔다.
      const { camera } = this.stage
      const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))
      const d = Math.max(8.2 / 2 / half / camera.aspect, 5 / 2 / half)
      camera.position.set(cx - d * 0.5, cy, d * 0.87)
      camera.lookAt(cx + 0.05, cy, 0)
      camera.updateMatrixWorld()
      this.place()
    }
    this.stage.canvas.addEventListener('click', (e) => this.click(e))
    this.stage.draw()
  }

  set(shapes: ZoneShape[]): void {
    this.shapes = shapes
    for (const o of [...this.zones.children]) {
      o.removeFromParent()
      const m = o as THREE.Mesh
      m.geometry.dispose()
      ;(m.material as THREE.Material).dispose()
    }
    for (const s of shapes) this.draw(s)
    this.stage.draw()
  }

  private draw(s: ZoneShape): void {
    const at = (p: Floor, z: number) => new THREE.Vector3(p[0], p[1], z)
    if (s.closed && s.points.length >= 3) {
      const geo = new THREE.ShapeGeometry(new THREE.Shape(s.points.map((p) => new THREE.Vector2(...p))))
      const fill = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: s.color, transparent: true, opacity: s.active ? 0.38 : 0.26, depthWrite: false }))
      fill.position.z = 0.008
      this.zones.add(fill)
    }
    const ring = s.closed ? [...s.points, s.points[0]] : s.points
    for (let i = 1; i < ring.length; i++) {
      const [a, b] = [at(ring[i - 1], 0.012), at(ring[i], 0.012)]
      const len = a.distanceTo(b)
      if (len < 1e-4) continue
      const edge = new THREE.Mesh(new THREE.BoxGeometry(len, s.active ? 0.035 : 0.022, 0.004), new THREE.MeshBasicMaterial({ color: s.color, depthTest: false }))
      edge.position.copy(a).lerp(b, 0.5)
      edge.rotation.z = Math.atan2(b.y - a.y, b.x - a.x)
      edge.renderOrder = 2
      this.zones.add(edge)
    }
    if (!s.active) return
    s.points.forEach((p, i) => {
      for (const [r, color, order] of [[0.075, s.color, 3], [0.045, '#ffffff', 4]] as const) {
        const big = i === 0 && !s.closed ? 1.4 : 1
        const dot = new THREE.Mesh(new THREE.CircleGeometry(r * big, 24), new THREE.MeshBasicMaterial({ color, depthTest: false }))
        dot.position.copy(at(p, 0.014))
        dot.renderOrder = order
        this.zones.add(dot)
      }
    })
  }

  private click(e: MouseEvent): void {
    const r = this.stage.canvas.getBoundingClientRect()
    const ndc = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2)
    this.ray.setFromCamera(ndc, this.stage.camera)
    const hit = this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), new THREE.Vector3())
    if (!hit) return
    const open = this.shapes.find((s) => s.active && !s.closed)
    const first = open?.points[0]
    if (first && open.points.length >= 3 && Math.hypot(hit.x - first[0], hit.y - first[1]) < 0.16) return this.events.onFirstPoint()
    if (hit.x < ROOM.x[0] || hit.x > ROOM.x[1] || hit.y < ROOM.y[0] || hit.y > ROOM.y[1]) return
    this.events.onFloor([Math.round(hit.x * 100) / 100, Math.round(hit.y * 100) / 100])
  }

  private place(): void {
    const { clientWidth: w, clientHeight: h } = this.box
    this.events.onLabels(
      this.shapes.filter((s) => s.closed && s.points.length >= 3).map((s) => {
        const mid = (k: 0 | 1) => s.points.reduce((n, p) => n + p[k], 0) / s.points.length
        const v = new THREE.Vector3(mid(0), mid(1), 0.02).project(this.stage.camera)
        return { id: s.id, text: s.label, color: s.color, x: Math.round(((v.x + 1) / 2) * w), y: Math.round(((1 - v.y) / 2) * h) }
      }),
    )
  }

  close(): void {
    this.stage.dispose()
  }
}
