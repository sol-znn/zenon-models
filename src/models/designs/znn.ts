import * as THREE from 'three'
import { dotTexture, glow, halo, rng } from '../../lib/kit'
import { smooth } from '../../lib/forms'
import { assemblyClock, clipsDuration, glb, player } from '../../lib/glb'
import type { ModelDef } from '../types'

const sweepUniforms = () => ({ uSweep: { value: 9 }, uC: { value: new THREE.Vector3() }, uCol: { value: new THREE.Color(0xd8ffc8).multiplyScalar(0.9) } })

function swept<T extends THREE.MeshStandardMaterial>(m: T, u: ReturnType<typeof sweepUniforms>, gradient = false): T {
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = 'varying vec3 vSw;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvSw = (modelMatrix * vec4(transformed, 1.0)).xyz;')
    let frag = sh.fragmentShader
    if (gradient)
      frag = frag.replace(
        '#include <color_fragment>',
        '#include <color_fragment>\ndiffuseColor.rgb *= mix(vec3(0.071, 0.694, 0.020), vec3(0.159, 0.896, 0.074), clamp((vSw.y - uC.y + 1.0) * 0.5, 0.0, 1.0));',
      )
    sh.fragmentShader =
      'uniform float uSweep;\nuniform vec3 uC;\nuniform vec3 uCol;\nvarying vec3 vSw;\n' +
      frag.replace(
        '#include <emissivemap_fragment>',
        '#include <emissivemap_fragment>\nfloat sw = (vSw.x - uC.x) * 0.55 + (vSw.y - uC.y);\ntotalEmissiveRadiance += uCol * exp(-pow((sw - uSweep) / 0.05, 2.0));',
      )
  }
  m.customProgramCacheKey = () => (gradient ? 'znn-sweep-g' : 'znn-sweep')
  return m
}

function remap(root: THREE.Object3D, byName: Record<string, THREE.Material>) {
  const swap = (src: THREE.Material) => byName[src.name] ?? src
  root.traverse((n) => {
    const m = n as THREE.Mesh
    if (m.isMesh) m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
  })
}

const logo: ModelDef = {
  id: 'znn-logo',
  family: 'znn',
  faithful: true,
  name: 'ZN logo',
  line: 'The zenon.network mark, modelled in Blender: six strokes fly in and lock, then light runs across the face.',
  from: 'Zenon',
  ref: 'refs/zenon-network/logo.svg',
  build(o) {
    const g = glb('models/znn-logo.glb')
    const model = g.scene.clone(true)
    const u = sweepUniforms()
    const plate = swept(new THREE.MeshPhysicalMaterial({ metalness: 0.1, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.05, envMapIntensity: 0.55, emissive: 0x2a7a16, emissiveIntensity: 0.55 }), u, true)
    const body = new THREE.MeshPhysicalMaterial({ color: 0x2a7a1a, metalness: 0.7, roughness: 0.28, clearcoat: 0.7, clearcoatRoughness: 0.2 })
    remap(model, {
      M_Plate: plate,
      M_Body: body,
      M_Line: glow(0x6ff34d, 1.25),
      M_Groove: new THREE.MeshStandardMaterial({ color: 0x0b2108, metalness: 0.5, roughness: 0.55 }),
      M_Back: new THREE.MeshPhysicalMaterial({ color: 0x141c16, metalness: 0.8, roughness: 0.4, clearcoat: 0.3 }),
      M_Cut: glow(o.accent, 1.3),
    })
    const wrap = new THREE.Group()
    wrap.add(model)
    const h = halo(new THREE.Color(0x6ff34d), 3.4, 0.2)
    h.position.z = -0.45
    wrap.add(h)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        let s = 9
        if (settled > 0) {
          const ph = (t % 3.6) / 1.4
          if (ph < 1) s = -1.8 + 3.6 * ph
        } else if (f > 62) s = -1.8 + 3.6 * Math.min(1, (f - 62) / 30)
        u.uSweep.value = s
        wrap.updateWorldMatrix(true, false)
        u.uC.value.setFromMatrixPosition(wrap.matrixWorld)
        h.material.opacity = 0.2 * smooth((f - 50) / 30)
        wrap.rotation.y = -0.3 + Math.sin(t * 0.5) * 0.45 * settled
        wrap.position.y = Math.sin(t * 0.9) * 0.03 * settled
      },
    }
  },
}

