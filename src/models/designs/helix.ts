import * as THREE from 'three'
import { AURORA, auroraMaterial } from '../../lib/aurora'
import { glow, halo, obsidian, points, rng, rod } from '../../lib/kit'
import type { ModelDef } from '../types'

const ribbon: ModelDef = {
  id: 'helix-ribbon',
  family: 'helix',
  name: 'Ribbon',
  line: 'The hero helix as one twisting band of the site gradient, light running along both edges.',
  from: 'Zenon',
  ref: 'refs/zenon-network/dna_000.png',
  build(o) {
    const root = new THREE.Group()
    const S = 180
    const L = 2.8
    const W = 0.78
    const pos = new Float32Array((S + 1) * 2 * 3)
    const idx: number[] = []
    for (let i = 0; i < S; i++) {
      const a = i * 2
      idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2)
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    geo.setIndex(idx)
    const mat = auroraMaterial('y', 2.6, 1.15, 0.92)
    mat.side = THREE.DoubleSide
    mat.depthWrite = false
    const band = new THREE.Mesh(geo, mat)
    root.add(band)
    const back = new THREE.Mesh(geo, obsidian({ color: 0x0a0c0c, side: THREE.DoubleSide, transparent: true, opacity: 0.35, depthWrite: false }))
    back.scale.setScalar(0.995)
    root.add(back)
    const NE = 90
    const ep = new Float32Array(NE * 3)
    const ec = new Float32Array(NE * 3)
    const tint = new THREE.Color()
    for (let i = 0; i < NE; i++) {
      tint.copy(i % 2 ? o.accent : o.second).multiplyScalar(1.4)
      ec.set([tint.r, tint.g, tint.b], i * 3)
    }
    const sparks = points(ep, ec, 0.07)
    sparks.frustumCulled = false
    band.frustumCulled = false
    root.add(sparks)
    const frame = (y: number, t: number) => {
      const th = y * 2.3 + t * 0.9
      const cx = Math.sin(y * 1.1 + t * 0.3) * 0.5
      const cz = Math.cos(y * 0.9) * 0.12
      return { cx, cz, dx: Math.cos(th), dz: Math.sin(th) }
    }
    return {
      root,
      tick(t) {
        for (let i = 0; i <= S; i++) {
          const y = -L / 2 + (i / S) * L
          const { cx, cz, dx, dz } = frame(y, t)
          const w = W * (0.55 + 0.45 * Math.sin((i / S) * Math.PI))
          pos.set([cx - dx * w * 0.5, y, cz - dz * w * 0.5, cx + dx * w * 0.5, y, cz + dz * w * 0.5], i * 6)
        }
        geo.attributes.position.needsUpdate = true
        geo.computeBoundingSphere()
        const sp = sparks.geometry.attributes.position as THREE.BufferAttribute
        for (let i = 0; i < NE; i++) {
          const u = ((i / NE) * 1.0 + t * 0.08) % 1
          const y = -L / 2 + u * L
          const { cx, cz, dx, dz } = frame(y, t)
          const w = W * (0.55 + 0.45 * Math.sin(u * Math.PI)) * 0.5 * (i % 2 ? 1 : -1)
          sp.setXYZ(i, cx + dx * w, y, cz + dz * w)
        }
        sp.needsUpdate = true
        root.rotation.y = t * 0.15
      },
    }
  },
}

