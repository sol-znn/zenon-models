import * as THREE from 'three'
import { glow, halo, hexShape, obsidian, rng, rod } from '../../lib/kit'
import { discVoronoi, easeIn, easeOut, loop, smooth } from '../../lib/forms'
import { faceCanvases } from '../zts'
import type { ModelDef } from '../types'

function planarFace(label: string, seed: number, accent: THREE.Color) {
  const { map, emissive, bump } = faceCanvases(label, seed, accent, false)
  for (const t of [map, emissive, bump]) {
    t.center.set(0, 0)
    t.repeat.set(0.5, 0.5)
    t.offset.set(0.5, 0.5)
  }
  return new THREE.MeshStandardMaterial({ map, bumpMap: bump, bumpScale: 2, emissiveMap: emissive, emissive: 0xffffff, emissiveIntensity: 0.7, metalness: 0.5, roughness: 0.55 })
}

const shatter: ModelDef = {
  id: 'zts-shatter',
  family: 'zts',
  name: 'Shatter',
  line: 'The token coin breaking into its Voronoi cells and closing again, rim and all.',
  from: 'Syrius',
  ref: 'refs/syrius-zts-shatter.png',
  build(o) {
    const root = new THREE.Group()
    const R = 1
    const T = 0.16
    const rand = rng(33)
    const seeds: THREE.Vector2[] = []
    while (seeds.length < 30) {
      const a = rand() * Math.PI * 2
      const r = Math.sqrt(rand()) * R * 0.96
      const p = new THREE.Vector2(Math.cos(a) * r, Math.sin(a) * r)
      if (seeds.every((s) => s.distanceTo(p) > 0.22)) seeds.push(p)
    }
    const face = planarFace('ZTS', 51, o.accent)
    const edge = obsidian({ color: 0x0c0d0d })
    const rim = glow(o.accent, 1.3)
    const cells = discVoronoi(seeds, R, 96).map((poly) => {
      const cen = poly.reduce((a, p) => a.add(p), new THREE.Vector2()).divideScalar(poly.length)
      const g = new THREE.ExtrudeGeometry(new THREE.Shape(poly), { depth: T, bevelEnabled: false, curveSegments: 1 })
      g.translate(-cen.x, -cen.y, -T / 2)
      const m = new THREE.Mesh(g, [face, edge])
      m.position.set(cen.x, cen.y, 0)
      for (let i = 0; i < poly.length; i++) {
        const a = poly[i]
        const b = poly[(i + 1) % poly.length]
        if (a.length() > R - 1e-3 && b.length() > R - 1e-3) {
          m.add(rod(new THREE.Vector3(a.x - cen.x, a.y - cen.y, 0), new THREE.Vector3(b.x - cen.x, b.y - cen.y, 0), 0.012, rim, 5))
        }
      }
      root.add(m)
      const out = new THREE.Vector3(cen.x, cen.y, 0).multiplyScalar(0.9).add(new THREE.Vector3(0, 0, (rand() - 0.5) * 1.4))
      return { m, home: m.position.clone(), out, spin: new THREE.Vector3((rand() - 0.5) * 5, (rand() - 0.5) * 5, (rand() - 0.5) * 3), d: cen.length() * 0.35 + rand() * 0.15 }
    })
    const h = halo(o.accent, 3, 0.15)
    h.position.z = -0.3
    root.add(h)
    return {
      root,
      tick(t) {
        const c = loop(t, 9)
        for (const s of cells) {
          const go = easeOut((c - 3.2 - s.d) / 1.3)
          const back = easeIn((c - 6.4 - (0.5 - s.d)) / 1.4)
          const e = go * (1 - back)
          s.m.position.copy(s.home).addScaledVector(s.out, e)
          s.m.rotation.set(s.spin.x * e, s.spin.y * e, s.spin.z * e)
        }
        root.rotation.y = Math.sin(t * 0.5) * 0.5 + 0.3
        root.rotation.x = Math.sin(t * 0.37) * 0.1
        face.emissiveIntensity = 0.6 + Math.sin(t * 2) * 0.15
      },
    }
  },
}

