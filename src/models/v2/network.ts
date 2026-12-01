import * as THREE from 'three'
import { NOISE_GLSL, glow } from '../../lib/kit'
import { assemblyClock, clipsDuration, glb, player } from '../../lib/glb'
import { ease, remap } from '../brand'
import type { ModelDef } from '../types'

export const GLB_FILES: string[] = ['models/network.glb', 'models/satellite.glb']

// Frames are stored over this scale in each link's UV v (blender/network_common.py).
const START = 400

type Skin = {
  uIn: { value: number }
  uRootInv: { value: THREE.Matrix4 }
  uAxis: { value: THREE.Vector3 }
  uEdge: { value: THREE.Color }
}

// Reveals a material along an axis of the model root, as makeWipe/wiped do,
// and can lay a fine grain over it in the mesh's own space, so a dark plate
// reads as machined metal rather than flat paint.
function skinned<T extends THREE.Material>(src: T, w: Skin, key: string, grain = 0): T {
  const m = src.clone() as T
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, w)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
uniform vec3 uAxis;
varying float vWipe;
varying vec3 vGp;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vWipe = dot((uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz, uAxis);
vGp = position;`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uIn;
uniform vec3 uEdge;
varying float vWipe;
varying vec3 vGp;
${grain ? NOISE_GLSL : ''}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
if (vWipe > uIn) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight += uEdge * smoothstep(0.08, 0.0, uIn - vWipe);
#include <opaque_fragment>`)
    if (grain)
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <color_fragment>', `#include <color_fragment>
float gr = zfbm(vGp * 60.0) * 0.7 + 0.3 * zn(vGp * 420.0);
diffuseColor.rgb *= 1.0 + ${grain.toFixed(3)} * (gr - 0.5) * 2.0;`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor * (0.75 + 0.5 * gr), 0.04, 1.0);`)
  }
  m.customProgramCacheKey = () => `net-${key}`
  return m
}

// Draws a link on along its own length: u runs along the link, v holds the
// frame its drawing starts. Once built, uPulse sends glints along the links,
// the gossip.
function drawn(src: THREE.Material, key: string, dur: number, edge: THREE.Color) {
  const u = { uF: { value: -1 }, uT: { value: 0 }, uPulse: { value: 0 }, uDur: { value: dur }, uEdge: { value: edge } }
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
varying vec2 vLk;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vLk = vec2(uv.x, (1.0 - uv.y) * ${START.toFixed(1)});`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uF;
uniform float uT;
uniform float uPulse;
uniform float uDur;
uniform vec3 uEdge;
varying vec2 vLk;`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
float lk = clamp((uF - vLk.y) / uDur, 0.0, 1.0);
lk = 1.0 - (1.0 - lk) * (1.0 - lk);
if (lk <= 0.0 || vLk.x > lk) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight += uEdge * smoothstep(0.12, 0.0, lk - vLk.x) * step(lk, 0.999);
outgoingLight += uEdge * 0.7 * uPulse * pow(max(0.0, sin((vLk.x * 1.2 - uT * 0.5 + fract(vLk.y * 0.6180339)) * 6.2831853)), 30.0);
#include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => `net-drawn-${key}`
  return { m, u }
}

// The stage frames the bounding sphere of the model's box, which for a round
// model is the box's corner, root 3 too far out. The parts drop out of the
// bounds and this stands in: a degenerate triangle, so it draws nothing,
// across a cube of half side a, framing a sphere of radius a * root 3.
function frameProxy(a: number) {
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.Float32BufferAttribute([-a, -a, -a, 0, 0, 0, a, a, a], 3))
  return new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }))
}

function unbound(root: THREE.Object3D) {
  root.traverse((n) => (n.userData.noBounds = true))
}

// blender/network.py: the wipe starts at the globe's front-left-up and runs
// at WIPE_RATE per frame; FRONT there is Blender's, turned to three's axes.
const WIPE0 = -1.15
const WIPE_RATE = 2.6 / 36