function brushed() {
  const c = document.createElement('canvas')
  c.width = c.height = 512
  const g = c.getContext('2d')!
  g.fillStyle = '#7a7a7a'
  g.fillRect(0, 0, 512, 512)
  const r = rng(5)
  for (let i = 0; i < 2600; i++) {
    const v = 90 + Math.floor(r() * 90)
    g.strokeStyle = `rgba(${v},${v},${v},0.35)`
    g.lineWidth = 0.5 + r() * 1.2
    const y = r() * 512
    const x = r() * 512
    g.beginPath()
    g.moveTo(x - 200, y)
    g.lineTo(x + 200, y + (r() - 0.5) * 2)
    g.stroke()
  }
  const t = new THREE.CanvasTexture(c)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.repeat.set(1.5, 1.5)
  return t
}

const hash = (x: number) => {
  const s = Math.sin(x * 127.1 + 311.7) * 43758.5453
  return s - Math.floor(s)
}

const neon: ModelDef = {
  id: 'znn-neon',
  family: 'znn',
  name: 'Neon',
  line: 'A shop-bent neon sign of the ZN: seven glass tubes on a brushed board, lighting one after another.',
  from: 'New',
  build(o) {
    const g = glb('models/znn-neon.glb')
    const model = g.scene.clone(true)
    remap(model, {
      M_Board: new THREE.MeshPhysicalMaterial({ color: 0x151a19, metalness: 0.85, roughness: 0.42, roughnessMap: brushed(), anisotropy: 0.6, clearcoat: 0.15 }),
      M_Frame: new THREE.MeshPhysicalMaterial({ color: 0x23292a, metalness: 0.9, roughness: 0.24, clearcoat: 0.5 }),
      M_Chrome: new THREE.MeshStandardMaterial({ color: 0xd2d6d6, metalness: 1, roughness: 0.14 }),
      M_Rubber: new THREE.MeshStandardMaterial({ color: 0x070808, metalness: 0, roughness: 0.62 }),
      M_Paint: new THREE.MeshPhysicalMaterial({ color: 0x050505, roughness: 0.4, clearcoat: 1, clearcoatRoughness: 0.08 }),
      M_Dark: new THREE.MeshStandardMaterial({ color: 0x020202, roughness: 0.6 }),
      M_Box: new THREE.MeshStandardMaterial({ color: 0x1b1f1f, metalness: 0.7, roughness: 0.45 }),
      M_Led: glow(o.accent, 1.6),
    })
    const order = [0, 5, 4, 1, 6, 2, 3]
    const tubes = order.map((_, j) => ({
      core: glow(0x1a2620, 1),
      glass: new THREE.MeshPhysicalMaterial({ color: 0xdfeee6, transparent: true, opacity: 0.3, roughness: 0.04, clearcoat: 1, emissive: o.accent, emissiveIntensity: 0, depthWrite: false }),
      at: 72 + j * 16,
    }))
    const piece = (n: THREE.Object3D) => {
      for (let p: THREE.Object3D | null = n; p; p = p.parent) {
        const m = /^(Tube|Core)_(\d)/.exec(p.name)
        if (m) return { kind: m[1], i: Number(m[2]) }
      }
      return null
    }
    model.traverse((n) => {
      const m = n as THREE.Mesh
      if (!m.isMesh) return
      const p = piece(m)
      if (!p) return
      const tb = tubes[order.indexOf(p.i)]
      if (p.kind === 'Core') m.material = tb.core
      else {
        const swap = (x: THREE.Material) => (x.name === 'M_Glass' ? tb.glass : x)
        m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
        m.renderOrder = 2
      }
    })
    const wrap = new THREE.Group()
    wrap.add(model)
    const h = halo(o.accent, 3.6, 0)
    h.position.z = -0.1
    wrap.add(h)
    const spill = new THREE.PointLight(o.accent, 0, 3.2, 1.6)
    spill.position.set(0, 0, 0.3)
    wrap.add(spill)
    const off = new THREE.Color(0x1a2620)
    const lit = o.accent.clone().multiplyScalar(1.3)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations), undefined, 1.6)
    let last = 0
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        const back = time < last
        last = time
        let sum = 0
        tubes.forEach((tb, j) => {
          const u = f - tb.at
          let b = u < 0 || back ? 0 : u < 14 ? (hash(Math.floor(u * 0.8) + j * 13) > 0.42 ? 1 : 0.08) * smooth(u / 3) : 1
          if (settled > 0 && j === 4 && t % 7.3 < 0.4) b = Math.sin(t * 90) > 0 ? 1 : 0.2
          b *= 1 - 0.025 * Math.sin(t * 60 + j)
          tb.core.color.copy(off).lerp(lit, b)
          tb.glass.emissiveIntensity = 0.35 * b
          tb.glass.opacity = 0.26 + 0.12 * b
          sum += b
        })
        const avg = sum / tubes.length
        h.material.opacity = 0.28 * avg
        spill.intensity = 2.2 * avg
        wrap.rotation.y = -0.28 + Math.sin(t * 0.4) * 0.28 * settled
      },
    }
  },
}


