import * as THREE from 'three'
import { additive, glow, halo, hexShape, obsidian, points, rng, tag } from '../lib/kit'
import { AURORA, auroraMaterial } from '../lib/aurora'
import type { ModelDef } from './types'

const matte = (c = 0x151515) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55, metalness: 0.2 })

export const helix: ModelDef = {
  id: 'helix',
  faithful: true,
  family: 'helix',
  name: 'Momentum helix',
  line: 'The zenon.network hero: two loose strands twisting along an S through a haze of dust, a green and a blue body riding them.',
  from: 'Zenon',
  ref: 'refs/zenon-network/dna_000.png',
  build(o) {
    const root = new THREE.Group()
    const inner = new THREE.Group()
    root.add(inner)
    const path = new THREE.CatmullRomCurve3(
      [
        [-2.8, 0.4, 0], [-1.7, 0.7, 0.1], [-0.5, 0.15, 0], [0.5, -0.5, -0.1], [1.6, -0.25, 0], [2.7, 0.5, 0.1],
      ].map(([x, y, z]) => new THREE.Vector3(x, y, z)),
    )
    const S = 300
    const frames = path.computeFrenetFrames(S, false)
    const TW = Math.PI * 3.2
    const radius = (u: number) => 1.05 * (0.45 + 0.55 * Math.sin(Math.PI * u))
    const at = (u: number, phase: number) => {
      const i = Math.round(u * S)
      const a = u * TW + phase
      const r = radius(u)
      return path.getPointAt(u).addScaledVector(frames.normals[i], Math.cos(a) * r).addScaledVector(frames.binormals[i], Math.sin(a) * r)
    }
    const strand = (phase: number, color: (u: number) => THREE.Color) => {
      const pts = Array.from({ length: S + 1 }, (_, i) => at(i / S, phase))
      const curve = new THREE.CatmullRomCurve3(pts)
      const T = 500
      const RS = 6
      const geo = new THREE.TubeGeometry(curve, T, 0.011, RS)
      const col = new Float32Array(geo.attributes.position.count * 3)
      for (let i = 0; i <= T; i++) {
        const u = i / T
        const depth = 0.5 + 0.5 * Math.sin(u * TW + phase)
        const c = color(u).multiplyScalar(0.18 + 1.25 * depth * depth)
        for (let j = 0; j <= RS; j++) col.set([c.r, c.g, c.b], (i * (RS + 1) + j) * 3)
      }
      geo.setAttribute('color', new THREE.BufferAttribute(col, 3))
      inner.add(new THREE.Mesh(geo, tag(new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }))))
      return curve
    }
    const pink = new THREE.Color('#f91690')
    const ca = strand(0, () => o.accent.clone())
    const cb = strand(Math.PI, (u) => o.second.clone().lerp(pink, Math.max(0, Math.abs(u - 0.5) * 2 - 0.55) * 1.6))

    const rand = rng(12)
    const N = 16000
    const pos = new Float32Array(N * 3)
    const col = new Float32Array(N * 3)
    const c = new THREE.Color()
    const violet = new THREE.Color('#5a3df0')
    for (let i = 0; i < N; i++) {
      const rung = rand() < 0.45
      const u = rung ? Math.floor(rand() * 55) / 55 + rand() * 0.002 : rand()
      const a = at(u, 0)
      const b = at(u, Math.PI)
      const p = rung ? a.lerp(b, rand()) : a.lerp(b, 0.5).add(a.clone().sub(b).multiplyScalar((rand() - 0.5) * 1.1))
      p.add(new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).multiplyScalar(rung ? 0.04 : 0.22))
      pos.set([p.x, p.y, p.z], i * 3)
      const greenZone = Math.max(0, (u - 0.62) / 0.2) * Math.max(0, 1 - Math.abs(u - 0.78) / 0.16)
      if (rand() < 0.15 + greenZone * 0.8) c.copy(o.accent).multiplyScalar(0.35 + greenZone * 0.6 + rand() * 0.3)
      else c.copy(rand() < 0.6 ? o.second : violet).multiplyScalar(0.18 + rand() * 0.3)
      col.set([c.r, c.g, c.b], i * 3)
    }
    inner.add(points(pos, col, 0.022))

    const bodyA = new THREE.Mesh(new THREE.SphereGeometry(0.075, 24, 16), glow('#e9ffe9', 1.6))
    const bodyB = new THREE.Mesh(new THREE.SphereGeometry(0.07, 24, 16), glow('#eef0ff', 1.6))
    bodyA.add(halo(o.accent, 0.75, 0.95))
    bodyB.add(halo(o.second, 0.7, 0.95))
    inner.add(bodyA, bodyB)
    const cam = new THREE.Vector3(0, 0, 10)
    const hook = inner.children[0] as THREE.Mesh
    hook.onBeforeRender = (_r, _s, camera) => cam.setFromMatrixPosition(camera.matrixWorld)
    const local = new THREE.Vector3()
    return {
      root,
      tick(t, dt) {
        bodyA.position.copy(ca.getPointAt((0.47 + t * 0.02) % 1))
        bodyB.position.copy(cb.getPointAt((0.55 + t * 0.02) % 1))
        root.updateWorldMatrix(true, false)
        local.copy(cam)
        root.worldToLocal(local)
        const yaw = Math.atan2(local.x, local.z) + Math.sin(t * 0.25) * 0.3
        const k = dt ? 1 - Math.exp(-Math.min(dt, 0.1) * 2) : 1
        inner.rotation.y += (THREE.MathUtils.euclideanModulo(yaw - inner.rotation.y + Math.PI, Math.PI * 2) - Math.PI) * k
      },
    }
  },
}

