import * as THREE from 'three'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js'
import type { Built, ModelDef } from './models/types'
import { buildStyled, shared, type Style } from './lib/styles'
import { playback } from './lib/glb'
import { GIFEncoder, applyPalette, quantize } from 'gifenc'

export type Mode = 'play' | 'turn' | 'still'
const TURN = (Math.PI * 2) / 14

function makeRenderer(canvas: HTMLCanvasElement) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true })
  r.setPixelRatio(Math.min(devicePixelRatio, 2))
  r.toneMapping = THREE.ACESFilmicToneMapping
  r.toneMappingExposure = 1.05
  r.outputColorSpace = THREE.SRGBColorSpace
  const pm = new THREE.PMREMGenerator(r)
  const env = pm.fromScene(new RoomEnvironment(), 0.04).texture
  return { r, env }
}

function bounds(root: THREE.Object3D) {
  root.updateMatrixWorld(true)
  const box = new THREE.Box3()
  const b = new THREE.Box3()
  root.traverse((o) => {
    const g = (o as THREE.Mesh).geometry as THREE.BufferGeometry | undefined
    if (!g || (o as THREE.Sprite).isSprite || !o.visible || o.userData.noBounds) return
    const m = (o as THREE.Mesh).material as THREE.Material
    if (m && !Array.isArray(m) && m.visible === false && !(o.children.length)) return
    if (!g.boundingBox) g.computeBoundingBox()
    b.copy(g.boundingBox!).applyMatrix4(o.matrixWorld)
    box.union(b)
  })
  return box
}

export interface Shot {
  scene: THREE.Scene
  camera: THREE.PerspectiveCamera
  built: Built
  radius: number
  center: THREE.Vector3
  el: number
}

export function stageFor(def: ModelDef, style: Style, env: THREE.Texture, aspect = 1): Shot {
  const scene = new THREE.Scene()
  scene.environment = env
  scene.environmentIntensity = style.id === 'clay' || style.id === 'iso' ? 0.9 : 0.55
  scene.add(new THREE.HemisphereLight(0xdfeee6, 0x0a0c0c, style.id === 'clay' ? 1.2 : 0.35))
  const key = new THREE.DirectionalLight(0xffffff, style.id === 'clay' ? 2.2 : 1.6)
  key.position.set(3, 5, 4)
  scene.add(key)
  const rim = new THREE.DirectionalLight(0x7bf0a8, 1.1)
  rim.position.set(-4, 2, -3)
  scene.add(rim)
  const built = buildStyled(def, style)
  built.tick(0, 0)
  scene.add(built.root)
  const box = bounds(built.root)
  const sphere = box.getBoundingSphere(new THREE.Sphere())
  const radius = Math.max(sphere.radius, 0.5)
  const camera = new THREE.PerspectiveCamera(style.fov ?? 30, aspect, 0.01, 400)
  return { scene, camera, built, radius, center: sphere.center.clone(), el: style.el ?? 0.22 }
}

function frame(shot: Shot, az: number, el: number, pad = 1.08) {
  const fov = THREE.MathUtils.degToRad(shot.camera.fov)
  const fit = Math.min(fov, 2 * Math.atan(Math.tan(fov / 2) * shot.camera.aspect))
  const d = (shot.radius * pad) / Math.sin(fit / 2)
  shot.camera.position.set(
    shot.center.x + Math.sin(az) * Math.cos(el) * d,
    shot.center.y + Math.sin(el) * d,
    shot.center.z + Math.cos(az) * Math.cos(el) * d,
  )
  shot.camera.lookAt(shot.center)
}

interface Item {
  el: HTMLElement
  def: ModelDef
  style: Style
}

function disposeTree(root: THREE.Object3D) {
  root.traverse((o) => {
    const m = o as THREE.Mesh
    m.geometry?.dispose()
    const mats = Array.isArray(m.material) ? m.material : m.material ? [m.material] : []
    for (const mat of mats) {
      for (const v of Object.values(mat)) if ((v as THREE.Texture)?.isTexture) (v as THREE.Texture).dispose()
      mat.dispose()
    }
  })
}

// The showcase shows each asset as a still picture, assembled and square on as
// in the viewer's Still mode. Pictures are rendered ahead of time into
// public/previews/<id>/<style>.webp by scripts/previews.mjs; a card whose file
// is missing builds its picture here once, one per frame, and keeps it.
export class Gallery {
  canvas = document.createElement('canvas')
  r: THREE.WebGLRenderer
  env: THREE.Texture
  items: Item[] = []
  paused = false
  shots = new Map<string, HTMLCanvasElement>()

  constructor() {
    const { r, env } = makeRenderer(this.canvas)
    this.r = r
    this.env = env
    r.setAnimationLoop(() => this.frame())
  }

  clear() {
    this.items = []
  }

  add(el: HTMLElement, def: ModelDef, style: Style) {
    const it = { el, def, style }
    if (this.place(it)) return
    const img = new Image()
    img.className = 'pic'
    img.alt = ''
    img.loading = 'lazy'
    img.decoding = 'async'
    img.onload = () => el.classList.add('ready')
    img.onerror = () => {
      img.remove()
      this.items.push(it)
    }
    img.src = `previews/${def.id}/${style.id}.webp`
    el.append(img)
  }

