import * as THREE from 'three'
import { glow, gunmetal, halo, obsidian, rng } from '../../lib/kit'
import type { ModelDef } from '../types'

const eye: ModelDef = {
  id: 'sentinel-eye',
  family: 'sentinel',
  name: 'Watcher',
  line: 'An eye in three gimbal rings that never stops looking around.',
  from: 'New',
  ref: 'refs/culture/znn-eye.jpg',
  build(o) {
    const root = new THREE.Group()
    const ball = new THREE.Group()
    const sclera = new THREE.Mesh(new THREE.SphereGeometry(0.62, 64, 48), obsidian({ color: 0x0a0d0d }))
    ball.add(sclera)
    const irisMat = glow(o.accent, 1.2)
    for (let i = 0; i < 4; i++) {
      const r = new THREE.Mesh(new THREE.TorusGeometry(0.16 + i * 0.06, 0.008 + (i === 0 ? 0.01 : 0), 6, 64), i % 2 ? glow(o.second, 1) : irisMat)
      r.position.z = 0.6 - i * 0.012
      ball.add(r)
    }
    const pupil = new THREE.Mesh(new THREE.CircleGeometry(0.11, 32), glow('#ffffff', 1.4))
    pupil.position.z = 0.615
    ball.add(pupil)
    const ph = halo(o.accent, 0.8, 0.6)
    ph.position.z = 0.65
    ball.add(ph)
    root.add(ball)
    const ringMat = gunmetal({ color: 0x2b3332 })
    const rings: THREE.Mesh[] = []
    for (let i = 0; i < 3; i++) {
      const r = new THREE.Mesh(new THREE.TorusGeometry(0.85 + i * 0.17, 0.025, 10, 96), ringMat)
      const notch = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 0.06), glow(o.accent, 1.2))
      notch.position.x = 0.85 + i * 0.17
      r.add(notch)
      root.add(r)
      rings.push(r)
    }
    return {
      root,
      tick(t) {
        rings[0].rotation.set(t * 0.7, 0, 0)
        rings[1].rotation.set(0, t * 0.5, 0.5)
        rings[2].rotation.set(t * 0.3, 0, t * 0.4)
        const look = new THREE.Vector3(Math.sin(t * 0.7) * 1.5, Math.sin(t * 1.1) * 0.6, 3)
        ball.lookAt(look)
        pupil.scale.setScalar(0.8 + Math.sin(t * 2.3) * 0.25)
      },
    }
  },
}

const petals: ModelDef = {
  id: 'sentinel-bloom',
  family: 'sentinel',
  name: 'Bloom',
  line: 'An icosahedral shell whose faces lift away like petals to show the core.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const ico = new THREE.IcosahedronGeometry(1, 0)
    const p = ico.attributes.position
    const shell = obsidian({ color: 0x0b0e0e, side: THREE.DoubleSide })
    const faces: { m: THREE.Mesh; n: THREE.Vector3; k: number; ax: THREE.Vector3 }[] = []
    const rand = rng(3)
    for (let f = 0; f < p.count / 3; f++) {
      const a = new THREE.Vector3().fromBufferAttribute(p, f * 3)
      const b = new THREE.Vector3().fromBufferAttribute(p, f * 3 + 1)
      const c = new THREE.Vector3().fromBufferAttribute(p, f * 3 + 2)
      const cen = a.clone().add(b).add(c).divideScalar(3)
      const g = new THREE.BufferGeometry().setFromPoints([a, b, c].map((v) => v.clone().sub(cen).multiplyScalar(0.94)))
      g.computeVertexNormals()
      const m = new THREE.Mesh(g, shell)
      m.position.copy(cen)
      const edge = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([a, b, c].map((v) => v.clone().sub(cen).multiplyScalar(0.94))), glow(o.accent, 0.8))
      m.add(edge)
      root.add(m)
      const n = cen.clone().normalize()
      const ax = new THREE.Vector3().crossVectors(n, Math.abs(n.y) > 0.9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0)).normalize()
      faces.push({ m, n, k: rand(), ax })
    }
    const coreMat = glow(o.accent, 1.3)
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.32, 1), coreMat)
    root.add(core, halo(o.accent, 2, 0.45))
    return {
      root,
      tick(t) {
        for (const f of faces) {
          const open = Math.max(0, Math.sin(t * 0.8 + f.k * 1.5)) ** 2
          f.m.position.copy(f.n).multiplyScalar(0.8 + open * 0.5)
          f.m.quaternion.setFromAxisAngle(f.ax, open * 0.6)
        }
        core.rotation.y = t
        coreMat.color.copy(o.accent).multiplyScalar(1.1 + Math.sin(t * 2) * 0.3)
        root.rotation.y = t * 0.15
      },
    }
  },
}

const tiles: ModelDef = {
  id: 'sentinel-tiles',
  family: 'sentinel',
  name: 'Tiled orb',
  line: 'An orb paved in hex tiles that rise and settle like breathing.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const N = 240
    const tile = new THREE.CylinderGeometry(0.115, 0.115, 0.05, 6)
    tile.rotateX(Math.PI / 2)
    const inst = new THREE.InstancedMesh(tile, obsidian({ color: 0x101414 }), N)
    const dirs: THREE.Vector3[] = []
    for (let i = 0; i < N; i++) {
      const y = 1 - ((i + 0.5) / N) * 2
      const r = Math.sqrt(1 - y * y)
      const a = i * 2.39996
      dirs.push(new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r))
    }
    root.add(inst)
    const inner = new THREE.Mesh(new THREE.SphereGeometry(0.9, 48, 32), glow(o.accent, 0.55))
    root.add(inner)
    const arcs = new THREE.Group()
    for (const [s, len] of [[0.2, 1.0], [1.6, 0.9], [2.9, 1.2], [4.5, 1.1]]) {
      const m = new THREE.Mesh(new THREE.TorusGeometry(1.35, 0.018, 6, 64, len), glow(o.second, 1))
      m.rotation.z = s
      arcs.add(m)
    }
    arcs.rotation.x = 1.2
    root.add(arcs)
    const m4 = new THREE.Matrix4()
    const q = new THREE.Quaternion()
    const z = new THREE.Vector3(0, 0, 1)
    const one = new THREE.Vector3(1, 1, 1)
    return {
      root,
      tick(t) {
        for (let i = 0; i < N; i++) {
          const d = dirs[i]
          const w = Math.max(0, Math.sin(d.y * 4 + d.x * 2 - t * 1.6)) ** 3
          q.setFromUnitVectors(z, d)
          m4.compose(d.clone().multiplyScalar(1 + w * 0.18), q, one)
          inst.setMatrixAt(i, m4)
        }
        inst.instanceMatrix.needsUpdate = true
        arcs.rotation.z = -t * 0.4
        root.rotation.y = t * 0.1
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [eye, petals, tiles]