function bandPlate(w: number, h: number) {
  const g = new THREE.Group()
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, w), matte(0x101010))
  g.add(body)
  const band = new THREE.Mesh(new THREE.BoxGeometry(w * 1.004, h * 0.32, w * 1.004), auroraMaterial('x', w * 1.6, 1.5))
  band.position.y = -h * 0.2
  g.add(band)
  return g
}

function glassBox(w: number, h: number, accent: THREE.Color) {
  const g = new THREE.Group()
  const glass = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, w),
    new THREE.MeshPhysicalMaterial({ color: accent, transparent: true, opacity: 0.16, roughness: 0.1, metalness: 0, depthWrite: false }),
  )
  g.add(glass)
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(w * 0.11, w * 0.11, h * 0.8, 16), glow(accent, 1.3))
  g.add(rod)
  return g
}

function plinth(accent: THREE.Color) {
  const g = new THREE.Group()
  const base = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.14, 0.9), matte())
  base.position.y = 0.07
  g.add(base)
  const box = glassBox(0.88, 0.6, accent)
  box.position.y = 0.44
  g.add(box)
  const top = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.12, 0.9), matte())
  top.position.y = 0.8
  g.add(top)
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.02, 6, 48), matte(0x222222))
  ring.rotation.x = Math.PI / 2
  ring.position.y = 0.87
  g.add(ring)
  const beam = new THREE.Mesh(new THREE.ConeGeometry(0.55, 1.6, 4, 1, true), additive(accent, 0.07))
  beam.position.y = 1.7
  beam.rotation.y = Math.PI / 4
  g.add(beam)
  return g
}

