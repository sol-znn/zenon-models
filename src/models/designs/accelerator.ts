import * as THREE from 'three'
import { additive, glow, gunmetal, halo, obsidian, points, rng } from '../../lib/kit'
import { drawZn } from '../../lib/zn'
import { easeIn, loop, smooth } from '../../lib/forms'
import type { ModelDef } from '../types'

function coinFace(stops: string[]) {
  const N = 512
  const c = document.createElement('canvas')
  c.width = c.height = N
  const g = c.getContext('2d')!
  const grd = g.createLinearGradient(N * 0.2, 0, N * 0.8, N)
  grd.addColorStop(0, stops[0])
  grd.addColorStop(0.49, stops[1])
  grd.addColorStop(0.94, stops[2])
  g.fillStyle = grd
  g.fillRect(0, 0, N, N)
  g.fillStyle = 'rgba(232,255,236,0.8)'
  drawZn(g, N / 2, N / 2, N * 0.36)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = 8
  return t
}

const coinIcon: ModelDef = {
  id: 'accel-coin',
  family: 'accelerator',
  name: 'Grant coin',
  line: 'The zenon.network grant coin: a gradient ZN coin turning behind a frosted glass disc.',
  from: 'Zenon',
  ref: 'refs/zenon-network/coin-icon.svg',
  build() {
    const root = new THREE.Group()
    const coin = new THREE.Group()
    root.add(coin)
    const face = new THREE.MeshPhysicalMaterial({ map: coinFace(['#3CFF5E', '#0058BF', '#F91690']), emissive: 0xffffff, emissiveMap: coinFace(['#3CFF5E', '#0058BF', '#F91690']), emissiveIntensity: 0.2, metalness: 0.3, roughness: 0.3, clearcoat: 1 })
    const edgeTex = new THREE.CanvasTexture((() => {
      const c = document.createElement('canvas')
      c.width = 256
      c.height = 4
      const g = c.getContext('2d')!
      const grd = g.createLinearGradient(0, 0, 256, 0)
      ;['#1BAF35', '#133966', '#5F0D39', '#133966', '#1BAF35'].forEach((s, i) => grd.addColorStop(i / 4, s))
      g.fillStyle = grd
      g.fillRect(0, 0, 256, 4)
      return c
    })())
    edgeTex.colorSpace = THREE.SRGBColorSpace
    const edge = new THREE.MeshPhysicalMaterial({ map: edgeTex, metalness: 0.6, roughness: 0.3, clearcoat: 1 })
    const body = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 0.22, 96, 1), [edge, face, face])
    body.rotation.x = Math.PI / 2
    coin.add(body)
    const glass = new THREE.Mesh(
      new THREE.CylinderGeometry(0.74, 0.74, 0.05, 96),
      new THREE.MeshPhysicalMaterial({ color: 0xe4ffe8, transparent: true, opacity: 0.26, roughness: 0.55, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.4, depthWrite: false }),
    )
    glass.rotation.x = Math.PI / 2
    glass.renderOrder = 2
    root.add(glass)
    return {
      root,
      tick(t) {
        coin.rotation.y = Math.sin(t * 0.6) * 0.9 + 0.5
        coin.position.y = Math.sin(t * 0.8) * 0.05
        glass.position.set(-0.12 + Math.sin(t * 0.6 - 0.6) * 0.1, 0.02 + Math.sin(t * 0.8 - 0.7) * 0.06, 0.42)
        glass.rotation.y = coin.rotation.y * 0.4
      },
    }
  },
}