export const network: ModelDef = {
  id: 'network',
  family: 'network',
  name: 'Network',
  line: 'A tiled globe: Pillars on the pentagons, Sentinels and Sentries between, gossiping along the links.',
  from: 'New',
  build(o) {
    const g = glb('models/network.glb')
    const model = g.scene.clone(true)
    const wipe: Skin = {
      uIn: { value: WIPE0 },
      uRootInv: { value: new THREE.Matrix4() },
      uAxis: { value: new THREE.Vector3(0.35, -0.45, -0.82).normalize() },
      uEdge: { value: o.accent.clone().multiplyScalar(1.6) },
    }
    const W = <T extends THREE.Material>(m: T, k: string, grain = 0) => skinned(m, wipe, k, grain)
    const band = new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false })
    const main = drawn(glow(o.accent, 0.7), 'main', 14, new THREE.Color(0xffffff).multiplyScalar(0.9))
    const edge = drawn(glow(o.accent, 0.38), 'edge', 14, o.accent.clone().multiplyScalar(1.4))
    const seam = glow(o.accent, 0.42)
    const lens = skinned(glow(o.accent, 1.3), wipe, 'lens')
    const well = glow(o.accent, 0.8)
    remap(model, {
      M_Core: W(new THREE.MeshStandardMaterial({ color: 0x050606, metalness: 0.4, roughness: 0.6 }), 'core'),
      M_Tile: W(new THREE.MeshPhysicalMaterial({ color: 0x1c201f, metalness: 0.35, roughness: 0.62, clearcoat: 0.15, clearcoatRoughness: 0.5, envMapIntensity: 0.6 }), 'tile', 0.16),
      M_Seam: W(seam, 'seam'),
      M_Trim: W(new THREE.MeshStandardMaterial({ color: 0x4a5250, metalness: 0.9, roughness: 0.24 }), 'trim'),
      M_Socket: W(new THREE.MeshStandardMaterial({ color: 0x020303, metalness: 0.2, roughness: 0.8 }), 'socket'),
      M_Body: W(new THREE.MeshPhysicalMaterial({ color: 0x101312, metalness: 0.5, roughness: 0.36, clearcoat: 0.5, clearcoatRoughness: 0.25 }), 'body', 0.1),
      M_Band: W(band, 'band'),
      M_Well: W(well, 'well'),
      M_Glass: W(new THREE.MeshPhysicalMaterial({ color: 0x8fb09e, metalness: 0, roughness: 0.3, transparent: true, opacity: 0.5, clearcoat: 0.4, envMapIntensity: 0.5 }), 'glass'),
      M_Lens: lens,
      M_Orb: W(new THREE.MeshStandardMaterial({ color: o.accent, emissive: o.accent, emissiveIntensity: 0.55, metalness: 0.1, roughness: 0.3 }), 'orb'),
      M_Aurora: W(new THREE.MeshStandardMaterial({ vertexColors: true, emissive: 0xffffff, emissiveIntensity: 0, metalness: 0.1, roughness: 0.25 }), 'aurora'),
      M_LinkMain: main.m,
      M_Link: edge.m,
    })
    unbound(model)
    const tilt = new THREE.Group()
    tilt.rotation.set(0.12, 0, 0.2)
    tilt.add(model)
    const wrap = new THREE.Group()
    wrap.add(tilt, frameProxy(0.8))
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        wipe.uIn.value = WIPE0 + WIPE_RATE * f
        model.updateWorldMatrix(true, false)
        wipe.uRootInv.value.copy(model.matrixWorld).invert()
        for (const d of [main, edge]) {
          d.u.uF.value = f
          d.u.uT.value = t
          d.u.uPulse.value = settled
        }
        lens.color.copy(o.accent).multiplyScalar(1.1 + 0.3 * Math.sin(t * 2.4) * settled)
        tilt.rotation.y = Math.sin(t * 0.35) * 0.35 * settled
      },
    }
  },
}

// A monocrystalline cell: deep blue, fine silver fingers across it, three
// busbars down it, and the clipped corners of a cell cut from a round wafer.
let cellTex: THREE.Texture | null = null
function cellMap() {
  if (cellTex) return cellTex
  const n = 256
  const c = document.createElement('canvas')
  c.width = c.height = n
  const g = c.getContext('2d')!
  const grd = g.createLinearGradient(0, 0, n, n)
  grd.addColorStop(0, '#16285e')
  grd.addColorStop(0.5, '#0c1a44')
  grd.addColorStop(1, '#101f52')
  g.fillStyle = grd
  g.fillRect(0, 0, n, n)
  g.fillStyle = 'rgba(150,170,205,0.32)'
  for (let y = 5; y < n; y += 9) g.fillRect(0, y, n, 1.2)
  g.fillStyle = 'rgba(205,214,226,0.85)'
  for (const x of [0.22, 0.5, 0.78]) g.fillRect(x * n - 2.5, 0, 5, n)
  g.fillStyle = '#8f9aa6'
  const k = 30
  for (const [x, y, dx, dy] of [[0, 0, 1, 1], [n, 0, -1, 1], [0, n, 1, -1], [n, n, -1, -1]]) {
    g.beginPath()
    g.moveTo(x, y)
    g.lineTo(x + dx * k, y)
    g.lineTo(x, y + dy * k)
    g.fill()
  }
  cellTex = new THREE.CanvasTexture(c)
  cellTex.colorSpace = THREE.SRGBColorSpace
  cellTex.anisotropy = 8
  return cellTex
}