  place(it: Item) {
    const pic = this.shots.get(`${it.def.id}/${it.style.id}`)
    if (!pic) return false
    const c = document.createElement('canvas')
    c.width = pic.width
    c.height = pic.height
    c.getContext('2d')!.drawImage(pic, 0, 0)
    c.className = 'pic'
    it.el.append(c)
    it.el.classList.add('ready')
    return true
  }

  frame() {
    if (this.paused) return
    const h = innerHeight
    const w = innerWidth
    const i = this.items.findIndex((it) => {
      const b = it.el.getBoundingClientRect()
      return b.width >= 2 && b.bottom > -h * 0.5 && b.top < h * 1.5 && b.right > 0 && b.left < w
    })
    if (i < 0) return
    const [it] = this.items.splice(i, 1)
    const b = it.el.getBoundingClientRect()
    this.shots.set(`${it.def.id}/${it.style.id}`, this.snapshot(it.def, it.style, Math.round(Math.max(b.width, 160) * Math.min(devicePixelRatio, 2))))
    this.place(it)
  }

  snapshot(def: ModelDef, style: Style, px: number) {
    const held = playback.hold
    playback.hold = true
    const s = stageFor(def, style, this.env, 1)
    for (let k = 0; k < 8; k++) s.built.tick(0, 0.1)
    s.built.root.rotation.set(0, 0, 0)
    playback.hold = held
    frame(s, 0, 0, 1.12)
    this.r.setPixelRatio(1)
    this.r.setSize(px, px, false)
    this.r.toneMapping = def.toneMapped === false ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping
    this.r.setClearColor(style.well, 1)
    this.r.clear()
    this.r.render(s.scene, s.camera)
    const pic = document.createElement('canvas')
    pic.width = pic.height = px
    pic.getContext('2d')!.drawImage(this.r.domElement, 0, 0)
    disposeTree(s.scene)
    this.r.renderLists.dispose()
    return pic
  }
}

export class Viewer {
  r: THREE.WebGLRenderer
  env: THREE.Texture
  composer: EffectComposer
  bloom: UnrealBloomPass
  controls?: OrbitControls
  shot?: Shot
  host: HTMLElement
  t0 = performance.now()
  last = 0
  running = false
  mode: Mode = 'play'
  fixed = false
  home = new THREE.Vector3()
  cycle = 0
  start = 0