export const networkTower: ModelDef = {
  id: 'network-tower',
  faithful: true,
  family: 'network',
  name: 'Network tower',
  line: 'The zenon.network network art, rebuilt in 3D: a Pillar on its block, with a Sentinel, a Sentry and a plate on their plinths.',
  from: 'Zenon',
  ref: 'refs/zenon-network/network.png',
  build(o) {
    const root = new THREE.Group()
    const block = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.6, 1.6), matte(0x121212))
    block.position.y = 0.8
    root.add(block)
    const seam = tag(new THREE.LineBasicMaterial({ color: o.accent, toneMapped: false }))
    const topEdge = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(1.6, 0.001, 1.6)), seam)
    topEdge.position.y = 1.6
    root.add(topEdge)
    const well = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.5, 0.62), glow(o.accent, 0.6))
    well.position.y = 1.4
    root.add(well)

    const tower = new THREE.Group()
    tower.position.y = 1.6
    const plates: THREE.Object3D[] = []
    for (let i = 0; i < 3; i++) {
      const p = bandPlate(0.68, 0.16)
      p.position.y = 0.35 + i * 0.36
      tower.add(p)
      plates.push(p)
      const core = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.22, 0.46), matte(0x0c0c0c))
      core.position.y = 0.17 + i * 0.36
      tower.add(core)
    }
    const cap = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.3, 0.46), matte(0x0c0c0c))
    cap.position.y = 1.3
    tower.add(cap)
    const hats: THREE.Mesh[] = []
    for (let i = 0; i < 2; i++) {
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.04, 0.42), new THREE.MeshStandardMaterial({ color: '#9fb8a8', transparent: true, opacity: 0.55, roughness: 0.3 }))
      h.position.y = 1.56 + i * 0.13
      h.rotation.y = Math.PI / 4
      tower.add(h)
      hats.push(h)
    }
    root.add(tower)

    const left = plinth(o.accent)
    left.position.set(-1.25, 0, 0.55)
    const orb = new THREE.Mesh(new THREE.SphereGeometry(0.2, 32, 24), obsidian())
    orb.position.y = 1.08
    const eye = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.02, 8, 24), auroraMaterial('y', 0.2))
    eye.position.set(0, 1.08, 0.19)
    left.add(orb, eye)

    const right = plinth(o.accent)
    right.position.set(0.55, 0, -1.25)
    const cluster = new THREE.Group()
    for (const [x, y, z, s] of [[0, 0, 0, 0.12], [0.12, 0.06, 0.05, 0.1], [-0.1, 0.07, 0.06, 0.1], [0, 0.16, -0.04, 0.09]]) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(s, 24, 16), glow(o.accent, 1))
      m.position.set(x, y, z)
      cluster.add(m)
    }
    const purple = new THREE.Mesh(new THREE.SphereGeometry(0.1, 24, 16), auroraMaterial('x', 0.25))
    purple.position.set(0.02, 0.04, 0.12)
    cluster.add(purple)
    cluster.position.y = 1.0
    right.add(cluster)

    const front = plinth(o.accent)
    front.position.set(0.7, 0, 0.7)
    const plate = bandPlate(0.5, 0.1)
    plate.position.y = 1.05
    plate.rotation.y = Math.PI / 4
    front.add(plate)
    root.add(left, right, front)

    const lineMat = tag(new THREE.LineBasicMaterial({ color: '#d8ffe4', transparent: true, opacity: 0.7, toneMapped: false }))
    const link = (a: THREE.Vector3, b: THREE.Vector3) => root.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, b]), lineMat))
    link(new THREE.Vector3(-0.8, 0.45, 0.55), new THREE.Vector3(0, 0.45, 0.55))
    link(new THREE.Vector3(0.55, 0.45, -0.8), new THREE.Vector3(0.55, 0.45, 0))
    const floor = tag(new THREE.LineBasicMaterial({ color: '#5a5a5a', transparent: true, opacity: 0.8 }))
    const sq = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.PlaneGeometry(3.6, 3.6)), floor)
    sq.rotation.x = -Math.PI / 2
    root.add(sq)
    root.position.y = -1.3
    const wrap = new THREE.Group()
    wrap.add(root)
    return {
      root: wrap,
      tick(t) {
        wrap.rotation.y = Math.PI / 4 + Math.sin(t * 0.3) * 0.35
        plates.forEach((p, i) => (p.rotation.y = Math.sin(t * 0.8 + i) * 0.08))
        hats.forEach((h, i) => (h.position.y = 1.56 + i * 0.13 + Math.sin(t * 1.5 + i) * 0.03))
        cluster.rotation.y = t * 0.8
        orb.rotation.y = t * 0.5
        eye.position.set(Math.sin(t * 0.5) * 0.19, 1.08, Math.cos(t * 0.5) * 0.19)
        eye.lookAt(new THREE.Vector3(Math.sin(t * 0.5), 1.08, Math.cos(t * 0.5)).add(left.position))
      },
    }
  },
}

