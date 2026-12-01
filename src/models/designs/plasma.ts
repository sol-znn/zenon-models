import * as THREE from 'three'
import { halo } from '../../lib/kit'
import { assemblyClock, clipsDuration, glb, player } from '../../lib/glb'
import { ease, remap } from '../brand'
import type { ModelDef } from '../types'

export const GLBS = ['models/plasma-lamp.glb', 'models/plasma-orb.glb', 'models/plasma-cell.glb', 'models/plasma-fusion.glb']

// Plasma greens from Syrius, in linear light so they stay under the bloom
// threshold with tone mapping off.
const HI = new THREE.Color('#7bf06c')
const TEAL = new THREE.Color('#00b98a')
const WHITE = new THREE.Color('#e8ffe0')

// A material whose fragments are kept only inside a radius of the model root,
// so filaments and arcs are drawn from the centre outward with a hot front.
// Their u runs from the inner end (0) to the outer (1) and sets the colour,
// and a flicker runs along them.
function filament(key: string, inner: THREE.Color, outer: THREE.Color, flick = 1, sheath = 0, limb = 0) {
  const u = { uR: { value: 0 }, uT: { value: 0 }, uRootInv: { value: new THREE.Matrix4() }, uC0: { value: inner }, uC1: { value: outer }, uFront: { value: WHITE.clone() } }
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
varying float vR;
varying float vU;
varying vec3 vQ;
varying float vFace;
varying float vLimb;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vQ = (uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz;
vR = length(vQ);
vU = uv.x;`)
      .replace('#include <project_vertex>', `#include <project_vertex>
vFace = abs(dot(normalize(normalMatrix * normal), normalize(-mvPosition.xyz)));
vec3 wc = (modelMatrix * vec4(transformed, 1.0)).xyz;
vec3 cw = (inverse(uRootInv) * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
vLimb = 1.0 - abs(dot(normalize(wc - cw), normalize(cameraPosition - wc)));`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uR;
uniform float uT;
uniform vec3 uC0;
uniform vec3 uC1;
uniform vec3 uFront;
varying float vR;
varying float vU;
varying vec3 vQ;
varying float vFace;
varying float vLimb;`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
if (vR > uR) discard;`)
      .replace('vec4 diffuseColor = vec4( diffuse, opacity );', `float h = fract(sin(dot(floor(vQ * 3.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
float fl = 0.78 + ${(0.22 * flick).toFixed(3)} * sin(vU * 24.0 - uT * 9.0 + h * 40.0) * sin(uT * 3.1 + h * 17.0);
vec3 c = mix(uC0, uC1, smoothstep(0.0, 1.0, vU)) * fl;
c = mix(c, uFront, smoothstep(0.06, 0.0, uR - vR) * step(uR, 1.2));
${sheath ? `c *= ${sheath.toFixed(3)} * pow(vFace, 2.5);` : ''}
${limb ? `c *= smoothstep(0.55, 0.95, vLimb);` : ''}
vec4 diffuseColor = vec4(c, opacity);`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

const lamp: ModelDef = {
  id: 'plasma',
  family: 'plasma',
  faithful: true,
  toneMapped: false,
  name: 'Plasma globe',
  line: 'A sealed globe on a turned base. It lands, and filaments reach from the electrode to the glass.',
  from: 'New',
  build() {
    const g = glb('models/plasma-lamp.glb')
    const model = g.scene.clone(true)
    const fil = filament('plasma-lamp-fil', WHITE.clone().multiplyScalar(0.85), HI.clone().multiplyScalar(0.75))
    const sheath = filament('plasma-lamp-sheath', HI.clone().multiplyScalar(0.7), TEAL.clone().multiplyScalar(0.8), 1, 0.45)
    const coreMat = new THREE.MeshBasicMaterial({ color: HI, toneMapped: false })
    const band = new THREE.MeshBasicMaterial({ color: TEAL.clone().multiplyScalar(1.2), toneMapped: false })
    const glass = new THREE.MeshPhysicalMaterial({ color: 0x0e1a15, metalness: 0, roughness: 0.12, transparent: true, opacity: 0.2, clearcoat: 1, clearcoatRoughness: 0.1, depthWrite: false, envMapIntensity: 0.7, side: THREE.DoubleSide })
    remap(model, {
      M_Base: new THREE.MeshPhysicalMaterial({ color: 0x0b0e0e, metalness: 0.6, roughness: 0.32, clearcoat: 0.8, clearcoatRoughness: 0.15 }),
      M_Trim: new THREE.MeshStandardMaterial({ color: 0x6a7472, metalness: 1, roughness: 0.24 }),
      M_Band: band,
      M_Rubber: new THREE.MeshStandardMaterial({ color: 0x050606, metalness: 0, roughness: 0.85 }),
      M_Glass: glass,
      M_Stem: new THREE.MeshStandardMaterial({ color: 0x2a302f, metalness: 0.9, roughness: 0.3 }),
      M_Insul: new THREE.MeshPhysicalMaterial({ color: 0x07140e, metalness: 0, roughness: 0.12, clearcoat: 1 }),
      M_Cage: new THREE.MeshStandardMaterial({ color: 0x8a9492, metalness: 1, roughness: 0.2 }),
      M_Core: coreMat,
      M_Filament: fil.m,
      M_FilGlow: sheath.m,
    })
    const fils: { o: THREE.Object3D; axis: THREE.Vector3; ph: number }[] = []
    let core: THREE.Object3D | null = null
    model.traverse((n) => {
      if (n.name === 'Glass') n.renderOrder = 3
      if (n.name.startsWith('Filament_')) {
        n.renderOrder = 2
        const k = fils.length
        fils.push({ o: n, axis: new THREE.Vector3(Math.sin(k * 2.1), Math.cos(k * 1.3), Math.sin(k * 0.7 + 1)).normalize(), ph: k * 1.7 })
      }
      if (n.name === 'Core') core = n
    })
    const coreGlow = halo(HI, 0.9, 0)
    coreGlow.renderOrder = 4
    const wrap = new THREE.Group()
    wrap.add(model, coreGlow)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    const p = new THREE.Vector3()
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        for (const { o, axis, ph } of fils) o.rotateOnAxis(axis, Math.sin(t * 0.7 + ph) * 0.22 * settled)
        model.updateWorldMatrix(true, true)
        for (const x of [fil, sheath]) {
          x.u.uRootInv.value.copy(model.matrixWorld).invert()
          x.u.uR.value = 0.15 + 0.9 * ease((f - 52) / 20)
          x.u.uT.value = t
        }
        const on = ease((f - 46) / 10)
        coreMat.color.copy(TEAL).multiplyScalar(0.25).lerp(WHITE.clone().multiplyScalar(0.8), on)
        const c = core as THREE.Object3D | null
        if (c) {
          c.getWorldPosition(p)
          wrap.worldToLocal(p)
          coreGlow.position.copy(p)
        }
        coreGlow.material.opacity = 0.5 * on * (0.9 + 0.1 * Math.sin(t * 7))
        wrap.rotation.y = Math.sin(t * 0.4) * 0.3 * settled
      },
    }
  },
}

// 3D simplex noise (Ashima Arts, MIT), and ridged turbulence built on it: the
// fine vein network of the ball is drawn per fragment, so it stays crisp at
// any size, over the coarse veins and hollows baked into the mesh.
const NOISE = `
vec3 m289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec4 m289(vec4 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec4 perm(vec4 x) { return m289(((x * 34.0) + 10.0) * x); }
float snoise(vec3 v) {
  const vec2 C = vec2(1.0 / 6.0, 1.0 / 3.0);
  const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
  vec3 i = floor(v + dot(v, C.yyy));
  vec3 x0 = v - i + dot(i, C.xxx);
  vec3 g = step(x0.yzx, x0.xyz);
  vec3 l = 1.0 - g;
  vec3 i1 = min(g.xyz, l.zxy);
  vec3 i2 = max(g.xyz, l.zxy);
  vec3 x1 = x0 - i1 + C.xxx;
  vec3 x2 = x0 - i2 + C.yyy;
  vec3 x3 = x0 - D.yyy;
  i = m289(i);
  vec4 p = perm(perm(perm(i.z + vec4(0.0, i1.z, i2.z, 1.0)) + i.y + vec4(0.0, i1.y, i2.y, 1.0)) + i.x + vec4(0.0, i1.x, i2.x, 1.0));
  float n_ = 0.142857142857;
  vec3 ns = n_ * D.wyz - D.xzx;
  vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
  vec4 x_ = floor(j * ns.z);
  vec4 y_ = floor(j - 7.0 * x_);
  vec4 x = x_ * ns.x + ns.yyyy;
  vec4 y = y_ * ns.x + ns.yyyy;
  vec4 h = 1.0 - abs(x) - abs(y);
  vec4 b0 = vec4(x.xy, y.xy);
  vec4 b1 = vec4(x.zw, y.zw);
  vec4 s0 = floor(b0) * 2.0 + 1.0;
  vec4 s1 = floor(b1) * 2.0 + 1.0;
  vec4 sh = -step(h, vec4(0.0));
  vec4 a0 = b0.xzyw + s0.xzyw * sh.xxyy;
  vec4 a1 = b1.xzyw + s1.xzyw * sh.zzww;
  vec3 p0 = vec3(a0.xy, h.x);
  vec3 p1 = vec3(a0.zw, h.y);
  vec3 p2 = vec3(a1.xy, h.z);
  vec3 p3 = vec3(a1.zw, h.w);
  vec4 norm = inversesqrt(vec4(dot(p0, p0), dot(p1, p1), dot(p2, p2), dot(p3, p3)));
  p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;
  vec4 m = max(0.5 - vec4(dot(x0, x0), dot(x1, x1), dot(x2, x2), dot(x3, x3)), 0.0);
  m = m * m;
  return 105.0 * dot(m * m, vec4(dot(p0, x0), dot(p1, x1), dot(p2, x2), dot(p3, x3)));
}
float veins(vec3 p, float t) {
  vec3 w = p + 0.22 * vec3(snoise(p * 2.1 + t * 0.05), snoise(p * 2.1 + 7.3 - t * 0.04), snoise(p * 2.1 + 13.1));
  float v = 0.0;
  float a = 1.0;
  float f = 5.5;
  for (int k = 0; k < 4; k++) {
    float r = 1.0 - abs(snoise(w * f + float(k) * 3.7 + t * 0.03 * f));
    v = max(v, a * pow(r, 9.0));
    a *= 0.72;
    f *= 2.07;
  }
  return v;
}`

// The ball's surface and veil light from one point and spread over it, the
// veins ahead of the hollows. ign is that point in the meshes' own frame.
function ignited(src: THREE.MeshStandardMaterial | THREE.MeshBasicMaterial, key: string, ign: THREE.Vector3, body: string) {
  const u = { uA: { value: -1 }, uIgn: { value: ign.clone().normalize() }, uT: { value: 0 } }
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform vec3 uIgn;
varying vec2 vVH;
varying vec3 vP;
varying float vAng;
varying float vFr;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vVH = uv;
vP = normalize(position);
vAng = acos(clamp(dot(vP, uIgn), -1.0, 1.0));`)
      .replace('#include <project_vertex>', `#include <project_vertex>
vFr = 1.0 - abs(dot(normalize(normalMatrix * normal), normalize(-mvPosition.xyz)));`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uA;
uniform float uT;
varying vec2 vVH;
varying vec3 vP;
varying float vAng;
varying float vFr;
${NOISE}`)
      .replace(src.type === 'MeshBasicMaterial' ? 'vec4 diffuseColor = vec4( diffuse, opacity );' : '#include <emissivemap_fragment>', `float vn = veins(vP, uT);
float ig = vAng - max(vVH.x, vn) * 0.6;
if (ig > uA) discard;
float front = smoothstep(0.3, 0.0, uA - ig) * step(uA, 3.9);
${body}`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

function glsl(c: THREE.Color) {
  return `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`
}

// Streams are drawn on from their far end (u = 0) to the ball (u = 1), then
// drawn off behind, so each one shoots in and is taken up.
function streamMat(key: string) {
  const u = { uIn: { value: 0 }, uOut: { value: 0 } }
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
varying float vS;
varying float vFace;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vS = uv.x;`)
      .replace('#include <project_vertex>', `#include <project_vertex>
vFace = abs(dot(normalize(normalMatrix * normal), normalize(-mvPosition.xyz)));`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uIn;
uniform float uOut;
varying float vS;
varying float vFace;`)
      .replace('vec4 diffuseColor = vec4( diffuse, opacity );', `if (vS > uIn || vS < uOut) discard;
float head = smoothstep(0.08, 0.0, uIn - vS);
float tail = smoothstep(0.0, 0.25, vS - uOut);
vec3 c = mix(${glsl(TEAL.clone().multiplyScalar(0.6))}, ${glsl(HI.clone().multiplyScalar(0.85))}, smoothstep(0.0, 0.25, uIn - vS + 0.25)) * tail;
c = mix(c, ${glsl(WHITE.clone().multiplyScalar(0.9))}, head);
c *= 0.35 + 0.65 * pow(vFace, 1.5);
vec4 diffuseColor = vec4(c, opacity);`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

const FILL = TEAL.clone().multiplyScalar(0.2)
const VEIN = HI.clone().multiplyScalar(0.85)

const orb: ModelDef = {
  id: 'plasma-orb',
  family: 'plasma',
  toneMapped: false,
  name: 'Plasma orb',
  line: 'A ball of plasma after the community art. Streams spiral in, it lights from one point and spreads.',
  from: 'New',
  ref: 'refs/plasma/plasma-orb.jpg',
  build() {
    const g = glb('models/plasma-orb.glb')
    const model = g.scene.clone(true)
    // Blender's ignition point (-0.45, -0.70, 0.55), in glTF's Y-up frame.
    const ign = new THREE.Vector3(-0.45, 0.55, 0.7)
    const surf = ignited(new THREE.MeshStandardMaterial({ color: 0x020a07, roughness: 0.7, metalness: 0, emissive: 0xffffff, envMapIntensity: 0.1 }), 'plasma-orb-surf', ign, `
float v = max(vVH.x * 0.55, vn);
vec3 e = mix(${glsl(FILL)}, ${glsl(VEIN)}, smoothstep(0.05, 0.75, v));
e = mix(e, ${glsl(WHITE.clone().multiplyScalar(0.85))}, smoothstep(0.75, 1.0, v));
e *= 1.0 - 0.85 * vVH.y * (1.0 - v);
e += ${glsl(HI)} * 0.45 * pow(vFr, 2.2) + ${glsl(WHITE)} * 1.1 * pow(vFr, 3.4);
e += ${glsl(WHITE)} * front;
totalEmissiveRadiance = e;`)
    const veil = ignited(new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), 'plasma-orb-veil', ign, `
float lv = vn * (0.05 + 0.95 * pow(vFr, 1.6));
vec4 diffuseColor = vec4(mix(${glsl(HI)}, ${glsl(WHITE)}, pow(vFr, 3.0)) * (0.5 * lv + front * 0.5), opacity);`)
    const wisp = filament('plasma-orb-wisp', HI.clone().multiplyScalar(0.85), WHITE.clone().multiplyScalar(0.8), 1, 0, 1)
    const stream = streamMat('plasma-orb-stream')
    remap(model, { M_Surface: surf.m, M_Veil: veil.m, M_Wisp: wisp.m, M_Stream: stream.m })
    const streams: THREE.Object3D[] = []
    model.traverse((n) => {
      if (n.name === 'Veil') n.renderOrder = 2
      if (n.name === 'Wisps') n.renderOrder = 3
      if (n.name.startsWith('Stream_')) {
        streams.push(n)
        n.userData.noBounds = true
        n.renderOrder = 3
      }
    })
    const corona = halo(HI, 3.0, 0)
    corona.renderOrder = -1
    corona.position.z = -0.4
    const wrap = new THREE.Group()
    wrap.add(corona, model)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        stream.u.uIn.value = 1.05 * ease((f - 2) / 32)
        stream.u.uOut.value = 1.05 * ease((f - 22) / 22)
        for (const s of streams) s.visible = stream.u.uIn.value > 0.001 && stream.u.uOut.value < 1
        surf.u.uA.value = -0.7 + 4.6 * ease((f - 32) / 32)
        veil.u.uA.value = -0.7 + 4.6 * ease((f - 42) / 34)
        surf.u.uT.value = t
        veil.u.uT.value = t * 1.6 + 40
        model.updateWorldMatrix(true, true)
        wisp.u.uRootInv.value.copy(model.matrixWorld).invert()
        wisp.u.uR.value = 0.99 + 0.34 * ease((f - 62) / 24)
        wisp.u.uT.value = t
        corona.material.opacity = 0.14 * ease((f - 50) / 30) * (1 + 0.08 * Math.sin(t * 2.3))
        wrap.rotation.y = Math.sin(t * 0.35) * 0.25 * settled
        wrap.rotation.x = Math.sin(t * 0.27) * 0.06 * settled
      },
    }
  },
}

const cell: ModelDef = {
  id: 'plasma-cell',
  family: 'plasma',
  toneMapped: false,
  name: 'Plasma cell',
  line: 'A charge cell. The plates drop in, it closes and charges from the bottom, then runs down and recharges.',
  from: 'New',
  build() {
    const g = glb('models/plasma-cell.glb')
    const model = g.scene.clone(true)
    const metal = (color: number, rough: number, metalness = 0.85) => new THREE.MeshStandardMaterial({ color, metalness, roughness: rough })
    const lit = new THREE.MeshBasicMaterial({ color: TEAL.clone().multiplyScalar(1.1), toneMapped: false })
    remap(model, {
      M_Cap: new THREE.MeshPhysicalMaterial({ color: 0x0c1010, metalness: 0.65, roughness: 0.3, clearcoat: 0.7, clearcoatRoughness: 0.15 }),
      M_Trim: metal(0x6a7472, 0.22, 1),
      M_Groove: metal(0x020303, 0.7, 0.3),
      M_Lit: lit,
      M_Glass: new THREE.MeshPhysicalMaterial({ color: 0x0e1a15, metalness: 0, roughness: 0.14, transparent: true, opacity: 0.16, clearcoat: 1, clearcoatRoughness: 0.12, depthWrite: false, envMapIntensity: 0.45, side: THREE.DoubleSide }),
      M_Rail: new THREE.MeshPhysicalMaterial({ color: 0x151a1a, metalness: 0.8, roughness: 0.32, clearcoat: 0.4 }),
      M_PlateRim: metal(0x1c2222, 0.28, 0.9),
      M_Rod: metal(0x55605e, 0.32, 1),
    })
    const plates: THREE.MeshStandardMaterial[] = []
    model.traverse((n) => {
      if (n.name === 'Glass') n.renderOrder = 3
      const m = n as THREE.Mesh
      if (!m.isMesh) return
      const k = /^Plate_(\d+)/.exec(n.name) ?? /^Plate_(\d+)/.exec(n.parent?.name ?? '')
      const swap = (src: THREE.Material) => {
        if (!k || src.name !== 'M_Plate') return src
        const i = Number(k[1])
        if (!plates[i]) {
          const c = TEAL.clone().lerp(HI, i / 11)
          plates[i] = new THREE.MeshStandardMaterial({ color: 0x050807, emissive: c, emissiveIntensity: 0, roughness: 0.35, metalness: 0 })
        }
        return plates[i]
      }
      m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
    })
    const glowSprite = halo(HI, 1.6, 0)
    glowSprite.renderOrder = 4
    const wrap = new THREE.Group()
    wrap.add(model, glowSprite)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        const drain = 4.5 * settled * (0.5 - 0.5 * Math.cos(t * 0.9))
        const level = 12.4 * ease((f - 86) / 24) - drain
        plates.forEach((m, i) => {
          if (!m) return
          const on = ease((level - i) * 1.2)
          m.emissiveIntensity = 0.08 + 0.8 * on
        })
        glowSprite.material.opacity = 0.12 * Math.max(0, Math.min(1, level / 12))
        lit.color.copy(TEAL).multiplyScalar(0.3 + 0.8 * ease((f - 80) / 20))
        wrap.rotation.y = Math.sin(t * 0.4) * 0.35 * settled
      },
    }
  },
}

// Lights a ring around the model root's vertical axis, from the front-left
// round, with a hot front. u (uv.x) runs round each strand and carries pulses
// that flow along it; the core ring has no u and is shaded by its facing.
function ringLit(key: string, strand: boolean) {
  const u = { uA: { value: 0 }, uT: { value: 0 }, uRootInv: { value: new THREE.Matrix4() } }
  const m = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
varying float vAng;
varying float vU;
varying float vFace;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vec3 q = (uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz;
vAng = fract(atan(-q.z, q.x) / 6.2831853 + 0.4);
vU = uv.x;`)
      .replace('#include <project_vertex>', `#include <project_vertex>
vFace = abs(dot(normalize(normalMatrix * normal), normalize(-mvPosition.xyz)));`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uA;
uniform float uT;
varying float vAng;
varying float vU;
varying float vFace;`)
      .replace('vec4 diffuseColor = vec4( diffuse, opacity );', `if (vAng > uA) discard;
float front = smoothstep(0.05, 0.0, uA - vAng) * step(uA, 0.999);
${strand
  ? `float pulse = 0.55 + 0.45 * pow(0.5 + 0.5 * sin(vU * 6.2831853 * 9.0 - uT * 5.0), 3.0);
vec3 c = mix(${glsl(TEAL.clone().multiplyScalar(0.7))}, ${glsl(HI.clone().multiplyScalar(0.9))}, pulse) * (0.45 + 0.55 * vFace);`
  : `vec3 c = mix(${glsl(TEAL.clone().multiplyScalar(0.3))}, ${glsl(HI.clone().multiplyScalar(0.75))}, pow(vFace, 2.0)) * (0.85 + 0.15 * sin(uT * 3.0 + vAng * 40.0));`}
c = mix(c, ${glsl(WHITE)}, front);
vec4 diffuseColor = vec4(c, opacity);`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

const fusion: ModelDef = {
  id: 'plasma-fusion',
  family: 'plasma',
  toneMapped: false,
  name: 'Fusion',
  line: 'A small tokamak. Coils close round the vessel and a ring of plasma lights inside them.',
  from: 'New',
  build() {
    const g = glb('models/plasma-fusion.glb')
    const model = g.scene.clone(true)
    const core = ringLit('plasma-fusion-core', false)
    const strand = ringLit('plasma-fusion-strand', true)
    const qsr = new THREE.MeshBasicMaterial({ color: new THREE.Color('#0061eb').multiplyScalar(0.9), toneMapped: false })
    // The coils encircle the vessel, so the glass is swept on round the ring
    // rather than moved into them.
    const vu = { uA: { value: 0 }, uRootInv: core.u.uRootInv }
    const vessel = new THREE.MeshPhysicalMaterial({ color: 0x0e1a15, metalness: 0, roughness: 0.25, transparent: true, opacity: 0.16, clearcoat: 0.6, clearcoatRoughness: 0.3, depthWrite: false, envMapIntensity: 0.5, side: THREE.DoubleSide })
    vessel.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, vu)
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
varying float vAng;`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
vec3 q = (uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz;
vAng = fract(atan(-q.z, q.x) / 6.2831853 + 0.4);`)
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
uniform float uA;
varying float vAng;`)
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
if (vAng > uA) discard;`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance += ${glsl(HI.clone().multiplyScalar(0.9))} * smoothstep(0.03, 0.0, uA - vAng) * step(uA, 0.999);`)
    }
    vessel.customProgramCacheKey = () => 'plasma-fusion-vessel'
    const lit = new THREE.MeshBasicMaterial({ color: TEAL.clone().multiplyScalar(1.1), toneMapped: false })
    remap(model, {
      M_Metal: new THREE.MeshPhysicalMaterial({ color: 0x0c1010, metalness: 0.65, roughness: 0.3, clearcoat: 0.7, clearcoatRoughness: 0.15 }),
      M_Trim: new THREE.MeshStandardMaterial({ color: 0x6a7472, metalness: 1, roughness: 0.32 }),
      M_Coil: new THREE.MeshPhysicalMaterial({ color: 0x161b1b, metalness: 0.85, roughness: 0.34, clearcoat: 0.4, clearcoatRoughness: 0.35 }),
      M_Qsr: qsr,
      M_Lit: lit,
      M_Groove: new THREE.MeshStandardMaterial({ color: 0x020303, metalness: 0.3, roughness: 0.7 }),
      M_Glass: vessel,
      M_Plasma: core.m,
      M_Strand: strand.m,
    })
    model.traverse((n) => {
      if (n.name === 'Vessel') n.renderOrder = 3
      if (n.name === 'Plasma' || n.name === 'Strands') n.renderOrder = 2
    })
    // The viewer squares the root up in Still and Turn, so the tilt that
    // shows the ring from the front sits on a group inside it.
    const tilt = new THREE.Group()
    tilt.rotation.x = 0.45
    tilt.add(model)
    const wrap = new THREE.Group()
    wrap.add(tilt)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        model.updateWorldMatrix(true, true)
        for (const x of [core, strand]) {
          x.u.uRootInv.value.copy(model.matrixWorld).invert()
          x.u.uT.value = t
        }
        vu.uA.value = 1.001 * ease((f - 54) / 24)
        core.u.uA.value = 1.001 * ease((f - 66) / 24)
        strand.u.uA.value = 1.001 * ease((f - 70) / 24)
        const on = ease((f - 76) / 16)
        qsr.color.set('#0061eb').multiplyScalar(0.25 + 0.65 * ease((f - 50) / 20))
        lit.color.copy(TEAL).multiplyScalar(0.3 + 0.8 * on)
        wrap.rotation.y = Math.sin(t * 0.35) * 0.35 * settled
      },
    }
  },
}

export const FAITHFUL = lamp
export const DESIGNS: ModelDef[] = [orb, cell, fusion]