// Light from the pane behind the cut, in the model's own frame (the slab and
// the light box only ever move along one axis each). The pane carries the
// logo.svg gradient, #6ff34d at the top to #4bd926 at half strength at the
// foot, and switches on from the bottom up; the cut's walls pick up its
// spill towards the back.
const MONO = { D: 0.46, top: 1, foot: -1 }

function lightUniforms() {
  return { uOn: { value: -2 }, uT: { value: 0 }, uPulse: { value: 0 } }
}

function paneLit(src: THREE.MeshPhysicalMaterial, u: ReturnType<typeof lightUniforms>) {
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vL;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = position;')
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uOn;
uniform float uT;
uniform float uPulse;
varying vec3 vL;
float ph(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float k = clamp((vL.y + 1.0) * 0.5, 0.0, 1.0);
vec3 top = vec3(0.159, 0.896, 0.074);
vec3 foot = vec3(0.071, 0.694, 0.020) * 0.5;
vec3 c = mix(foot, top, k);
float frost = 1.0 + 0.06 * (ph(floor(vL.xy * 260.0)) - 0.5);
float on = smoothstep(uOn, uOn - 0.25, vL.y);
float scan = uPulse * 0.35 * exp(-pow((vL.y - (mod(uT * 0.55, 3.6) - 1.6)) / 0.18, 2.0));
totalEmissiveRadiance = c * frost * on * (1.0 + scan) + vec3(0.25, 1.0, 0.2) * exp(-pow((vL.y - uOn) / 0.04, 2.0)) * step(-1.2, uOn) * step(uOn, 1.3) * 0.45;`)
  }
  m.customProgramCacheKey = () => 'znn-mono-pane'
  return m
}

function wallLit(src: THREE.MeshPhysicalMaterial, u: ReturnType<typeof lightUniforms>) {
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vL;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = position;')
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uOn;\nvarying vec3 vL;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float back = clamp((-vL.z + ${(MONO.D / 2).toFixed(3)}) / ${MONO.D.toFixed(3)}, 0.0, 1.0);
float on = smoothstep(uOn, uOn - 0.25, vL.y);
totalEmissiveRadiance += vec3(0.05, 0.42, 0.03) * pow(back, 3.0) * on;`)
  }
  m.customProgramCacheKey = () => 'znn-mono-wall'
  return m
}