function znCoinFace(kind: number, accent: THREE.Color) {
  const c = document.createElement('canvas')
  c.width = c.height = 256
  const g = c.getContext('2d')!
  const grd = g.createLinearGradient(0, 0, 256, 256)
  if (kind === 0) {
    grd.addColorStop(0, '#3bda57')
    grd.addColorStop(0.5, '#446aef')
    grd.addColorStop(1, '#f91690')
  } else if (kind === 1) {
    grd.addColorStop(0, accent.getStyle())
    grd.addColorStop(1, '#0a7a2a')
  } else {
    grd.addColorStop(0, '#2a2a2a')
    grd.addColorStop(1, '#111')
  }
  g.fillStyle = grd
  g.fillRect(0, 0, 256, 256)
  g.save()
  g.translate(128, 128)
  g.scale(0.52, 0.52)
  g.translate(-110, -134)
  g.fillStyle = kind === 2 ? accent.getStyle() : '#ffffff'
  g.beginPath()
  const P = [[25, 0], [217, 0], [216, 30], [95, 98], [210, 100], [193, 268], [153, 268], [55, 180], [42, 268], [2, 268], [18, 102], [145, 35], [24, 35]]
  P.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)))
  g.closePath()
  g.moveTo(58, 135)
  g.lineTo(160, 217)
  g.lineTo(168, 135)
  g.closePath()
  g.fill('evenodd')
  g.restore()
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  return t
}

export const fund: ModelDef = {
  id: 'fund',
  faithful: true,
  family: 'accelerator',
  name: 'Accelerator fund',
  line: 'The zenon.network funding art: an open block pouring ZN coins up to the nodes around it.',
  from: 'Zenon',
  ref: 'refs/zenon-network/funding.png',
  build(o) {
    const root = new THREE.Group()
    const box = new THREE.Group()
    const W = 1.5
    const wallMat = matte(0x131313)
    for (const [x, z, ry] of [[0, W / 2, 0], [0, -W / 2, 0], [W / 2, 0, Math.PI / 2], [-W / 2, 0, Math.PI / 2]]) {
      const w = new THREE.Mesh(new THREE.BoxGeometry(W, W, 0.04), wallMat)
      w.position.set(x, W / 2, z)
      w.rotation.y = ry
      box.add(w)
    }
    const rim = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(W, 0.001, W)), tag(new THREE.LineBasicMaterial({ color: o.accent, toneMapped: false })))
    rim.position.y = W
    box.add(rim)
    const inner = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.05, W - 0.05), glow(o.accent, 0.5))
    inner.rotation.x = -Math.PI / 2
    inner.position.y = 0.3
    box.add(inner)
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(1.5, W * 0.7, 2.2, 4, 1, true), additive(o.accent, 0.06))
    beam.rotation.y = Math.PI / 4
    beam.position.y = W + 1.1
    box.add(beam)
    root.add(box)

    const rand = rng(88)
    const faces = [znCoinFace(0, o.accent), znCoinFace(1, o.accent), znCoinFace(2, o.accent)]
    const coins: { m: THREE.Mesh; off: number; x: number; z: number; sp: number }[] = []
    for (let i = 0; i < 12; i++) {
      const k = i % 3
      const r = 0.12 + rand() * 0.16
      const mat = new THREE.MeshStandardMaterial({ map: faces[k], roughness: 0.35, metalness: 0.3, emissiveMap: faces[k], emissive: 0xffffff, emissiveIntensity: k === 2 ? 0.25 : 0.5 })
      const edge = matte(0x0e0e0e)
      const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 0.04, 40), [edge, mat, mat])
      root.add(m)
      coins.push({ m, off: rand(), x: (rand() - 0.5) * 1.1, z: (rand() - 0.5) * 1.1, sp: 0.12 + rand() * 0.1 })
    }

    const nodeMat = matte(0x1c1c1c)
    const topMat = glow(o.accent, 0.9)
    const track = new THREE.Shape()
    const R = 2.0
    const rr = 0.4
    track.moveTo(-R + rr, -R)
    track.lineTo(R - rr, -R)
    track.quadraticCurveTo(R, -R, R, -R + rr)
    track.lineTo(R, R - rr)
    track.quadraticCurveTo(R, R, R - rr, R)
    track.lineTo(-R + rr, R)
    track.quadraticCurveTo(-R, R, -R, R - rr)
    track.lineTo(-R, -R + rr)
    track.quadraticCurveTo(-R, -R, -R + rr, -R)
    const lineMat = tag(new THREE.LineBasicMaterial({ color: '#4a4a4a' }))
    for (const s of [0.94, 1, 1.06]) {
      const l = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(track.getPoints(20).map((p) => new THREE.Vector3(p.x * s, 0, p.y * s))), lineMat)
      root.add(l)
    }
    const curve = new THREE.CurvePath<THREE.Vector2>()
    track.curves.forEach((cv) => curve.add(cv))
    const pulses: THREE.Mesh[] = []
    for (let i = 0; i < 8; i++) {
      const p = curve.getPointAt(i / 8 + 0.03)
      const n = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.3, 0.34), nodeMat)
      n.position.set(p.x, 0.15, p.y)
      const top = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.02, 0.28), topMat)
      top.position.y = 0.16
      n.add(top)
      root.add(n)
      const pm = new THREE.Mesh(new THREE.SphereGeometry(0.025, 8, 6), glow(o.accent, 2))
      root.add(pm)
      pulses.push(pm)
    }
    root.position.y = -0.9
    const wrap = new THREE.Group()
    wrap.add(root)
    return {
      root: wrap,
      tick(t) {
        wrap.rotation.y = Math.PI / 4 + t * 0.12
        for (const c of coins) {
          const u = (t * c.sp + c.off) % 1
          c.m.position.set(c.x * (1 + u), W * 0.6 + u * 2.4, c.z * (1 + u))
          c.m.rotation.set(Math.PI / 2 + Math.sin(t + c.off * 9) * 0.4, 0, t * 0.6 + c.off * 6)
          c.m.scale.setScalar(Math.min(1, u * 6) * Math.min(1, (1 - u) * 4))
        }
        pulses.forEach((p, i) => {
          const q = curve.getPointAt((t * 0.05 + i / 8) % 1)
          p.position.set(q.x, 0.01, q.y)
        })
      },
    }
  },
}

