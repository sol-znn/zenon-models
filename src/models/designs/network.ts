import * as THREE from 'three'
import { glow, gunmetal, halo, hexShape, obsidian, rng } from '../../lib/kit'
import { smooth } from '../../lib/forms'
import type { ModelDef } from '../types'

const orbital: ModelDef = {
  id: 'net-orbital',
  family: 'network',
  name: 'Orbital mesh',
  line: 'Nodes on three crossing orbits, linking to whoever is near and letting go as they pass.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const R = 1.1
    const tilts = [new THREE.Euler(0.3, 0, 0.2), new THREE.Euler(-0.5, 0.9, 0), new THREE.Euler(1.2, -0.6, 0.4)]
    const orbitMat = new THREE.MeshStandardMaterial({ color: 0x27302d, metalness: 0.7, roughness: 0.4 })
    const nodeGeo = new THREE.CylinderGeometry(0.085, 0.085, 0.18, 6)
    const nodes: { m: THREE.Mesh; q: THREE.Quaternion; a: number; s: number }[] = []
    tilts.forEach((e, k) => {
      const q = new THREE.Quaternion().setFromEuler(e)
      const ring = new THREE.Mesh(new THREE.TorusGeometry(R, 0.006, 6, 128), orbitMat)
      ring.quaternion.copy(q)
      root.add(ring)
      for (let i = 0; i < 7; i++) {
        const m = new THREE.Mesh(nodeGeo, i === 0 ? glow(o.accent, 1.3) : obsidian({ color: 0x111514, emissive: k === 1 ? o.second : o.accent, emissiveIntensity: 0.4 }))
        root.add(m)
        nodes.push({ m, q, a: (i / 7) * Math.PI * 2, s: 0.25 + k * 0.08 })
      }
    })
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.22, 2), obsidian({ color: 0x0c100e, emissive: o.accent, emissiveIntensity: 0.25 }))
    root.add(core)
    root.add(halo(o.accent, 1.2, 0.35))
    const MAX = 160
    const lp = new Float32Array(MAX * 6)
    const lc = new Float32Array(MAX * 6)
    const lg = new THREE.BufferGeometry()
    lg.setAttribute('position', new THREE.BufferAttribute(lp, 3))
    lg.setAttribute('color', new THREE.BufferAttribute(lc, 3))
    const lmat = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, toneMapped: false, blending: THREE.AdditiveBlending, depthWrite: false })
    lmat.userData.glow = true
    const lines = new THREE.LineSegments(lg, lmat)
    lines.frustumCulled = false
    root.add(lines)
    const v = new THREE.Vector3()
    return {
      root,
      tick(t) {
        for (const n of nodes) {
          const a = n.a + t * n.s
          v.set(Math.cos(a) * R, Math.sin(a) * R, 0).applyQuaternion(n.q)
          n.m.position.copy(v)
          n.m.rotation.set(t, t * 0.7, 0)
        }
        let k = 0
        for (let i = 0; i < nodes.length && k < MAX; i++) {
          for (let j = i + 1; j < nodes.length && k < MAX; j++) {
            const d = nodes[i].m.position.distanceTo(nodes[j].m.position)
            if (d > 0.85) continue
            const w = 1 - d / 0.85
            const c = (i + j) % 3 ? o.accent : o.second
            lp.set([...nodes[i].m.position.toArray(), ...nodes[j].m.position.toArray()], k * 6)
            lc.set([c.r * w * 1.6, c.g * w * 1.6, c.b * w * 1.6, c.r * w * 1.6, c.g * w * 1.6, c.b * w * 1.6], k * 6)
            k++
          }
        }
        lg.setDrawRange(0, k * 2)
        lg.attributes.position.needsUpdate = true
        lg.attributes.color.needsUpdate = true
        root.rotation.y = t * 0.1
      },
    }
  },
}