// Grain over a solid in its own space, for blanket and hull plates.
function grained<T extends THREE.Material>(src: T, key: string, amount: number, scale: number): T {
  src.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
varying vec3 vGp;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vGp = position;`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vGp;
${NOISE_GLSL}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
float gr = zfbm(vGp * ${scale.toFixed(1)}) * 0.7 + 0.3 * zn(vGp * ${(scale * 7).toFixed(1)});
diffuseColor.rgb *= 1.0 + ${amount.toFixed(3)} * (gr - 0.5) * 2.0;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor * (0.6 + 0.8 * gr), 0.04, 1.0);`)
  }
  src.customProgramCacheKey = () => `sat-grain-${key}`
  return src
}

// blender/satellite.py: the craft has stopped by ARRIVE.
const ARRIVE = 40

export const satellite: ModelDef = {
  id: 'satellite',
  family: 'network',
  name: 'Sentry satellite',
  line: 'A Sentry as a relay craft: it flies in stowed, opens its wings, lowers its dish to the network and wakes.',
  from: 'New',
  build(o) {
    const g = glb('models/satellite.glb')
    const model = g.scene.clone(true)
    const lens = glow(o.accent, 1.2)
    const beacon = glow(o.accent, 1)
    const engine = glow(new THREE.Color(0.75, 0.95, 1), 1)
    const phys = (p: THREE.MeshPhysicalMaterialParameters) => new THREE.MeshPhysicalMaterial(p)
    remap(model, {
      M_Hull: grained(phys({ color: 0x272c2b, metalness: 0.6, roughness: 0.36, clearcoat: 0.6, clearcoatRoughness: 0.2 }), 'hull', 0.12, 30),
      M_Blanket: grained(phys({ color: 0x2b2f31, metalness: 0.85, roughness: 0.32, clearcoat: 0.3 }), 'blanket', 0.4, 60),
      M_Radiator: new THREE.MeshStandardMaterial({ color: 0xc4c9c7, metalness: 0.55, roughness: 0.32 }),
      M_Trim: new THREE.MeshStandardMaterial({ color: 0x6d7573, metalness: 0.9, roughness: 0.24 }),
      M_Dark: new THREE.MeshStandardMaterial({ color: 0x020303, metalness: 0.2, roughness: 0.5 }),
      M_Band: new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }),
      M_Mark: glow(o.accent, 0.85),
      M_Lens: lens,
      M_Beacon: beacon,
      M_Gold: new THREE.MeshStandardMaterial({ color: 0xcfa24e, metalness: 1, roughness: 0.28 }),
      M_Frame: new THREE.MeshStandardMaterial({ color: 0x8b9391, metalness: 0.85, roughness: 0.3 }),
      M_Cell: phys({ map: cellMap(), metalness: 0.35, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.06 }),
      M_PanelBack: new THREE.MeshStandardMaterial({ color: 0x2a2f2f, metalness: 0.5, roughness: 0.55 }),
      M_Strut: new THREE.MeshStandardMaterial({ color: 0x252a2a, metalness: 0.75, roughness: 0.32 }),
      M_Dish: new THREE.MeshStandardMaterial({ color: 0xa9aeac, metalness: 0.1, roughness: 0.6, side: THREE.DoubleSide }),
      M_Nozzle: new THREE.MeshStandardMaterial({ color: 0x2c2d2d, metalness: 0.9, roughness: 0.34 }),
      M_Engine: engine,
    })
    const float = new THREE.Group()
    float.add(model)
    const wrap = new THREE.Group()
    wrap.add(float)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        engine.color.setRGB(0.75, 0.95, 1).multiplyScalar(0.8 * (1 - ease((f - ARRIVE + 14) / 16)))
        lens.color.copy(o.accent).multiplyScalar(0.25 + ease((f - 92) / 14) * (1 + 0.25 * Math.sin(t * 2.2) * settled))
        beacon.color.copy(o.accent).multiplyScalar(0.2 + (ease((f - 62) / 8) * (Math.sin(t * 5) > 0.55 ? 1.6 : 0.35)))
        float.position.y = Math.sin(t * 0.7) * 0.03 * settled
        float.rotation.z = Math.sin(t * 0.5) * 0.025 * settled
        float.rotation.x = Math.sin(t * 0.37 + 1) * 0.03 * settled
      },
    }
  },
}
