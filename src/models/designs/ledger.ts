import * as THREE from 'three'
import { glow, gunmetal, halo, obsidian, rng, rod, tag } from '../../lib/kit'
import { easeOut, smooth } from '../../lib/forms'
import { assemblyClock, clipsDuration, glb, player } from '../../lib/glb'
import { remap } from '../brand'
import { drawn, grained } from '../v2/ledger'
import type { ModelDef } from '../types'

const grid: ModelDef = {
  id: 'ledger-grid',
  family: 'ledger',
  name: 'Block-lattice',
  line: 'One lane per account, blocks arriving at each head, momentum bars sweeping in to confirm them.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const A = 9
    const COLS = 15
    const step = 0.24
    const span = COLS * step
    const geo = new THREE.BoxGeometry(0.16, 0.16, 0.16)
    const done = new THREE.MeshPhysicalMaterial({ color: 0x1b3a26, emissive: o.accent, emissiveIntensity: 0.35, metalness: 0.4, roughness: 0.3, clearcoat: 1 })
    const pend = new THREE.MeshPhysicalMaterial({ color: 0x0e1211, emissive: o.second, emissiveIntensity: 0.25, metalness: 0.3, roughness: 0.4, transparent: true, opacity: 0.75 })
    const lanes = new THREE.Group()
    root.add(lanes)
    const laneMat = new THREE.MeshStandardMaterial({ color: 0x1a201f, metalness: 0.7, roughness: 0.45 })
    for (let a = 0; a < A; a++) {
      const z = (a - (A - 1) / 2) * 0.26
      const l = new THREE.Mesh(new THREE.BoxGeometry(span, 0.012, 0.03), laneMat)
      l.position.set(0, -0.09, z)
      lanes.add(l)
    }
    const slots: { m: THREE.Mesh; col: number; a: number; wrap: number }[] = []
    for (let c = 0; c < COLS; c++) {
      for (let a = 0; a < A; a++) {
        const m = new THREE.Mesh(geo, done)
        m.position.z = (a - (A - 1) / 2) * 0.26
        lanes.add(m)
        slots.push({ m, col: c, a, wrap: -1 })
      }
    }
    const bars = Array.from({ length: Math.ceil(COLS / 3) }, (_, i) => {
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.035, A * 0.26 + 0.2), glow(o.accent, 1.1))
      b.position.y = 0.14
      lanes.add(b)
      return { b, col: i * 3 }
    })
    const filled = (col: number, wrap: number, a: number) => {
      const r = rng(col * 131 + wrap * 977 + a * 17)()
      return r < 0.42
    }
    root.rotation.set(0.5, -0.55, 0)
    return {
      root,
      tick(t) {
        const shift = t * 0.35
        for (const s of slots) {
          const raw = s.col * step - shift
          const wrap = Math.floor(raw / span)
          const x = raw - wrap * span - span / 2
          s.m.position.x = x
          const on = filled(s.col, wrap, s.a)
          s.m.visible = on
          const head = span / 2 - x
          s.m.material = head < 3 * step ? pend : done
          const pop = smooth(head / (step * 0.8))
          s.m.scale.setScalar(Math.max(0.01, pop))
        }
        for (const b of bars) {
          const raw = b.col * step - shift
          const x = raw - Math.floor(raw / span) * span - span / 2
          b.b.position.x = x
          b.b.visible = span / 2 - x > 3 * step
        }
      },
    }
  },
}

