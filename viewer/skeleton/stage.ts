import * as THREE from 'three'
import { addLights, disposeTree } from './room'

/** three.js 화면 하나. 바뀐 것이 있을 때만 다시 그린다. */
export class Stage {
  readonly scene = new THREE.Scene()
  readonly camera: THREE.PerspectiveCamera
  readonly canvas: HTMLCanvasElement
  private readonly renderer: THREE.WebGLRenderer
  private readonly watch: ResizeObserver
  private frame = 0

  constructor(private readonly box: HTMLElement, options: { fov: number; background: number; onLost?: () => void }) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' })
    this.renderer.shadowMap.enabled = true
    this.renderer.shadowMap.type = THREE.PCFShadowMap
    this.renderer.toneMapping = THREE.NeutralToneMapping
    this.scene.background = new THREE.Color(options.background)
    this.camera = new THREE.PerspectiveCamera(options.fov, 1, 0.05, 60)
    this.camera.up.set(0, 0, 1)
    addLights(this.scene, true)
    this.canvas = this.renderer.domElement
    this.canvas.style.cssText = 'display:block;width:100%;height:100%;touch-action:none'
    if (options.onLost) this.canvas.addEventListener('webglcontextlost', options.onLost)
    box.append(this.canvas)
    this.watch = new ResizeObserver(() => this.resize())
    this.watch.observe(box)
    this.resize()
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.box
    if (!w || !h) return
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.draw()
  }

  /** 같은 화면 주기에 여러 번 불러도 한 번만 그린다. */
  draw(): void {
    this.frame ||= requestAnimationFrame(() => {
      this.frame = 0
      this.onBeforeDraw?.()
      this.renderer.render(this.scene, this.camera)
    })
  }
  onBeforeDraw?: () => void

  dispose(): void {
    cancelAnimationFrame(this.frame)
    this.frame = -1
    this.watch.disconnect()
    disposeTree(this.scene)
    this.renderer.dispose()
    this.canvas.remove()
  }
}
