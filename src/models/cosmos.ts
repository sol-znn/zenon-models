import * as THREE from 'three'
import { C, NOISE_GLSL, additive, glow, gunmetal, halo, hexShape, obsidian, points, rng, tag } from '../lib/kit'
import type { ModelDef } from './types'

export const spiral: ModelDef = {
  id: 'spiral',
  family: 'cosmos',
  name: 'Spiral',
  line: 'A two-armed galaxy of momentum, green at the core and blue at the edge.',
  from: 'New',
  build(o) {
    const rand = rng(7)
    const N = 22000
    const pos = new Float32Array(N * 3)
    const col = new Float32Array(N * 3)
    const c = new THREE.Color()
    for (let i = 0; i < N; i++) {
      const arm = i % 2
      const r = Math.pow(rand(), 1.6) * 2.4
      const a = arm * Math.PI + r * 2.3 + (rand() - 0.5) * (0.5 + 0.35 / (r + 0.2))
      const spread = (rand() - 0.5) * 0.12 * (1 + r)
      pos.set([Math.cos(a) * r + spread, (rand() - 0.5) * 0.18 * Math.exp(-r), Math.sin(a) * r + spread], i * 3)
      c.copy(o.accent).lerp(o.second, Math.min(1, r / 2)).lerp(new THREE.Color('#ffffff'), r < 0.25 ? 0.6 : rand() * 0.15)
      col.set([c.r, c.g, c.b], i * 3)
    }
    const root = new THREE.Group()
    const p = points(pos, col, 0.03)
    root.add(p)
    root.add(halo(o.accent.clone().lerp(new THREE.Color('#ffffff'), 0.4), 1.2, 0.8))
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.08, 16, 12), glow('#ffffff', 1.5))
    root.add(core)
    root.rotation.x = 0.95
    return {
      root,
      tick(t) {
        p.rotation.y = -t * 0.12
      },
    }
  },
}

export const quasar: ModelDef = {
  id: 'quasar',
  family: 'qsr',
  name: 'Quasar',
  line: 'QSR as the thing it is named for: a disk, a core, and two jets.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const blue = o.accent.equals(C.green) ? C.cyan.clone() : o.accent.clone()
    const time = { value: 0 }
    const disk = new THREE.Mesh(
      new THREE.RingGeometry(0.35, 2.1, 128, 4),
      tag(
        new THREE.ShaderMaterial({
          uniforms: { t: time, c1: { value: new THREE.Color('#ffffff') }, c2: { value: blue }, c3: { value: o.second } },
          vertexShader: 'varying vec2 vp; void main(){ vp = position.xy; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }',
          fragmentShader: `uniform float t; uniform vec3 c1; uniform vec3 c2; uniform vec3 c3; varying vec2 vp; ${NOISE_GLSL}
            void main(){ float r = length(vp); float a = atan(vp.y, vp.x);
              float swirl = zfbm(vec3(a*2.0 + r*3.0 - t*0.9/r, r*4.0, t*0.1));
              float fall = smoothstep(2.1, 0.4, r) * smoothstep(0.33, 0.5, r);
              vec3 col = mix(c1, mix(c2, c3, smoothstep(0.8, 2.0, r)), smoothstep(0.35, 1.0, r));
              gl_FragColor = vec4(col * fall * (0.35 + swirl*1.6), 1.0); }`,
          transparent: true,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          side: THREE.DoubleSide,
          toneMapped: false,
        }),
      ),
    )
    disk.rotation.x = -Math.PI / 2
    root.add(disk)
    root.add(new THREE.Mesh(new THREE.SphereGeometry(0.3, 48, 32), new THREE.MeshBasicMaterial({ color: 0x000000 })))
    root.add(halo(blue.clone().lerp(new THREE.Color('#ffffff'), 0.5), 1.6, 0.9))
    const jets: THREE.Mesh[] = []
    for (const s of [1, -1]) {
      const j = new THREE.Mesh(new THREE.ConeGeometry(0.16, 2.6, 24, 1, true), additive(blue, 0.28))
      j.position.y = s * 1.45
      j.rotation.x = s > 0 ? Math.PI : 0
      root.add(j)
      jets.push(j)
      const inner = new THREE.Mesh(new THREE.ConeGeometry(0.05, 2.4, 12, 1, true), additive('#ffffff', 0.5))
      inner.position.copy(j.position)
      inner.rotation.copy(j.rotation)
      root.add(inner)
    }
    root.rotation.z = 0.3
    return {
      root,
      tick(t) {
        time.value = t
        jets.forEach((j, i) => ((j.material as THREE.MeshBasicMaterial).opacity = 0.22 + Math.sin(t * 5 + i) * 0.06))
        root.rotation.y = t * 0.1
      },
    }
  },
}

export const accelerator: ModelDef = {
  id: 'accelerator',
  family: 'accelerator',
  name: 'Accelerator-Z',
  line: 'A ring of magnets with a beam of momentum racing inside it.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const R = 1.5
    const ring = new THREE.Mesh(new THREE.TorusGeometry(R, 0.09, 24, 180), new THREE.MeshPhysicalMaterial({ color: 0x9fb8ad, metalness: 0, roughness: 0.05, transmission: 0.9, thickness: 0.2, transparent: true }))
    ring.rotation.x = Math.PI / 2
    root.add(ring)
    const mag = obsidian({ color: 0x141a19 })
    const band = glow(o.accent, 1)
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * Math.PI * 2
      const m = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.26, 0.16), mag)
      m.position.set(Math.cos(a) * R, 0, Math.sin(a) * R)
      m.rotation.y = -a
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.245, 0.03, 0.165), band)
      m.add(b)
      root.add(m)
    }
    const N = 1600
    const pos = new Float32Array(N * 3)
    const col = new Float32Array(N * 3)
    const seeds = new Float32Array(N)
    const rand = rng(5)
    const c = new THREE.Color()
    for (let i = 0; i < N; i++) {
      seeds[i] = rand()
      c.copy(o.accent).lerp(new THREE.Color('#ffffff'), rand() * 0.6)
      col.set([c.r, c.g, c.b], i * 3)
    }
    const beam = points(pos, col, 0.035)
    root.add(beam)
    const hub = new THREE.Mesh(new THREE.ExtrudeGeometry(hexShape(0.3, Math.PI / 6), { depth: 0.08, bevelEnabled: false }), gunmetal())
    hub.geometry.center()
    hub.rotation.x = -Math.PI / 2
    root.add(hub)
    const spokeMat = additive(o.accent, 0.18)
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + Math.PI / 6
      const s = new THREE.Mesh(new THREE.BoxGeometry(R - 0.35, 0.01, 0.01), spokeMat)
      s.position.set(Math.cos(a) * (R / 2 + 0.15), 0, Math.sin(a) * (R / 2 + 0.15))
      s.rotation.y = -a
      root.add(s)
    }
    root.rotation.x = 0.5
    return {
      root,
      tick(t) {
        const p = beam.geometry.attributes.position as THREE.BufferAttribute
        for (let i = 0; i < N; i++) {
          const s = seeds[i]
          const a = (s * Math.PI * 2 + t * (2.2 + s * 0.4)) % (Math.PI * 2)
          const cluster = Math.pow(Math.max(0, Math.cos(a * 3 - t * 2)), 6)
          const rr = R + Math.sin(s * 91) * 0.03 * (1 - cluster)
          p.setXYZ(i, Math.cos(a) * rr, Math.cos(s * 57) * 0.03, Math.sin(a) * rr)
        }
        p.needsUpdate = true
        root.rotation.y = t * 0.15
      },
    }
  },
}