const gate: ModelDef = {
  id: 'accel-gate',
  family: 'accelerator',
  name: 'Launch gate',
  line: 'Projects passing a ring of segments that light in sequence and throw them forward.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const R = 1.05
    const segs = Array.from({ length: 24 }, (_, i) => {
      const a = (i / 24) * Math.PI * 2
      const g = new THREE.Group()
      const block = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.26, 0.34), obsidian({ color: 0x101313 }))
      g.add(block)
      const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.05, 0.3), glow(o.accent, 0.3))
      lamp.position.y = -0.11
      g.add(lamp)
      g.position.set(Math.cos(a) * R, Math.sin(a) * R, 0)
      g.rotation.z = a + Math.PI / 2
      root.add(g)
      return lamp
    })
    const frame = new THREE.Mesh(new THREE.TorusGeometry(R + 0.17, 0.03, 8, 128), gunmetal())
    root.add(frame)
    const rand = rng(4)
    const pods = Array.from({ length: 5 }, (_, i) => {
      const m = new THREE.Mesh(new THREE.OctahedronGeometry(0.11, 0), i % 2 ? glow(o.second, 1.3) : glow(o.accent, 1.3))
      const trail = new THREE.Mesh(new THREE.CylinderGeometry(0.0, 0.05, 1, 8, 1, true), additive(i % 2 ? o.second : o.accent, 0.5))
      trail.rotation.x = -Math.PI / 2
      m.add(trail)
      root.add(m)
      return { m, trail, off: i / 5, x: (rand() - 0.5) * 0.9, y: (rand() - 0.5) * 0.9 }
    })
    root.rotation.y = 0.45
    return {
      root,
      tick(t) {
        const head = (t * 1.6) % 1
        segs.forEach((l, i) => {
          const d = Math.min(Math.abs(i / 24 - head), 1 - Math.abs(i / 24 - head))
          ;(l.material as THREE.MeshBasicMaterial).color.copy(o.accent).multiplyScalar(0.25 + 1.4 * Math.max(0, 1 - d * 6))
        })
        for (const p of pods) {
          const u = (t * 0.28 + p.off) % 1
          const z = -2.4 + easeIn(u) * 5.2
          p.m.position.set(p.x * (1 - smooth(u * 2)), p.y * (1 - smooth(u * 2)), z)
          const sp = Math.max(0.05, easeIn(u) * 1.6)
          p.trail.scale.set(1, sp, 1)
          p.trail.position.z = -sp / 2
          p.m.visible = u < 0.97
          p.m.rotation.z = t * 3
        }
      },
    }
  },
}

const cyclotron: ModelDef = {
  id: 'accel-cyclotron',
  family: 'accelerator',
  name: 'Cyclotron',
  line: 'Two dees and a gap: a charge spiralling outward, faster each pass, until it leaves as a beam.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const R = 1.1
    const deeMat = new THREE.MeshPhysicalMaterial({ color: 0x1a201f, metalness: 0.85, roughness: 0.3, clearcoat: 0.6 })
    for (const s of [0, 1]) {
      const dee = new THREE.Mesh(new THREE.CylinderGeometry(R, R, 0.22, 64, 1, false, s * Math.PI + 0.04, Math.PI - 0.08), deeMat)
      dee.position.x = s ? -0.06 : 0.06
      root.add(dee)
      const arc: THREE.Vector3[] = []
      for (let k = 0; k <= 48; k++) {
        const th = s * Math.PI + 0.04 + (k / 48) * (Math.PI - 0.08)
        arc.push(new THREE.Vector3(R * Math.sin(th) + (s ? -0.06 : 0.06), 0.112, R * Math.cos(th)))
      }
      const lip = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(arc), 64, 0.012, 6), glow(s ? o.second : o.accent, 0.9))
      root.add(lip)
    }
    const gapMat = additive(o.accent, 0.25)
    const gap = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.2, 2 * R), gapMat)
    root.add(gap)
    const N = 600
    const trail = new Float32Array(N * 3)
    const tc = new Float32Array(N * 3)
    const trailPts = points(trail, tc, 0.04)
    trailPts.frustumCulled = false
    root.add(trailPts)
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.05, 16, 12), glow('#ffffff', 1.6))
    root.add(ball)
    const bh = halo(o.accent, 0.5, 0.8)
    ball.add(bh)
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1, 8), glow(o.accent, 1.5))
    beam.rotation.x = Math.PI / 2
    root.add(beam)
    const turns = 5
    const path = (u: number) => {
      const a = u * turns * Math.PI * 2
      const r = 0.08 + u * (R - 0.16)
      return new THREE.Vector3(Math.cos(a) * r, 0.14, Math.sin(a) * r)
    }
    const col = new THREE.Color()
    root.rotation.x = 0.5
    return {
      root,
      tick(t) {
        const c = loop(t, 6)
        const u = Math.min(1, Math.pow(c / 4, 0.8))
        const p = path(u)
        ball.position.copy(p)
        ball.visible = c < 4
        for (let i = 0; i < N; i++) {
          const k = u - (i / N) * 0.35
          const q = k > 0 ? path(k) : p
          trail.set([q.x, q.y, q.z], i * 3)
          col.copy(o.accent).lerp(o.second, i / N).multiplyScalar(k > 0 ? 1.3 * (1 - i / N) : 0)
          tc.set([col.r, col.g, col.b], i * 3)
        }
        trailPts.geometry.attributes.position.needsUpdate = true
        trailPts.geometry.attributes.color.needsUpdate = true
        const b = smooth((c - 4) / 0.25) * (1 - smooth((c - 5.2) / 0.6))
        const end = path(1)
        beam.visible = b > 0.01
        beam.scale.set(1, 0.01 + b * 2.5, 1)
        beam.position.set(end.x, end.y, end.z + (b * 2.5) / 2)
        gapMat.opacity = 0.15 + 0.35 * Math.max(0, Math.cos(u * turns * Math.PI * 4))
        root.rotation.y = t * 0.15
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [coinIcon, gate, cyclotron]