// Polished black stone: a faint cloud in the colour and the polish, in object
// space so it needs no UVs.
function stone(src: THREE.MeshPhysicalMaterial, key: string, scale: number) {
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vO;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvO = position;')
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vO;
float sh3(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float sn(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(sh3(i), sh3(i + vec3(1, 0, 0)), f.x), mix(sh3(i + vec3(0, 1, 0)), sh3(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(sh3(i + vec3(0, 0, 1)), sh3(i + vec3(1, 0, 1)), f.x), mix(sh3(i + vec3(0, 1, 1)), sh3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float cloud(vec3 p) { return 0.5 * sn(p) + 0.3 * sn(p * 2.1 + 3.0) + 0.2 * sn(p * 4.3 + 7.0); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
float cl = cloud(vO * ${scale.toFixed(2)});
diffuseColor.rgb *= 0.8 + 0.4 * cl;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor * (0.75 + 0.5 * cloud(vO * ${(scale * 3).toFixed(2)} + 11.0)), 0.04, 1.0);`)
  }
  m.customProgramCacheKey = () => key
  return m
}

const monolith: ModelDef = {
  id: 'znn-monolith',
  family: 'znn',
  name: 'Monolith',
  toneMapped: false,
  line: 'A polished black slab with the ZN cut clean through it, lit from behind on a stepped plinth.',
  from: 'New',
  build() {
    const g = glb('models/znn-monolith.glb')
    const model = g.scene.clone(true)
    const u = lightUniforms()
    const strip = new THREE.MeshBasicMaterial({ color: 0x000000, toneMapped: false })
    const stripOn = new THREE.Color(0x3fd41f).multiplyScalar(0.75)
    remap(model, {
      M_Stone: stone(new THREE.MeshPhysicalMaterial({ color: 0x050606, metalness: 0.1, roughness: 0.3, specularIntensity: 0.4, clearcoat: 0.35, clearcoatRoughness: 0.06, envMapIntensity: 0.18 }), 'znn-mono-stone', 2.2),
      M_CutWall: wallLit(new THREE.MeshPhysicalMaterial({ color: 0x0b0d0d, metalness: 0.2, roughness: 0.2, clearcoat: 1, clearcoatRoughness: 0.05, envMapIntensity: 0.5 }), u),
      M_Glass: paneLit(new THREE.MeshPhysicalMaterial({ color: 0x050805, roughness: 0.5, specularIntensity: 0.2, envMapIntensity: 0.1 }), u),
      M_Box: new THREE.MeshStandardMaterial({ color: 0x14181a, metalness: 0.85, roughness: 0.38 }),
      M_Plinth: stone(new THREE.MeshPhysicalMaterial({ color: 0x0c0f10, metalness: 0.1, roughness: 0.55, clearcoat: 0.3, clearcoatRoughness: 0.3, envMapIntensity: 0.5 }), 'znn-mono-plinth', 5),
      M_Strip: strip,
      M_Steel: new THREE.MeshStandardMaterial({ color: 0x9aa0a0, metalness: 1, roughness: 0.25 }),
    })
    const wrap = new THREE.Group()
    wrap.add(model)
    // A disc fixed behind the slab rather than a sprite: a sprite turns to the
    // camera and cuts through the slab when it is seen at an angle.
    const back = new THREE.Mesh(
      new THREE.PlaneGeometry(4.4, 4.4),
      new THREE.MeshBasicMaterial({ map: dotTexture(), color: 0x4bd926, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }),
    )
    back.position.set(0, 0.1, -0.62)
    back.userData.noBounds = true
    wrap.add(back)
    const play = player(model, g.animations)
    const dur = clipsDuration(g.animations)
    const clock = assemblyClock(dur)
    // The light box seats 30 frames before the clip ends; the light uses them.
    const lightAt = dur * 30 - 30
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        const k = f < lightAt ? 0 : smooth((f - lightAt) / 26)
        u.uOn.value = -1.25 + 2.6 * k
        u.uT.value = t
        u.uPulse.value = settled
        strip.color.copy(stripOn).multiplyScalar(k)
        back.material.opacity = 0.32 * k
        wrap.rotation.y = Math.sin(t * 0.35) * 0.4 * settled
      },
    }
  },
}

// The voxel grid of blender/znn-assets.py: 1.6 logo units a cell, three deep.
const VOX = { s: 1.6, k: 2 / 77, layers: 3 }

// Fills each voxel's centre, start frame, flight offset and tumble into its
// vertices, once per geometry. Centres come from the grid: every vertex of a
// voxel lies inside its own cell.
function voxelAttributes(geo: THREE.BufferGeometry) {
  if (geo.getAttribute('aC')) return
  const pos = geo.getAttribute('position')
  const n = pos.count
  const aC = new Float32Array(n * 3)
  const aS = new Float32Array(n)
  const aD = new Float32Array(n * 3)
  const aR = new Float32Array(n * 4)
  const s = VOX.s * VOX.k
  const memo = new Map<string, number[]>()
  for (let v = 0; v < n; v++) {
    const x = pos.getX(v), y = pos.getY(v), z = pos.getZ(v)
    const i = Math.floor((x / VOX.k + 24) / VOX.s)
    const j = Math.floor((38.5 - y / VOX.k) / VOX.s)
    const l = Math.round(1 - z / s)
    const id = `${i},${j},${l}`
    let e = memo.get(id)
    if (!e) {
      const r = rng(i * 7919 + j * 104729 + l * 1299709 + 17)
      const cx = ((i + 0.5) * VOX.s - 24) * VOX.k
      const cy = (38.5 - (j + 0.5) * VOX.s) * VOX.k
      const cz = (1 - l) * s
      // Built up the mark from its foot, back layer first, a column at a time.
      const sweep = (1 - (j + 0.5) / 48) * 0.82 + ((i + 0.5) / 30) * 0.18
      const start = 2 + 74 * sweep + (2 - l) * 5 + r() * 8
      const a = r() * Math.PI * 2
      const dist = 4.2 + r() * 1.6
      const dx = Math.cos(a) * dist, dy = Math.sin(a) * dist, dz = 0.4 + r() * 1.2
      const ax = new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).normalize()
      e = [cx, cy, cz, start, dx, dy, dz, ax.x, ax.y, ax.z, (2 + r() * 4) * (r() < 0.5 ? -1 : 1)]
      memo.set(id, e)
    }
    aC.set(e.slice(0, 3), v * 3)
    aS[v] = e[3]
    aD.set(e.slice(4, 7), v * 3)
    aR.set(e.slice(7, 11), v * 4)
  }
  geo.setAttribute('aC', new THREE.BufferAttribute(aC, 3))
  geo.setAttribute('aS', new THREE.BufferAttribute(aS, 1))
  geo.setAttribute('aD', new THREE.BufferAttribute(aD, 3))
  geo.setAttribute('aR', new THREE.BufferAttribute(aR, 4))
}

const FLIGHT = 20

function voxelised(src: THREE.MeshStandardMaterial, key: string, u: { uF: { value: number }; uW: { value: number }; uT: { value: number } }, hot: number) {
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform float uF;
attribute vec3 aC;
attribute float aS;
attribute vec3 aD;
attribute vec4 aR;
varying vec3 vC;
mat3 axisAngle(vec3 a, float t) {
  float c = cos(t), s = sin(t), k = 1.0 - c;
  return mat3(c + a.x * a.x * k, a.y * a.x * k + a.z * s, a.z * a.x * k - a.y * s,
              a.x * a.y * k - a.z * s, c + a.y * a.y * k, a.z * a.y * k + a.x * s,
              a.x * a.z * k + a.y * s, a.y * a.z * k - a.x * s, c + a.z * a.z * k);
}`)
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
float vu = clamp((uF - aS) / ${FLIGHT.toFixed(1)}, 0.0, 1.0);
float vm = vu - 1.0;
float ve = 1.0 + 2.4 * vm * vm * vm + 1.4 * vm * vm;
float vk = 1.0 - ve;
mat3 vRot = axisAngle(aR.xyz, aR.w * vk);
objectNormal = vRot * objectNormal;
vC = aC;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
transformed = vRot * (transformed - aC) + aC + aD * vk;`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uW;
uniform float uT;
varying vec3 vC;
float vh(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
float gy = clamp((vC.y + 1.0) * 0.5, 0.0, 1.0);
vec3 vg = mix(vec3(0.071, 0.694, 0.020) * 0.62, vec3(0.159, 0.896, 0.074), gy);
float jit = 0.88 + 0.24 * vh(floor(vC * 200.0));
diffuseColor.rgb *= vg * jit * 0.55;`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float wave = exp(-pow((vC.x * 0.6 - vC.y - (mod(uT * 0.8, 5.0) - 2.2)) / 0.12, 2.0)) * uW;
totalEmissiveRadiance += vg * jit * (${hot.toFixed(2)} + 0.35 * wave);`)
  }
  m.customProgramCacheKey = () => key
  return m
}

const voxels: ModelDef = {
  id: 'znn-voxels',
  family: 'znn',
  name: 'Voxels',
  toneMapped: false,
  line: 'The ZN in bevelled voxels, three deep, each flying in from the dark to its cell.',
  from: 'New',
  build() {
    const g = glb('models/znn-voxels.glb')
    const model = g.scene.clone(true)
    const u = { uF: { value: 0 }, uW: { value: 0 }, uT: { value: 0 } }
    const base = (rough: number) => new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.15, roughness: rough, envMapIntensity: 0.35 })
    const byName: Record<string, THREE.Material> = {
      M_Face: voxelised(base(0.3), 'znn-vox-face', u, 0.16),
      M_Side: voxelised(base(0.4), 'znn-vox-side', u, 0.04),
      M_Inset: voxelised(base(0.2), 'znn-vox-inset', u, 0.24),
    }
    model.traverse((n) => {
      const m = n as THREE.Mesh
      if (!m.isMesh) return
      voxelAttributes(m.geometry)
      m.frustumCulled = false
      m.material = Array.isArray(m.material) ? m.material.map((x) => byName[x.name] ?? x) : byName[m.material.name] ?? m.material
    })
    const wrap = new THREE.Group()
    wrap.add(model)
    // Last voxel: start 2 + 74 + 10 + 8, then its flight.
    const clock = assemblyClock((2 + 74 + 10 + 8 + FLIGHT + 2) / 30)
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        u.uF.value = time * 30
        u.uW.value = settled
        u.uT.value = t
        wrap.rotation.y = Math.sin(t * 0.45) * 0.35 * settled
        wrap.rotation.x = Math.sin(t * 0.3) * 0.05 * settled
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [logo, neon, monolith, voxels]