// The whitepaper's consensus figure, modelled in Blender (blender/ledger_dag.py).
const dag: ModelDef = {
  id: 'ledger-dag',
  family: 'ledger',
  name: 'Meta-DAG',
  line: 'The whitepaper figure in 3D: four Pillars, their events stacking up each thread, each epoch linking every Pillar to the rest.',
  from: 'Zenon',
  ref: 'refs/ledger/whitepaper-fig2-metadag.png',
  build(o) {
    const g = glb('models/ledger-dag.glb')
    const model = g.scene.clone(true)
    const edge = o.accent.clone().lerp(new THREE.Color(1, 1, 1), 0.5)
    const threads = drawn(new THREE.MeshStandardMaterial({ color: 0x3a4442, metalness: 0.85, roughness: 0.3 }), 'dag-thread', 24, edge)
    const links = drawn(tag(new THREE.MeshBasicMaterial({ color: o.accent.clone().multiplyScalar(0.55) })), 'dag-link', 14, edge)
    remap(model, {
      M_Base: grained(new THREE.MeshPhysicalMaterial({ color: 0x1a1e1e, metalness: 0.7, roughness: 0.34, clearcoat: 0.5, clearcoatRoughness: 0.2, envMapIntensity: 0.3 }), 'dag-base', 0.22, 30),
      M_Trim: grained(new THREE.MeshStandardMaterial({ color: 0x2c3232, metalness: 0.9, roughness: 0.22, envMapIntensity: 0.3 }), 'dag-trim', 0.15, 60),
      M_Letter: glow(o.accent, 0.85),
      M_Thread: threads.m,
      M_Square: grained(obsidian({ color: 0x0b0d0d, roughness: 0.2, envMapIntensity: 0.3, clearcoat: 0.4, clearcoatRoughness: 0.3 }), 'dag-square', 0.25, 70),
      M_Inlay: glow(o.accent, 0.6),
      M_Diamond: new THREE.MeshStandardMaterial({ color: o.accent, emissive: o.accent, emissiveIntensity: 0.18, metalness: 0.3, roughness: 0.3, envMapIntensity: 0.3 }),
      M_Dot: new THREE.MeshStandardMaterial({ color: 0xb8bcbc, metalness: 0.2, roughness: 0.35, envMapIntensity: 0.3 }),
      M_Link: links.m,
    })
    const wrap = new THREE.Group()
    wrap.add(model)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        for (const d of [threads, links]) {
          d.u.uF.value = f
          d.u.uT.value = t
        }
        links.u.uPulse.value = settled
        wrap.rotation.y = Math.sin(t * 0.4) * 0.3 * settled
        wrap.rotation.x = Math.sin(t * 0.27) * 0.05 * settled
      },
    }
  },
}

const tower: ModelDef = {
  id: 'ledger-tower',
  family: 'ledger',
  name: 'Momentum stack',
  line: 'Account chains standing round a tower of momentums, their blocks flying in to seal each new layer.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const K = 7
    const h = 0.26
    const discMat = obsidian({ color: 0x0f1312 })
    const discs = Array.from({ length: K }, () => {
      const d = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, h * 0.72, 6), discMat)
      const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.425, 0.425, 0.02, 6, 1, true), glow(o.accent, 1))
      d.add(ring)
      root.add(d)
      return { d, ring }
    })
    const C = 6
    const R = 1.15
    const cubeGeo = new THREE.BoxGeometry(0.1, 0.1, 0.1)
    const chainMat = new THREE.MeshPhysicalMaterial({ color: 0x1a2622, emissive: o.second, emissiveIntensity: 0.35, metalness: 0.4, roughness: 0.3 })
    for (let c = 0; c < C; c++) {
      const a = (c / C) * Math.PI * 2
      for (let k = 0; k < 9; k++) {
        const m = new THREE.Mesh(cubeGeo, chainMat)
        m.position.set(Math.cos(a) * R, -1 + k * 0.2, Math.sin(a) * R)
        m.rotation.y = -a
        root.add(m)
      }
      root.add(rod(new THREE.Vector3(Math.cos(a) * R, -1.1, Math.sin(a) * R), new THREE.Vector3(Math.cos(a) * R, 0.8, Math.sin(a) * R), 0.01, gunmetal(), 4))
    }
    const flyMat = glow(o.accent, 1.4)
    const fliers = Array.from({ length: C }, (_, c) => {
      const m = new THREE.Mesh(cubeGeo, flyMat)
      root.add(m)
      return { m, a: (c / C) * Math.PI * 2 }
    })
    const cap = halo(o.accent, 0.9, 0.4)
    root.add(cap)
    const STEP = 1.6
    return {
      root,
      tick(t) {
        const f = (t / STEP) % 1
        const land = smooth((f - 0.65) / 0.3)
        discs.forEach(({ d, ring }, k) => {
          const y = -1 + (k - land) * h
          d.position.y = y
          const top = k === K - 1
          d.scale.setScalar(top ? Math.max(0.001, easeOut((f - 0.55) / 0.3)) : k === 0 ? 1 - land : 1)
          ;(ring.material as THREE.MeshBasicMaterial).color.copy(o.accent).multiplyScalar(top ? 1.6 : 0.5 + 0.1 * k)
        })
        const topY = -1 + (K - 1 - land) * h
        cap.position.y = topY + 0.1
        cap.material.opacity = 0.2 + 0.4 * Math.sin(f * Math.PI)
        for (const q of fliers) {
          const u = smooth(f / 0.6)
          const from = new THREE.Vector3(Math.cos(q.a) * R, 0.6, Math.sin(q.a) * R)
          const to = new THREE.Vector3(Math.cos(q.a) * 0.2, topY, Math.sin(q.a) * 0.2)
          q.m.position.lerpVectors(from, to, u)
          q.m.position.y += Math.sin(u * Math.PI) * 0.35
          q.m.visible = f < 0.62
          q.m.rotation.set(t * 3, t * 2, 0)
        }
        root.rotation.y = t * 0.2
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [grid, dag, tower]