  constructor(host: HTMLElement) {
    this.host = host
    const canvas = document.createElement('canvas')
    host.appendChild(canvas)
    const { r, env } = makeRenderer(canvas)
    this.r = r
    this.env = env
    this.composer = new EffectComposer(r)
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.45, 0.4, 0.9)
  }

  show(def: ModelDef, style: Style) {
    this.dispose()
    playback.hold = this.mode === 'turn'
    playback.still = this.mode === 'still'
    const rect = this.host.getBoundingClientRect()
    playback.cycle = playback.period = playback.start = 0
    this.r.toneMapping = def.toneMapped === false ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping
    this.shot = stageFor(def, style, this.env, rect.width / rect.height)
    this.cycle = playback.cycle || playback.period
    this.start = playback.cycle ? playback.start : 0
    this.home.copy(this.shot.built.root.position)
    this.shot.scene.background = new THREE.Color(style.well)
    this.composer = new EffectComposer(this.r)
    this.composer.addPass(new RenderPass(this.shot.scene, this.shot.camera))
    this.bloom.strength = style.id === 'clay' || style.id === 'iso' ? 0.12 : style.id === 'stardust' ? 0.6 : 0.42
    if (def.toneMapped === false) this.bloom.strength = 0.1
    this.composer.addPass(this.bloom)
    this.composer.addPass(new OutputPass())
    this.controls = new OrbitControls(this.shot.camera, this.r.domElement)
    this.controls.enableDamping = true
    this.controls.autoRotateSpeed = 0.8
    this.place()
    this.controls.minDistance = this.shot.camera.position.distanceTo(this.shot.center) * 0.3
    this.controls.maxDistance = this.shot.camera.position.distanceTo(this.shot.center) * 3
    this.resize()
    if (this.mode === 'still') this.restart()
    if (!this.running) {
      this.running = true
      this.r.setAnimationLoop(() => this.frame())
    }
  }

  setMode(m: Mode) {
    this.mode = m
    playback.hold = m === 'turn'
    playback.still = m === 'still'
    if (m === 'still') this.restart()
    this.place()
  }

  // Still shows the whole assembly square on, so it starts the clock at the
  // empty first frame of a cycle rather than wherever the cycle had got to.
  restart() {
    this.last = this.start
    this.t0 = performance.now() - this.start * 1000
  }

  // Play orbits from three quarters; Turn and Still face the asset square on.
  place() {
    const s = this.shot
    if (!s || !this.controls) return
    const orbit = this.mode === 'play' && !this.fixed
    frame(s, orbit ? 0.6 : 0, orbit ? s.el : this.mode === 'turn' ? 0.1 : 0, 1.15)
    this.controls.target.copy(s.center)
    this.controls.autoRotate = orbit
    this.controls.update()
  }

  pose(t: number, turn?: number) {
    const root = this.shot?.built.root
    if (!root || (this.mode === 'play' && !this.fixed)) return
    root.rotation.set(0, this.mode === 'turn' ? (turn ?? t * TURN) : 0, 0)
    root.position.copy(this.home)
  }

  // Renders the asset off the clock, square and supersampled, as a GIF that
  // loops without a seam. Play and Still export one whole assembly cycle seen
  // square on, starting on its empty first frame, so it closes on itself. Turn,
  // and an asset with no assembly, run K frames past the end and crossfade
  // those into the first K; a turn is exactly one revolution. Each frame gets
  // its own 256 colours.
  async gif(progress: (u: number) => void) {
    const s = this.shot
    if (!s) return null
    const turn = this.mode === 'turn'
    const build = this.mode !== 'turn'
    this.r.setAnimationLoop(null)
    if (build) this.fixed = true
    const S = build ? 720 : 800
    let step = 0.03
    let n = turn ? 200 : 140
    let K = 24
    let t0 = this.last
    if (build) {
      const cycle = this.cycle || 8
      n = Math.round(cycle / 0.04)
      step = cycle / n
      t0 = this.start
      K = playback.cycle ? 0 : 24
    }
    this.r.setSize(S, S, false)
    this.composer.setPixelRatio(2)
    this.composer.setSize(S, S)
    s.camera.aspect = 1
    s.camera.updateProjectionMatrix()
    this.place()
    const out = document.createElement('canvas')
    out.width = out.height = S
    const g = out.getContext('2d', { willReadFrequently: true })!
    g.imageSmoothingQuality = 'high'
    const grab = (i: number) => {
      const t = t0 + i * step
      shared.time.value = t
      s.built.tick(t, step)
      this.pose(t, (i / n) * Math.PI * 2)
      if (build) this.shot!.built.root.updateMatrixWorld(true)
      this.composer.render()
      g.drawImage(this.r.domElement, 0, 0, S, S)
      return g.getImageData(0, 0, S, S).data
    }
    // An ordered dither, fixed in screen space, breaks up the bands a 256
    // colour palette leaves in dark glows without flickering between frames.
    const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v / 16 - 0.47) * 7)
    const enc = GIFEncoder()
    let first = true
    const write = (d: Uint8ClampedArray) => {
      const sample = new Uint8ClampedArray((S * S) / 4 * 4)
      for (let y = 0, q = 0; y < S; y += 2) for (let x = 0; x < S; x += 2, q += 4) sample.set(d.subarray((y * S + x) * 4, (y * S + x) * 4 + 4), q)
      const palette = quantize(sample, 256, { format: 'rgb565' })
      for (let y = 0, i = 0; y < S; y++) {
        for (let x = 0; x < S; x++, i += 4) {
          const o = BAYER[((y & 3) << 2) | (x & 3)]
          d[i] += o
          d[i + 1] += o
          d[i + 2] += o
        }
      }
      enc.writeFrame(applyPalette(d, palette, 'rgb565'), S, S, { palette, delay: step * 1000, repeat: first ? 0 : undefined })
      first = false
    }
    const yieldUi = () => new Promise((r) => setTimeout(r))
    const total = n + K
    const head: Uint8ClampedArray[] = []
    for (let i = 0; i < total; i++) {
      const d = grab(i)
      if (i < K) head.push(new Uint8ClampedArray(d))
      else if (i < n) write(d)
      else {
        const old = head[i - n]
        const w = (i - n) / K
        for (let k = 0; k < d.length; k++) d[k] = d[k] * (1 - w) + old[k] * w
        write(d)
      }
      progress((i + 1) / total)
      if (i % 2 === 0) await yieldUi()
    }
    enc.finish()
    this.composer.setPixelRatio(Math.min(devicePixelRatio, 2))
    this.fixed = false
    this.resize()
    this.place()
    this.r.setAnimationLoop(() => this.frame())
    return new Blob([enc.bytes()], { type: 'image/gif' })
  }

  resize() {
    if (!this.shot) return
    const { width, height } = this.host.getBoundingClientRect()
    this.r.setSize(width, height, false)
    this.composer.setSize(width, height)
    this.composer.setPixelRatio(Math.min(devicePixelRatio, 2))
    this.shot.camera.aspect = width / height
    this.shot.camera.updateProjectionMatrix()
  }

  frame() {
    if (!this.shot) return
    const t = (performance.now() - this.t0) / 1000
    const dt = Math.min(0.05, t - this.last)
    this.last = t
    shared.time.value = t
    this.controls?.update()
    this.shot.built.tick(t, dt)
    this.pose(t)
    this.composer.render()
  }

  stop() {
    playback.hold = false
    playback.still = false
    this.running = false
    this.r.setAnimationLoop(null)
    this.dispose()
  }

  dispose() {
    this.controls?.dispose()
    this.controls = undefined
    this.shot = undefined
  }
}