export const syriusMark: ModelDef = {
  id: 'syrius-mark',
  family: 'culture',
  name: 'Syrius mark',
  line: 'The Syrius S: a rounded hexagon dark green over dark blue, the S cut from two sharp faceted halves.',
  from: 'Zenon',
  ref: 'refs/zenon-network/wallet-bg.png',
  build() {
    const root = new THREE.Group()
    // Traced from the mark in wallet-bg.png, in units of the hexagon's radius.
    const R = 1
    const hw = 0.89
    const corner = 0.09
    const hex: [number, number][] = [[0, R], [hw, R / 2], [hw, -R / 2], [0, -R], [-hw, -R / 2], [-hw, R / 2]]
    const plate = new THREE.Shape()
    hex.forEach((p, i) => {
      const prev = hex[(i + hex.length - 1) % hex.length]
      const next = hex[(i + 1) % hex.length]
      const toward = (q: [number, number], k: number) => [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k] as const
      const a = toward(prev, corner)
      const b = toward(next, corner)
      if (i === 0) plate.moveTo(a[0], a[1])
      else plate.lineTo(a[0], a[1])
      plate.quadraticCurveTo(p[0], p[1], b[0], b[1])
    })
    plate.closePath()
    const plateGeo = new THREE.ExtrudeGeometry(plate, { depth: 0.16, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.02, bevelSegments: 4, curveSegments: 16 })
    plateGeo.translate(0, 0, -0.16)
    const lin = (r: number, g: number, b: number) => new THREE.Color().setRGB(r, g, b)
    // The plate fades from green at the top through black at the waist to blue,
    // as in the original; colours are linear values picked for the ACES pass.
    const fade = (top: THREE.Color, bottom: THREE.Color, key: string, flat = false) => {
      const m = new THREE.MeshStandardMaterial({ color: 0x000000, roughness: 0.55, metalness: 0.1, flatShading: flat, envMapIntensity: 0.3 })
      m.onBeforeCompile = (sh) => {
        sh.uniforms.uTop = { value: top }
        sh.uniforms.uBot = { value: bottom }
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying float vY;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvY = position.y;')
        sh.fragmentShader = sh.fragmentShader
          .replace('#include <common>', '#include <common>\nuniform vec3 uTop;\nuniform vec3 uBot;\nvarying float vY;')
          .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += (vY > 0.0 ? uTop : uBot) * smoothstep(0.02, 0.42, abs(vY));')
      }
      m.customProgramCacheKey = () => key
      return m
    }
    const plateMat = fade(lin(0.004, 0.07, 0.006), lin(0.004, 0.018, 0.08), 'syrius-plate')
    root.add(new THREE.Mesh(plateGeo, plateMat))

    // The S: two halves, each a low faceted solid whose spine runs down the
    // middle, so the facets catch the light as in the drawn mark.
    const top: [number, number][] = [[0, 0.89], [0.48, 0.61], [0, 0.335], [0, 0.015], [-0.487, 0.29], [-0.487, 0.62]]
    const RIDGE = 0.13
    const LOW = 0.03
    const facets = (pts: [number, number][], tris: [number, number, number, THREE.Color][]) => {
      const pos: number[] = []
      const col: number[] = []
      const h = (i: number) => (pts[i][0] === 0 ? RIDGE : LOW)
      for (const [a, b, c, k] of tris) {
        for (const i of [a, b, c]) {
          pos.push(pts[i][0], pts[i][1], h(i))
          col.push(k.r, k.g, k.b)
        }
      }
      const outline = pts.map((p, i) => i)
      for (let i = 0; i < outline.length; i++) {
        const p = pts[i]
        const q = pts[(i + 1) % pts.length]
        if (p[0] === 0 && q[0] === 0) continue
        const kk = lin(0.002, 0.004, 0.003)
        pos.push(p[0], p[1], h(i), q[0], q[1], 0, p[0], p[1], 0)
        pos.push(p[0], p[1], h(i), q[0], q[1], h((i + 1) % pts.length), q[0], q[1], 0)
        for (let k = 0; k < 6; k++) col.push(kk.r, kk.g, kk.b)
      }
      const g = new THREE.BufferGeometry()
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
      g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3))
      g.computeVertexNormals()
      return g
    }
    const green = [lin(0.0, 0.5, 0.02), lin(0.0, 0.34, 0.012), lin(0.0, 0.2, 0.006)]
    const blue = [lin(0.004, 0.13, 0.62), lin(0.002, 0.07, 0.42), lin(0.002, 0.045, 0.26)]
    const halfGeo = (c: THREE.Color[]) =>
      facets(top, [
        [0, 2, 1, c[0]],
        [0, 5, 4, c[1]],
        [0, 4, 3, c[2]],
      ])
    const sMat = new THREE.MeshStandardMaterial({ vertexColors: true, color: 0x000000, roughness: 0.4, metalness: 0.1, flatShading: true, side: THREE.DoubleSide })
    sMat.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying float vY;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvY = (modelMatrix * vec4(position, 1.0)).y - (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).y;')
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying float vY;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
#ifdef USE_COLOR
totalEmissiveRadiance += vColor.rgb * smoothstep(0.0, 0.3, abs(vY));
#endif`)
    }
    sMat.customProgramCacheKey = () => 'syrius-s'
    const upper = new THREE.Mesh(halfGeo(green), sMat)
    const lower = new THREE.Mesh(halfGeo(blue), sMat)
    lower.rotation.z = Math.PI
    upper.position.z = lower.position.z = 0.012
    const s = new THREE.Group()
    s.add(upper, lower)
    root.add(s)
    const wrap = new THREE.Group()
    wrap.add(root)
    return {
      root: wrap,
      tick(t) {
        wrap.rotation.y = Math.sin(t * 0.6) * 0.45
        wrap.rotation.x = Math.sin(t * 0.37) * 0.08
        const lift = 0.04 + Math.sin(t * 1.2) * 0.025
        upper.position.set(0, Math.max(0, Math.sin(t * 1.2)) * 0.02, lift)
        lower.position.set(0, -Math.max(0, Math.sin(t * 1.2)) * 0.02, lift)
      },
    }
  },
}