const blocks: ModelDef = {
  id: 'helix-blocks',
  family: 'helix',
  name: 'Block helix',
  line: 'Momentums as the base pairs of the helix: blocks on two strands, a pulse climbing through them.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const N = 22
    const H = 2.6
    const R = 0.62
    const dark = obsidian({ color: 0x111515 })
    const lit = new THREE.MeshPhysicalMaterial({ color: 0x1e3a2a, emissive: o.accent, emissiveIntensity: 0.6, metalness: 0.4, roughness: 0.3, clearcoat: 1 })
    const lit2 = new THREE.MeshPhysicalMaterial({ color: 0x1e2a44, emissive: o.second, emissiveIntensity: 0.7, metalness: 0.4, roughness: 0.3, clearcoat: 1 })
    const hot = glow(o.accent, 1.5)
    const rungMat = new THREE.MeshStandardMaterial({ color: 0x39423f, metalness: 0.8, roughness: 0.35 })
    const geo = new THREE.BoxGeometry(0.17, 0.17, 0.17)
    const cubes: { m: THREE.Mesh; y: number; base: THREE.Material }[] = []
    for (let i = 0; i < N; i++) {
      const y = -H / 2 + (i / (N - 1)) * H
      const a = i * 0.52
      const pa = new THREE.Vector3(Math.cos(a) * R, y, Math.sin(a) * R)
      const pb = new THREE.Vector3(-Math.cos(a) * R, y, -Math.sin(a) * R)
      ;[pa, pb].forEach((p, k) => {
        const base = k ? lit2 : lit
        const m = new THREE.Mesh(geo, i % 3 === 0 ? base : dark)
        m.position.copy(p)
        m.rotation.y = -a
        root.add(m)
        cubes.push({ m, y, base: i % 3 === 0 ? base : dark })
      })
      root.add(rod(pa.clone().multiplyScalar(0.82).setY(y), pb.clone().multiplyScalar(0.82).setY(y), 0.018, rungMat, 6))
    }
    const spineA: THREE.Vector3[] = []
    const spineB: THREE.Vector3[] = []
    for (let i = 0; i <= 120; i++) {
      const y = -H / 2 + (i / 120) * H
      const a = ((y + H / 2) / H) * (N - 1) * 0.52
      spineA.push(new THREE.Vector3(Math.cos(a) * R, y, Math.sin(a) * R))
      spineB.push(new THREE.Vector3(-Math.cos(a) * R, y, -Math.sin(a) * R))
    }
    root.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(spineA), 160, 0.018, 6), glow(o.accent, 0.9)))
    root.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(spineB), 160, 0.018, 6), glow(o.second, 1)))
    return {
      root,
      tick(t) {
        const py = -H / 2 - 0.3 + ((t * 0.55) % 1) * (H + 0.6)
        for (const c of cubes) {
          const d = Math.abs(c.y - py)
          c.m.material = d < 0.08 ? hot : d < 0.2 ? (c.base === dark ? lit : c.base) : c.base
        }
        root.rotation.y = t * 0.3
      },
    }
  },
}

const vortex: ModelDef = {
  id: 'helix-vortex',
  family: 'helix',
  name: 'Vortex',
  line: 'The helix unwound into a funnel of light: green at the root, blue and pink as it widens.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const N = 2600
    const rand = rng(17)
    const seeds = Array.from({ length: N }, () => [rand(), rand() * Math.PI * 2, 0.6 + rand() * 0.8, rand() < 0.5 ? 0 : Math.PI, (rand() - 0.5) * 0.1])
    const pos = new Float32Array(N * 3)
    const col = new Float32Array(N * 3)
    const pts = points(pos, col, 0.055)
    pts.frustumCulled = false
    root.add(pts)
    const c = new THREE.Color()
    const core = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.04, 2.6, 12, 1, true), glow(o.accent, 0.7))
    root.add(core)
    const foot = halo(o.accent, 0.8, 0.5)
    foot.position.y = -1.3
    root.add(foot)
    return {
      root,
      tick(t) {
        for (let i = 0; i < N; i++) {
          const [h0, a0, sp, arm, jit] = seeds[i]
          const h = (h0 + t * 0.07 * sp) % 1
          const r = 0.06 + h * h * 1.15 + jit
          const a = arm + h * 9 + t * sp * 0.6 + a0 * 0.08
          pos.set([Math.cos(a) * r, -1.3 + h * 2.6, Math.sin(a) * r], i * 3)
          if (h < 0.5) c.copy(AURORA.green).lerp(AURORA.blue, h * 2)
          else c.copy(AURORA.blue).lerp(AURORA.pink, (h - 0.5) * 2)
          c.multiplyScalar(1.5 * (1 - h * 0.45))
          col.set([c.r, c.g, c.b], i * 3)
        }
        pts.geometry.attributes.position.needsUpdate = true
        pts.geometry.attributes.color.needsUpdate = true
        root.rotation.x = 0.12
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [ribbon, blocks, vortex]
