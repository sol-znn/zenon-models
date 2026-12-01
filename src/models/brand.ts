import * as THREE from 'three'
import { halo as haloSprite } from '../lib/kit'
import { assemblyClock, clipsDuration, glb, player } from '../lib/glb'
import type { ModelDef } from './types'

export const ease = (u: number) => {
  const x = Math.min(1, Math.max(0, u))
  return x * x * (3 - 2 * x)
}

// Lights a material around the model's centre like a fuse: unlit past the
// front, a hot edge at it. The angle is taken in the mesh's own plane, where
// the Blender front (+Z) became glTF -Y, so the face is x and -z.
export function sweepLit(src: THREE.Material, key: string, edge: THREE.Color) {
  const u = { uA: { value: 0 }, uEdge: { value: edge } }
  const m = src.clone() as THREE.MeshStandardMaterial
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
varying vec2 vP;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vP = vec2(position.x, -position.z);`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uA;
uniform vec3 uEdge;
varying vec2 vP;`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float a = fract(0.25 - atan(vP.y, vP.x) / 6.2831853);
float lit = step(a, uA);
totalEmissiveRadiance = totalEmissiveRadiance * lit + uEdge * exp(-pow((a - uA) / 0.018, 2.0)) * step(0.001, uA) * step(uA, 0.999);`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

// Grows a material outward from a radius in the model root's frame, with a
// bright front, so the corona reaches out from the circle round the moon.
// Parts with their own origins share the one front. With fibres set, the
// surface carries fine radial streaks, as a corona has, in shade and in relief;
// they are sampled on a cylinder round the centre so there is no seam. A
// fibred surface is also shaded as facing the medallion's front everywhere,
// so the collar and the tongues, built at different angles, light the same.
const FIBRES = `
float nh(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
float vn(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(nh(i), nh(i + vec3(1, 0, 0)), f.x), mix(nh(i + vec3(0, 1, 0)), nh(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(nh(i + vec3(0, 0, 1)), nh(i + vec3(1, 0, 1)), f.x), mix(nh(i + vec3(0, 1, 1)), nh(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fibres(vec2 q) {
  float r = length(q);
  vec3 p = vec3(q / max(r, 1e-4) * 26.0, r * 7.0);
  float n = 0.5 * vn(p) + 0.25 * vn(p * 2.03 + 7.1) + 0.125 * vn(p * 4.01 + 3.3);
  return n / 0.875 * 0.75 + 0.25 * vn(vec3(q * 90.0, 0.5));
}`
export function growOut(src: THREE.Material, key: string, edge: THREE.Color, fibre = 0) {
  const u = { uR: { value: 0 }, uEdge: { value: edge }, uRootInv: { value: new THREE.Matrix4() } }
  const m = src.clone() as THREE.MeshPhysicalMaterial
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
varying vec2 vQ;
varying vec3 vFront;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vec3 q = (uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz;
vQ = q.xy;
vFront = normalize((viewMatrix * inverse(uRootInv) * vec4(0.0, 0.0, 1.0, 0.0)).xyz);`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uR;
uniform vec3 uEdge;
varying vec2 vQ;
varying vec3 vFront;
${fibre ? FIBRES : ''}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
float rr = length(vQ);
if (rr > uR) discard;
float fb = ${fibre ? 'fibres(vQ)' : '0.5'};`)
      .replace('#include <color_fragment>', `#include <color_fragment>
diffuseColor.rgb *= 1.0 + ${fibre.toFixed(3)} * (fb - 0.5) * 2.0;`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
${fibre ? `normal = vFront;
{
  float h = fb * ${(0.004 * fibre).toFixed(5)};
  vec3 sp = -vViewPosition, sx = dFdx(sp), sy = dFdy(sp);
  vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
  float det = dot(sx, r1) * faceDirection;
  normal = normalize(abs(det) * normal - sign(det) * (dFdx(h) * r1 + dFdy(h) * r2));
}` : ''}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance *= 1.0 + ${fibre.toFixed(3)} * (fb - 0.5) * 2.0;
totalEmissiveRadiance += uEdge * exp(-pow((uR - rr) / 0.025, 2.0)) * step(uR, 1.1);`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

// Each star fades in and out to black on its own: its phase and rate ride in
// its UVs, set per star in Blender.
export function twinkling(src: THREE.MeshStandardMaterial) {
  const u = { uT: { value: 0 }, uOn: { value: 0 } }
  src.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
attribute vec2 aTw;
varying vec2 vTw;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vTw = aTw;`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uT;
uniform float uOn;
varying vec2 vTw;`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float tw = pow(0.5 + 0.5 * sin(uT * (0.7 + 2.0 * vTw.y) + vTw.x * 6.2831853), 2.5);
totalEmissiveRadiance *= uOn * tw;`)
  }
  src.customProgramCacheKey = () => 'ns-stars'
  return u
}

// A four-point star with fainter diagonals, for a light that twinkles.
let sparkTex: THREE.Texture | null = null
export function sparkle(color: THREE.Color, size: number) {
  if (!sparkTex) {
    const n = 256
    const c = document.createElement('canvas')
    c.width = c.height = n
    const g = c.getContext('2d')!
    const r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2)
    r.addColorStop(0, 'rgba(255,255,255,1)')
    r.addColorStop(0.08, 'rgba(255,255,255,0.6)')
    r.addColorStop(0.3, 'rgba(255,255,255,0.08)')
    r.addColorStop(1, 'rgba(255,255,255,0)')
    g.fillStyle = r
    g.fillRect(0, 0, n, n)
    g.translate(n / 2, n / 2)
    for (let k = 0; k < 8; k++) {
      const long = k % 2 === 0
      const len = long ? n / 2 : n * 0.26
      const w = long ? 3.2 : 2
      const ray = g.createLinearGradient(0, 0, len, 0)
      ray.addColorStop(0, `rgba(255,255,255,${long ? 1 : 0.55})`)
      ray.addColorStop(1, 'rgba(255,255,255,0)')
      g.fillStyle = ray
      g.beginPath()
      g.moveTo(0, -w)
      g.lineTo(len, 0)
      g.lineTo(0, w)
      g.fill()
      g.rotate(Math.PI / 4)
    }
    sparkTex = new THREE.CanvasTexture(c)
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: sparkTex, color, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, toneMapped: false }))
  s.scale.setScalar(size)
  s.renderOrder = 4
  return s
}

export function remap(model: THREE.Object3D, byName: Record<string, THREE.Material>) {
  const swap = (s: THREE.Material) => byName[s.name] ?? s
  model.traverse((n) => {
    const m = n as THREE.Mesh
    if (m.isMesh) m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
  })
}

// The logo's soft glow is its PNG's alpha falloff; the colour channels are a
// bleed, so the alpha is copied into a greyscale map for alphaMap to read.
let zgGlow: THREE.Texture | null = null
function zenoglyphsGlow() {
  if (zgGlow) return zgGlow
  const n = 1024
  const c = document.createElement('canvas')
  c.width = c.height = n
  const tex = new THREE.CanvasTexture(c)
  const img = new Image()
  img.onload = () => {
    const g = c.getContext('2d', { willReadFrequently: true })!
    g.drawImage(img, 0, 0, n, n)
    const d = g.getImageData(0, 0, n, n)
    for (let i = 0; i < d.data.length; i += 4) {
      const a = d.data[i + 3]
      d.data[i] = d.data[i + 1] = d.data[i + 2] = a
      d.data[i + 3] = 255
    }
    g.putImageData(d, 0, 0)
    tex.needsUpdate = true
  }
  img.src = 'refs/zenoglyphs/logo.png'
  zgGlow = tex
  return tex
}

// Draws a material on along the Z's stroke: the top bar left to right, the
// diagonal down to the left, the bottom bar left to right, in the logo's own
// pixels (2048 px art, strokes 173 px wide, centred on the canvas).
export function drawOn(src: THREE.Material, key: string, edge: THREE.Color) {
  const u = { uS: { value: 0 }, uEdge: { value: edge } }
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
varying vec2 vL;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vL = vec2(position.x, -position.z) * (1065.0 / 2.0);`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uS;
uniform vec3 uEdge;
varying vec2 vL;
float zStroke(vec2 p) {
  if (p.y > 360.5) return p.x + 532.5;
  if (p.y < -360.5) return 979.0 + 1263.0 + p.x + 446.5;
  return 979.0 + (893.0 - p.x - p.y) * 0.70710678;
}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
float zs = zStroke(vL);
if (zs > uS) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight += uEdge * smoothstep(60.0, 0.0, uS - zs) * step(uS, 3300.0);
#include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => key
  return { m, u }
}

export const zenoglyphsLogo: ModelDef = {
  id: 'zenoglyphs',
  family: 'zenoglyphs',
  faithful: true,
  toneMapped: false,
  name: 'Zenoglyphs',
  line: 'The Zenoglyphs mark, modelled in Blender: the Z draws on stroke by stroke, the bar slides across it and the glow comes up.',
  from: 'New',
  ref: 'refs/zenoglyphs/logo.png',
  build() {
    const g = glb('models/zenoglyphs.glb')
    const model = g.scene.clone(true)
    // The face is the logo's flat green, emitted at its own value under a
    // light clear coat; the viewer turns tone mapping off for this model so
    // the green comes out as drawn.
    const face = new THREE.MeshPhysicalMaterial({ color: 0x000000, emissive: 0x67e646, emissiveIntensity: 1, roughness: 0.6, specularIntensity: 0.1, clearcoat: 0.12, clearcoatRoughness: 0.3, envMapIntensity: 0.1 })
    const side = new THREE.MeshStandardMaterial({ color: 0x2c8a1c, emissive: 0x1f6a12, emissiveIntensity: 0.45, roughness: 0.35, metalness: 0.1 })
    const back = new THREE.MeshStandardMaterial({ color: 0x0a170a, metalness: 0.5, roughness: 0.4 })
    const edge = new THREE.Color(0xeaffd8).multiplyScalar(1.2)
    const zFace = drawOn(face, 'zg-face', edge)
    const zSide = drawOn(side, 'zg-side', edge)
    const zBack = drawOn(back, 'zg-back', edge)
    const plain: Record<string, THREE.Material> = { M_Face: face, M_Side: side, M_Back: back }
    const drawn: Record<string, THREE.Material> = { M_Face: zFace.m, M_Side: zSide.m, M_Back: zBack.m }
    model.traverse((n) => {
      const m = n as THREE.Mesh
      if (!m.isMesh) return
      const inZ = n.name === 'Z' || n.parent?.name === 'Z'
      const map = inZ ? drawn : plain
      const swap = (x: THREE.Material) => map[x.name] ?? x
      m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
    })
    const glowMat = new THREE.MeshBasicMaterial({ color: 0x67e646, alphaMap: zenoglyphsGlow(), transparent: true, depthWrite: false, opacity: 0 })
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(2048 * (2 / 1065), 2048 * (2 / 1065)), glowMat)
    glow.position.z = -0.13
    glow.userData.noBounds = true
    const wrap = new THREE.Group()
    wrap.add(glow, model)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        model.visible = time > 0
        const f = time * 30
        const s = -40 + 3360 * ease((f - 4) / 42)
        zFace.u.uS.value = zSide.u.uS.value = zBack.u.uS.value = s
        glowMat.opacity = 0.9 * ease((f - 66) / 24)
        wrap.rotation.y = Math.sin(t * 0.5) * 0.28 * settled
        wrap.rotation.x = Math.sin(t * 0.33) * 0.05 * settled
      },
    }
  },
}

export const nightsky: ModelDef = {
  id: 'nightsky',
  family: 'nightsky',
  faithful: true,
  name: 'Night sky',
  line: 'The night sky avatar as a medallion, modelled in Blender: the rim sweeps in, then the sun grows out from its centre and the flare lights.',
  from: 'New',
  ref: 'refs/nightsky/avatar.png',
  toneMapped: false,
  build() {
    const g = glb('models/nightsky.glb')
    const model = g.scene.clone(true)
    const orange = new THREE.Color(0xff6a0a)
    const lit = (color: number, emissive: THREE.Color | number, ei: number, rough = 0.35) =>
      new THREE.MeshStandardMaterial({ color, emissive, emissiveIntensity: ei, roughness: rough, metalness: 0 })
    const halo = sweepLit(lit(0x2a1000, orange, 1.6), 'ns-halo', new THREE.Color(0xffd0a0).multiplyScalar(3))
    const edge = lit(0x2a1000, orange, 0)
    const corona = new THREE.MeshStandardMaterial({ color: 0x24a812, emissive: 0x2fc812, emissiveIntensity: 0.3, roughness: 0.8, metalness: 0, envMapIntensity: 0.04 })
    // The whole sun spawns from its centre behind one front: moon, collar,
    // tongues, in that order as the front runs outward.
    const front = new THREE.Color(0xd8ffc0).multiplyScalar(1.2)
    const around = growOut(corona, 'ns-corona', front, 0.32)
    const moonGrow = growOut(new THREE.MeshPhysicalMaterial({ color: 0x000000, metalness: 0, roughness: 0.18, specularIntensity: 0.06, envMapIntensity: 0.02 }), 'ns-moon', front)
    const edgeGrow = growOut(edge, 'ns-edge', front)
    const grows = [around, moonGrow, edgeGrow]
    const flare = lit(0xff6a10, 0xff6000, 0.9)
    const starMat = lit(0x000000, orange, 2.8)
    const starTw = twinkling(starMat)
    remap(model, {
      M_Space: new THREE.MeshPhysicalMaterial({ color: 0x000000, metalness: 0, roughness: 0.5, specularIntensity: 0.08, envMapIntensity: 0.02 }),
      M_Ring: new THREE.MeshStandardMaterial({ color: 0x5ad845, emissive: 0x3aa830, emissiveIntensity: 0.15, roughness: 0.5, metalness: 0, envMapIntensity: 0.15 }),
      M_Halo: halo.m,
      M_Corona: around.m,
      M_CoronaBase: around.m,
      M_Moon: moonGrow.m,
      M_MoonEdge: edgeGrow.m,
      M_Flare: flare,
    })
    const tongues: THREE.Object3D[] = []
    let flareNode: THREE.Object3D | null = null
    model.traverse((n) => {
      if (n.name.startsWith('Tongue_')) tongues.push(n)
      if (n.name === 'Flare') flareNode = n
      const k = /^Stars_(\d)/.exec(n.name)
      if (k && (n as THREE.Mesh).isMesh) {
        const m = n as THREE.Mesh
        m.material = starMat
        if (m.geometry.attributes.uv) m.geometry.setAttribute('aTw', m.geometry.attributes.uv)
      }
    })
    const flareGlow = haloSprite(orange, 0.32)
    const flareWide = haloSprite(new THREE.Color(0xff8a20), 0.6)
    for (const sp of [flareGlow, flareWide]) sp.material.depthTest = false
    flareWide.renderOrder = flareGlow.renderOrder = 3
    const spark = sparkle(new THREE.Color(0xffa050), 0.4)
    const coronaGlow = haloSprite(new THREE.Color(0x3cff3c), 2.6)
    coronaGlow.position.z = -0.12
    const wrap = new THREE.Group()
    wrap.add(coronaGlow, model, flareGlow, flareWide, spark)
    // The flare's glows skip the depth test to lie over the corona, so they
    // would show through the plate from behind; they fade as the face turns away.
    const face = new THREE.Vector3()
    const toCam = new THREE.Vector3()
    for (const sp of [flareGlow, flareWide, spark]) {
      sp.onBeforeRender = (_r, _s, cam) => {
        face.set(0, 0, 1).transformDirection(wrap.matrixWorld)
        sp.getWorldPosition(toCam)
        toCam.subVectors(cam.position, toCam).normalize()
        sp.material.opacity *= THREE.MathUtils.smoothstep(face.dot(toCam), 0.05, 0.3)
      }
    }
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations), 1.2)
    const p = new THREE.Vector3()
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        model.visible = time > 0
        const f = time * 30
        halo.u.uA.value = ease((f - 26) / 40)
        const r = 1.15 * ease((f - 48) / 52)
        starTw.uT.value = t
        starTw.uOn.value = ease((f - 18) / 40)
        const breathe = settled
        model.updateWorldMatrix(true, false)
        for (const gr of grows) {
          gr.u.uRootInv.value.copy(model.matrixWorld).invert()
          gr.u.uR.value = r
        }
        edgeGrow.m.emissiveIntensity = 0.8 * ease((r - 0.3) / 0.08)
        tongues.forEach((n, i) => n.scale.setScalar(1 + 0.03 * breathe * Math.sin(t * 1.4 + i * 0.9)))
        around.m.emissiveIntensity = 0.3 + 0.03 * Math.sin(t * 1.1) * breathe
        const fl = flareNode as THREE.Object3D | null
        if (fl) {
          fl.getWorldPosition(p)
          wrap.worldToLocal(p)
          const on = Math.min(1, fl.scale.x)
          flareGlow.position.copy(p)
          flareWide.position.copy(p)
          const n = (Math.sin(t * 4.7) + 0.6 * Math.sin(t * 7.9 + 1.3) + 0.4 * Math.sin(t * 12.1 + 2.1)) / 2
          const tw = Math.max(0.05, 0.6 + 0.4 * n)
          flareGlow.material.opacity = 0.24 * on * (0.7 + 0.4 * tw)
          flareWide.material.opacity = 0.025 * on * (0.8 + 0.3 * tw)
          flare.emissiveIntensity = 0.9 * (0.7 + 0.4 * tw)
          spark.position.copy(p)
          spark.scale.setScalar((0.05 + 0.08 * tw * tw) * Math.min(1, fl.scale.x))
          spark.material.rotation = t * 0.12 + 0.12 * Math.sin(t * 2.7)
          spark.material.opacity = on * (0.04 + 0.12 * tw)
        }
        coronaGlow.material.opacity = 0.015 * ease((f - 70) / 30)
        wrap.rotation.y = Math.sin(t * 0.45) * 0.38 * settled
        wrap.rotation.x = Math.sin(t * 0.31) * 0.08 * settled
      },
    }
  },
}

export const BRAND: ModelDef[] = [zenoglyphsLogo, nightsky]