const hexmap: ModelDef = {
  id: 'net-hexmap',
  family: 'network',
  name: 'Hex map',
  line: 'The network as a honeycomb: nodes stand out of it, and each message spreads as a wave.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const rand = rng(41)
    const size = 0.16
    const geo = new THREE.ExtrudeGeometry(hexShape(size * 0.94), { depth: 1, bevelEnabled: false })
    geo.rotateX(-Math.PI / 2)
    const base = new THREE.MeshStandardMaterial({ color: 0x2a3331, metalness: 0.6, roughness: 0.38 })
    const lit = new THREE.MeshPhysicalMaterial({ color: 0x163222, emissive: o.accent, emissiveIntensity: 0.8, metalness: 0.4, roughness: 0.3 })
    const nodeMat = obsidian({ color: 0x0c0f0e })
    const cells: { m: THREE.Mesh; p: THREE.Vector2; node: boolean; cap?: THREE.Mesh }[] = []
    const RINGS = 6
    for (let q = -RINGS; q <= RINGS; q++) {
      for (let r = -RINGS; r <= RINGS; r++) {
        if (Math.abs(q + r) > RINGS) continue
        const x = size * Math.sqrt(3) * (q + r / 2)
        const z = size * 1.5 * r
        const node = rand() < 0.1
        const m = new THREE.Mesh(geo, node ? nodeMat : base)
        m.position.set(x, 0, z)
        root.add(m)
        const cell: (typeof cells)[number] = { m, p: new THREE.Vector2(x, z), node }
        if (node) {
          const cap = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.5, size * 0.5, 0.02, 6), glow(o.accent, 1.2))
          root.add(cap)
          cell.cap = cap
        }
        cells.push(cell)
      }
    }
    const nodes = cells.filter((c) => c.node)
    const waves = [0, 1, 2].map((i) => ({ at: i * 1.4, from: nodes[i % nodes.length].p }))
    root.position.y = -0.2
    root.rotation.x = 0.45
    return {
      root,
      tick(t) {
        for (const w of waves) {
          if (t - w.at > 4.2) {
            w.at += 4.2
            w.from = nodes[Math.floor(rand() * nodes.length)].p
          }
        }
        for (const c of cells) {
          let e = 0
          for (const w of waves) {
            const r = (t - w.at) * 1.1
            const d = Math.abs(c.p.distanceTo(w.from) - r)
            e = Math.max(e, (1 - smooth(d / 0.25)) * (1 - smooth(r / 2.4)))
          }
          const hgt = (c.node ? 0.45 : 0.08) + e * 0.18
          c.m.scale.y = hgt
          if (!c.node) c.m.material = e > 0.35 ? lit : base
          if (c.cap) {
            c.cap.position.set(c.p.x, hgt + 0.012, c.p.y)
            ;(c.cap.material as THREE.MeshBasicMaterial).color.copy(o.accent).multiplyScalar(1 + e * 1.2)
          }
        }
        root.rotation.y = t * 0.08
      },
    }
  },
}

function roundedRect(w: number, h: number, r: number) {
  const s = new THREE.Shape()
  s.moveTo(-w / 2 + r, -h / 2)
  s.lineTo(w / 2 - r, -h / 2)
  s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r)
  s.lineTo(w / 2, h / 2 - r)
  s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2)
  s.lineTo(-w / 2 + r, h / 2)
  s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r)
  s.lineTo(-w / 2, -h / 2 + r)
  s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2)
  return s
}

const linked: ModelDef = {
  id: 'net-linked',
  family: 'network',
  name: 'Linked nodes',
  line: 'The zenon.network node icon, two framed squares and a bridge, closed into a ring of peers.',
  from: 'Zenon',
  ref: 'refs/zenon-network/node-icon.svg',
  build(o) {
    const root = new THREE.Group()
    const ring = new THREE.Group()
    root.add(ring)
    const N = 8
    const R = 1.15
    const frame = roundedRect(0.36, 0.36, 0.07)
    frame.holes.push(roundedRect(0.27, 0.27, 0.05))
    const frameGeo = new THREE.ExtrudeGeometry(frame, { depth: 0.06, bevelEnabled: true, bevelThickness: 0.01, bevelSize: 0.008, bevelSegments: 2 })
    frameGeo.translate(0, 0, -0.03)
    const innerGeo = new THREE.ExtrudeGeometry(roundedRect(0.2, 0.2, 0.03), { depth: 0.05, bevelEnabled: false })
    innerGeo.translate(0, 0, -0.025)
    const metal = new THREE.MeshPhysicalMaterial({ color: 0x2d3533, metalness: 0.85, roughness: 0.28, clearcoat: 0.6 })
    const inners: THREE.MeshPhysicalMaterial[] = []
    for (let i = 0; i < N; i++) {
      const a = (i / N) * Math.PI * 2
      const g = new THREE.Group()
      g.position.set(Math.cos(a) * R, 0, Math.sin(a) * R)
      g.rotation.y = -a
      g.add(new THREE.Mesh(frameGeo, metal))
      const m = new THREE.MeshPhysicalMaterial({ color: 0x14231b, emissive: i % 2 ? o.second : o.accent, emissiveIntensity: 0.2, metalness: 0.3, roughness: 0.3 })
      inners.push(m)
      g.add(new THREE.Mesh(innerGeo, m))
      ring.add(g)
      const b = (i + 0.5) / N * Math.PI * 2
      const bridge = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 2 * R * Math.sin(Math.PI / N) - 0.38), metal)
      bridge.position.set(Math.cos(b) * R * Math.cos(Math.PI / N), 0, Math.sin(b) * R * Math.cos(Math.PI / N))
      bridge.rotation.y = -b
      ring.add(bridge)
    }
    const pulse = new THREE.Mesh(new THREE.SphereGeometry(0.045, 12, 8), glow('#ffffff', 1.5))
    const ph = halo(o.accent, 0.6, 0.8)
    pulse.add(ph)
    ring.add(pulse)
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.05, 6), gunmetal())
    root.add(hub)
    root.rotation.x = 0.45
    return {
      root,
      tick(t) {
        const u = (t * 0.18) % 1
        const a = u * Math.PI * 2
        pulse.position.set(Math.cos(a) * R, 0, Math.sin(a) * R)
        inners.forEach((m, i) => {
          const d = Math.min(Math.abs(i / N - u), 1 - Math.abs(i / N - u)) * N
          m.emissiveIntensity = 0.2 + 1.4 * Math.max(0, 1 - d * 1.5)
        })
        ring.rotation.y = -t * 0.12
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [orbital, hexmap, linked]
