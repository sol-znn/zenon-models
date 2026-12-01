import * as THREE from 'three'
import { NOISE_GLSL, glow, halo, obsidian, tag } from '../../lib/kit'
import { assemblyClock, clipsDuration, glb, player } from '../../lib/glb'
import { remap } from '../brand'
import type { ModelDef } from '../types'

export const GLB_FILES: string[] = ['models/ledger-lattice.glb', 'models/ledger-dag.glb']

// Frames are stored over this scale in each link's UV v (blender/ledger_common.py).
const START = 400

export type Drawn = {
  uF: { value: number }
  uT: { value: number }
  uPulse: { value: number }
}

// Draws a link on along its own length. Each vertex carries u along the link
// and, in v, the frame its drawing starts, baked in Blender, so one material
// serves every link and the order lives with the geometry. The front glows
// while it moves; once built, uPulse sends glints along the links.
export function drawn<T extends THREE.Material>(src: T, key: string, dur: number, edge: THREE.Color) {
  const u: Drawn & { uDur: { value: number }; uEdge: { value: THREE.Color } } = {
    uF: { value: -1 },
    uT: { value: 0 },
    uPulse: { value: 0 },
    uDur: { value: dur },
    uEdge: { value: edge },
  }
  const m = src.clone() as T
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
      .replace('#include <opaque_fragment>', `outgoingLight += uEdge * smoothstep(0.1, 0.0, lk - vLk.x) * step(lk, 0.999);
outgoingLight += uEdge * 0.6 * uPulse * pow(max(0.0, sin((vLk.x * 1.5 - uT * 0.45 + fract(vLk.y * 0.6180339)) * 6.2831853)), 40.0);
#include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => `drawn-${key}`
  return { m, u }
}

// A fine grain over a solid, in its own space, so parts that share a mesh
// share a pattern and nothing swims as the model turns.
export function grained<T extends THREE.Material>(src: T, key: string, amount = 0.18, scale = 40) {
  const m = src
  m.onBeforeCompile = (sh) => {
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
float gr = zfbm(vGp * ${scale.toFixed(1)}) * 0.75 + 0.25 * zn(vGp * ${(scale * 6).toFixed(1)});
diffuseColor.rgb *= 1.0 + ${amount.toFixed(3)} * (gr - 0.5) * 2.0;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor * (0.8 + 0.4 * gr), 0.04, 1.0);`)
  }
  m.customProgramCacheKey = () => `grain-${key}`
  return m
}

export const lattice: ModelDef = {
  id: 'lattice',
  faithful: true,
  family: 'ledger',
  name: 'Dual ledger',
  line: 'Account chains round the momentum chain, modelled in Blender: momentums drop down the shaft, the blocks they confirm drop down their chains and tie in.',
  from: 'New',
  build(o) {
    const g = glb('models/ledger-lattice.glb')
    const model = g.scene.clone(true)
    const edge = o.accent.clone().lerp(new THREE.Color(1, 1, 1), 0.4).multiplyScalar(0.55)
    const blueEdge = o.second.clone().lerp(new THREE.Color(1, 1, 1), 0.4).multiplyScalar(0.55)
    const steel = () => new THREE.MeshStandardMaterial({ color: 0x3a4442, metalness: 0.85, roughness: 0.3 })
    const shaft = drawn(steel(), 'dl-shaft', 10, edge)
    const chain = drawn(steel(), 'dl-chain', 10, blueEdge)
    const ties = drawn(tag(new THREE.MeshBasicMaterial({ color: o.second.clone().multiplyScalar(0.7) })), 'dl-tie', 14, blueEdge)
    const all = [shaft, chain, ties]
    remap(model, {
      M_Plate: grained(obsidian({ color: 0x0d1111, roughness: 0.2, envMapIntensity: 0.3, clearcoat: 0.4, clearcoatRoughness: 0.3 }), 'dl-plate', 0.22, 50),
      M_Seam: glow(o.accent, 0.8),
      M_Collar: grained(new THREE.MeshStandardMaterial({ color: 0x3c4646, metalness: 0.9, roughness: 0.22, envMapIntensity: 0.3 }), 'dl-collar', 0.15, 80),
      M_Plinth: grained(new THREE.MeshPhysicalMaterial({ color: 0x1a1e1e, metalness: 0.7, roughness: 0.34, clearcoat: 0.5, clearcoatRoughness: 0.2, envMapIntensity: 0.3 }), 'dl-plinth', 0.22, 30),
      M_Block: grained(obsidian({ color: 0x10161a, roughness: 0.36, envMapIntensity: 0.3, clearcoat: 0.4, clearcoatRoughness: 0.3 }), 'dl-block', 0.25, 60),
      M_Slot: glow(o.second, 0.85),
      M_Shaft: shaft.m,
      M_Chain: chain.m,
      M_Tie: ties.m,
    })
    const core = halo(o.accent, 2.2, 0)
    const wrap = new THREE.Group()
    wrap.add(core, model)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        for (const d of all) {
          d.u.uF.value = f
          d.u.uT.value = t
        }
        ties.u.uPulse.value = settled
        core.material.opacity = 0.07 * Math.min(1, Math.max(0, (f - 20) / 60))
        wrap.rotation.y = Math.sin(t * 0.35) * 0.35 * settled
      },
    }
  },
}
