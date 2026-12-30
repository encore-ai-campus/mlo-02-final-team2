import * as THREE from 'three'
import { ROOM } from '../core/room'

export type RoomLook = { cutaway?: boolean }
const C = { floor: 0xaab4c2, line: 0x8f9bae, wall: 0xc6ced9, frame: 0x7a879c, seat: 0x55637c, table: 0xd3d8e0 }

/** 바닥, 벽, 탁자와 의자만 있는 간단한 방. 실제 방의 크기와 자리를 따른다. */
export function createRoom({ cutaway = false }: RoomLook = {}): THREE.Group {
  const g = new THREE.Group()
  const [x0, x1] = ROOM.x
  const [y0, y1] = ROOM.y
  const [w, l] = [x1 - x0, y1 - y0]
  const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2]
  const mat = (color: number, extra: Partial<THREE.MeshStandardMaterialParameters> = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.8, ...extra })
  const add = (geo: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number, parent: THREE.Object3D = g) => {
    const o = new THREE.Mesh(geo, m)
    o.position.set(x, y, z)
    o.castShadow = true
    o.receiveShadow = true
    parent.add(o)
    return o
  }
  const floor = add(new THREE.PlaneGeometry(w, l), mat(C.floor), cx, cy, 0)
  floor.castShadow = false
  floor.name = 'floor'

  const pts: THREE.Vector3[] = []
  for (let x = Math.ceil(x0 / 0.6) * 0.6; x < x1; x += 0.6) pts.push(new THREE.Vector3(x, y0, 0.002), new THREE.Vector3(x, y1, 0.002))
  for (let y = Math.ceil(y0 / 0.6) * 0.6; y < y1; y += 0.6) pts.push(new THREE.Vector3(x0, y, 0.002), new THREE.Vector3(x1, y, 0.002))
  g.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: C.line })))

  // 벽은 안쪽 면만 그린다. 방 밖에서 볼 때 앞을 막지 않는다.
  const h = cutaway ? 0.5 : ROOM.height
  const wall = mat(C.wall, { side: THREE.FrontSide })
  const face = (len: number, x: number, y: number, rz: number) => {
    const o = add(new THREE.PlaneGeometry(len, h), wall, x, y, h / 2)
    o.rotation.set(Math.PI / 2, 0, rz, 'ZXY')
    o.castShadow = false
  }
  face(w, cx, y1, 0)
  face(w, cx, y0, Math.PI)
  face(l, x1, cy, -Math.PI / 2)
  face(l, x0, cy, Math.PI / 2)

  // 긴 벽의 유리 칸막이 틀
  const bar = mat(C.frame, { roughness: 0.6 })
  for (const x of [x0 + 0.02, x1 - 0.02]) {
    for (let y = y0 + 0.6; y < y1 - 0.2; y += 1.2) add(new THREE.BoxGeometry(0.04, 0.06, h), bar, x, y, h / 2)
    add(new THREE.BoxGeometry(0.05, l, 0.1), bar, x, cy, 0.05)
  }

  const seat = mat(C.seat, { roughness: 0.6 })
  const frame = mat(C.frame, { roughness: 0.5 })
  const top = mat(C.table, { roughness: 0.5 })
  const pole = (r: number, height: number) => new THREE.CylinderGeometry(r, r, height, 24).rotateX(Math.PI / 2)
  for (const t of ROOM.tables) {
    add(pole(0.45, 0.025), top, t.x, t.y, 0.71)
    add(pole(0.05, 0.68), frame, t.x, t.y, 0.36)
    add(pole(0.25, 0.03), frame, t.x, t.y, 0.015)
    for (const a of t.chairs) {
      const c = new THREE.Group()
      c.position.set(t.x + 0.72 * Math.cos(a), t.y + 0.72 * Math.sin(a), 0)
      c.rotation.z = a - Math.PI / 2
      add(new THREE.BoxGeometry(0.44, 0.42, 0.06), seat, 0, 0, 0.45, c)
      add(new THREE.BoxGeometry(0.42, 0.05, 0.28), seat, 0, 0.23, 0.72, c)
      for (const sx of [-0.2, 0.2]) for (const sy of [-0.18, 0.2]) add(pole(0.013, 0.45), frame, sx, sy, 0.225, c)
      for (const sx of [-0.18, 0.18]) add(pole(0.013, 0.3), frame, sx, 0.23, 0.58, c)
      for (const sx of [-0.25, 0.25]) {
        add(new THREE.BoxGeometry(0.045, 0.34, 0.03), seat, sx, 0.02, 0.66, c)
        for (const sy of [-0.12, 0.18]) add(pole(0.012, 0.22), frame, sx, sy, 0.55, c)
      }
      g.add(c)
    }
  }
  return g
}

export function addLights(scene: THREE.Scene, shadows: boolean): void {
  // 빛의 위쪽도 z축으로 맞춘다. three.js의 기본값은 y축이다.
  const sky = new THREE.HemisphereLight(0xffffff, 0xaab4c4, 2.5)
  sky.position.set(0, 0, 1)
  scene.add(sky)
  const sun = new THREE.DirectionalLight(0xffffff, 0.9)
  sun.position.set(3.4, 0.6, 5.5)
  sun.target.position.set(1, 2.6, 0)
  sun.castShadow = shadows
  sun.shadow.mapSize.set(2048, 2048)
  Object.assign(sun.shadow.camera, { left: -4.5, right: 4.5, top: 4.5, bottom: -4.5, near: 0.5, far: 12 })
  sun.shadow.radius = 5
  sun.shadow.bias = -0.0005
  sun.shadow.normalBias = 0.02
  scene.add(sun, sun.target)
}

export function disposeTree(root: THREE.Object3D): void {
  root.traverse((o) => {
    const m = o as THREE.Mesh
    m.geometry?.dispose()
    for (const x of Array.isArray(m.material) ? m.material : m.material ? [m.material] : []) x.dispose()
  })
}