const hex: ModelDef = {
  id: 'zts-hex',
  family: 'zts',
  name: 'Hex token',
  line: 'The token struck as a hexagon, the shape of everything else in Syrius, with chips in orbit.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const token = new THREE.Group()
    root.add(token)
    const T = 0.18
    const geo = new THREE.ExtrudeGeometry(hexShape(1, Math.PI / 6), { depth: T, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.025, bevelSegments: 3, curveSegments: 1 })
    geo.translate(0, 0, -T / 2)
    const face = planarFace('ZTS', 64, o.accent)
    const edge = obsidian({ color: 0x0d0f0f })
    token.add(new THREE.Mesh(geo, [face, edge]))
    const line = glow(o.accent, 1.2)
    for (const z of [T / 2 + 0.026, -T / 2 - 0.026]) {
      for (let i = 0; i < 6; i++) {
        const a = Math.PI / 6 + (i * Math.PI) / 3
        const b = a + Math.PI / 3
        const r = 0.93
        token.add(rod(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, z), new THREE.Vector3(Math.cos(b) * r, Math.sin(b) * r, z), 0.008, line, 4))
      }
    }
    const chips: THREE.Mesh[] = []
    const chipGeo = new THREE.ExtrudeGeometry(hexShape(0.12, Math.PI / 6), { depth: 0.04, bevelEnabled: false })
    chipGeo.translate(0, 0, -0.02)
    for (let i = 0; i < 6; i++) {
      const m = new THREE.Mesh(chipGeo, i % 2 ? edge : glow(o.accent, 1))
      root.add(m)
      chips.push(m)
    }
    return {
      root,
      tick(t) {
        const c = loop(t, 7)
        const flip = smooth((c - 5) / 0.9) * Math.PI * 2
        token.rotation.set(flip, Math.sin(t * 0.6) * 0.55, 0)
        chips.forEach((m, i) => {
          const a = t * 0.6 + (i * Math.PI) / 3
          m.position.set(Math.cos(a) * 1.55, Math.sin(a * 2) * 0.12, Math.sin(a) * 1.55 * 0.5)
          m.rotation.set(t + i, t * 1.3, 0)
        })
        face.emissiveIntensity = 0.6 + Math.sin(t * 2) * 0.15
      },
    }
  },
}

const stack: ModelDef = {
  id: 'zts-stack',
  family: 'zts',
  name: 'Mint',
  line: 'Tokens minted onto a stack, ZNN, QSR and ZTS, each landing with a ring of light.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const N = 8
    const R = 0.62
    const H = 0.1
    const faces = [planarFace('ZNN', 12, o.accent), planarFace('QSR', 13, o.second), planarFace('ZTS', 14, o.accent)]
    for (const f of faces) {
      for (const t of [f.map!, f.emissiveMap!, f.bumpMap!]) {
        t.repeat.set(0.5 / R, 0.5 / R)
      }
    }
    const edge = obsidian({ color: 0x101212 })
    const geo = new THREE.CylinderGeometry(R, R, H, 96, 1)
    const uv = geo.attributes.uv as THREE.BufferAttribute
    const pos = geo.attributes.position as THREE.BufferAttribute
    for (let i = 0; i < pos.count; i++) {
      if (Math.abs(Math.abs(pos.getY(i)) - H / 2) < 1e-6 && Math.abs(geo.attributes.normal.getY(i)) > 0.5) uv.setXY(i, -pos.getX(i), -pos.getZ(i))
    }
    const coins = Array.from({ length: N }, (_, i) => {
      const m = new THREE.Mesh(geo, [edge, faces[i % 3], faces[i % 3]])
      const rim = new THREE.Mesh(new THREE.TorusGeometry(R, 0.008, 6, 96), glow(i % 3 === 1 ? o.second : o.accent, 1.2))
      rim.rotation.x = Math.PI / 2
      m.add(rim)
      m.rotation.y = i * 0.7
      root.add(m)
      return m
    })
    const land = new THREE.Mesh(new THREE.RingGeometry(0.66, 0.7, 64), glow(o.accent, 1))
    land.rotation.x = -Math.PI / 2
    root.add(land)
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.9, 0.08, 96), new THREE.MeshStandardMaterial({ color: 0x151a19, metalness: 0.6, roughness: 0.6 }))
    base.position.y = -0.04
    root.add(base)
    const top = (i: number) => H / 2 + 0.005 + i * (H + 0.008)
    coins.forEach((m, i) => (m.position.y = top(i)))
    root.position.y = -0.45
    return {
      root,
      tick(t) {
        const c = loop(t, 12, 6.5)
        let lastLand = -1
        coins.forEach((m, i) => {
          const s = 0.4 + i * 0.75
          const u = easeIn((c - s) / 0.45)
          const off = smooth((c - 10.2 - (N - 1 - i) * 0.12) / 0.5)
          m.position.y = top(i) + (1 - u) * 2.6 + off * 3
          m.visible = u > 0 && off < 1
          m.rotation.y = i * 0.7 + (1 - u) * 3
          if (u >= 1 && c - s - 0.45 < 0.5) lastLand = i
        })
        if (lastLand >= 0) {
          const k = (c - (0.4 + lastLand * 0.75) - 0.45) / 0.5
          land.visible = true
          land.position.y = top(lastLand)
          land.scale.setScalar(1 + k * 0.6)
          ;(land.material as THREE.MeshBasicMaterial).color.copy(o.accent).multiplyScalar(1.2 * (1 - k))
        } else land.visible = false
        root.rotation.y = t * 0.25
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [shatter, hex, stack]
