import * as THREE from 'three'
import { C, glow, obsidian, rng } from '../lib/kit'
import type { BuildOpts, ModelDef } from './types'

const FONT = '"Space Grotesk Variable", system-ui, sans-serif'

export function faceCanvases(label: string, seed: number, accent: THREE.Color, rotate = true) {
  const N = 1024
  const make = () => {
    const c = document.createElement('canvas')
    c.width = c.height = N
    return [c, c.getContext('2d')!] as const
  }
  const [col, g] = make()
  const [emi, e] = make()
  const rand = rng(seed)
  g.fillStyle = '#1b1a17'
  g.fillRect(0, 0, N, N)
  e.fillStyle = '#000'
  e.fillRect(0, 0, N, N)

  for (let i = 0; i < 260; i++) {
    const w = 20 + rand() * (rand() < 0.2 ? 220 : 90)
    const h = 14 + rand() * (rand() < 0.2 ? 200 : 70)
    const x = rand() * N
    const y = rand() * N
    const v = 30 + Math.floor(rand() * 34)
    g.fillStyle = `rgb(${v},${v - 2},${v - 6})`
    g.fillRect(x, y, w, h)
    g.strokeStyle = 'rgba(0,0,0,.55)'
    g.lineWidth = 2
    g.strokeRect(x, y, w, h)
    const k = rand()
    if (k < 0.25) {
      g.fillStyle = 'rgba(0,0,0,.45)'
      const vertical = w < h
      for (let s = 4; s < (vertical ? h : w) - 4; s += 7) {
        if (vertical) g.fillRect(x + 4, y + s, w - 8, 3)
        else g.fillRect(x + s, y + 4, 3, h - 8)
      }
    } else if (k < 0.35) {
      g.fillStyle = 'rgba(0,0,0,.5)'
      for (let s = 0; s < 4; s++) {
        g.beginPath()
        g.arc(x + 10 + s * 14, y + h / 2, 4, 0, Math.PI * 2)
        g.fill()
      }
    } else if (k < 0.45) {
      g.fillStyle = 'rgba(255,255,255,.05)'
      g.fillRect(x + 3, y + 3, w - 6, 3)
    }
  }

  const ring = (ctx: CanvasRenderingContext2D, color: string) => {
    ctx.strokeStyle = color
    ctx.lineWidth = 9
    ctx.beginPath()
    ctx.arc(N / 2, N / 2, N * 0.455, 0, Math.PI * 2)
    ctx.stroke()
  }
  ring(g, accent.getStyle())
  ring(e, accent.getStyle())

  const text = (ctx: CanvasRenderingContext2D) => {
    ctx.save()
    ctx.translate(N / 2, N / 2 + 10)
    ctx.transform(1, 0, -0.22, 1, 0, 0)
    ctx.font = `700 ${label.length > 2 ? 230 : 300}px ${FONT}`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillStyle = accent.getStyle()
    ctx.fillText(label, 0, 0)
    ctx.restore()
  }
  text(g)
  text(e)

  const tex = (c: HTMLCanvasElement, srgb: boolean) => {
    const t = new THREE.CanvasTexture(c)
    if (srgb) t.colorSpace = THREE.SRGBColorSpace
    t.anisotropy = 8
    t.center.set(0.5, 0.5)
    if (rotate) t.rotation = Math.PI / 2
    return t
  }
  return { map: tex(col, true), emissive: tex(emi, true), bump: tex(col, false) }
}

function shard(rand: () => number, depth: number) {
  const s = new THREE.Shape()
  const n = 4 + Math.floor(rand() * 3)
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + rand() * 0.6
    const r = 0.06 + rand() * 0.08
    if (i === 0) s.moveTo(Math.cos(a) * r, Math.sin(a) * r)
    else s.lineTo(Math.cos(a) * r, Math.sin(a) * r)
  }
  s.closePath()
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false })
  g.translate(0, 0, -depth / 2)
  return g
}

export function coin(label: string, seed: number, o: BuildOpts) {
  const root = new THREE.Group()
  const disc = new THREE.Group()
  root.add(disc)
  const T = 0.16
  const { map, emissive, bump } = faceCanvases(label, seed, o.accent)
  const face = new THREE.MeshStandardMaterial({
    map,
    bumpMap: bump,
    bumpScale: 2.2,
    emissiveMap: emissive,
    emissive: 0xffffff,
    emissiveIntensity: 0.7,
    metalness: 0.5,
    roughness: 0.55,
  })
  const edge = obsidian({ color: 0x0c0d0d })
  const body = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, T, 128, 1), [edge, face, face])
  body.rotation.x = Math.PI / 2
  disc.add(body)

  for (const z of [T / 2, -T / 2]) {
    const lip = new THREE.Mesh(new THREE.TorusGeometry(0.985, 0.045, 12, 128), edge)
    lip.position.z = z
    disc.add(lip)
  }
  const greenRim = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.006, 6, 128), glow(o.accent, 1.2))
  disc.add(greenRim)

  const rand = rng(seed + 7)
  const shards: { m: THREE.Mesh; home: THREE.Vector3; dir: THREE.Vector3; spin: THREE.Vector3; delay: number }[] = []
  const edgeLit = new THREE.MeshStandardMaterial({ color: 0x141515, metalness: 0.6, roughness: 0.4, emissive: o.accent, emissiveIntensity: 0.06 })
  for (let i = 0; i < 18; i++) {
    const a = Math.PI * (0.72 + rand() * 0.56)
    const r = 0.86 + rand() * 0.16
    const m = new THREE.Mesh(shard(rand, T * (0.6 + rand() * 0.5)), edgeLit)
    const home = new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, (rand() - 0.5) * 0.05)
    m.position.copy(home)
    m.rotation.z = rand() * 6
    disc.add(m)
    shards.push({
      m,
      home,
      dir: new THREE.Vector3(Math.cos(a) * 0.6 - 0.25, Math.sin(a) * 0.5, (rand() - 0.5) * 0.9),
      spin: new THREE.Vector3(rand() * 4, rand() * 4, rand() * 4),
      delay: rand() * 0.25,
    })
  }

  return {
    root,
    tick(t: number) {
      disc.rotation.y = Math.sin(t * 0.5) * 0.6 + 0.35
      disc.rotation.x = Math.sin(t * 0.37) * 0.12
      const cyc = (t % 7) / 7
      for (const s of shards) {
        const u = Math.max(0, Math.min(1, (cyc - 0.35 - s.delay) / 0.3))
        const back = Math.max(0, Math.min(1, (cyc - 0.82) / 0.15))
        const k = u * (1 - back)
        const e = k * k * (3 - 2 * k)
        s.m.position.copy(s.home).addScaledVector(s.dir, e * 1.2)
        s.m.rotation.set(s.spin.x * e, s.spin.y * e, s.m.rotation.z)
      }
      face.emissiveIntensity = 0.6 + Math.sin(t * 2) * 0.15
    },
  }
}

export const zts: ModelDef = {
  id: 'zts-machined',
  family: 'zts',
  name: 'Machined',
  line: 'The token coin drawn procedurally: a machined face, a green rim, and an edge that breaks away.',
  from: 'Syrius',
  ref: 'refs/syrius-zts.png',
  build: (o) => coin('ZTS', 51, o),
}
