import * as THREE from 'three'
import { glow } from '../../lib/kit'
import { assemblyClock, clipsDuration, glb, player } from '../../lib/glb'
import { ease, remap } from '../brand'
import type { ModelDef } from '../types'

export const GLB_FILES: string[] = ['models/zn-mark.glb', 'models/znn-monolith.glb', 'models/znn-voxels.glb']

// The splash face's light, measured off refs/syrius-splash-zn.jpg in the
// logo's own units: the green peaks at 207 by the mid bar's right end and
// falls to about 65 at the far corners, as 55 + 152 / (1 + (d / 26)^2). A
// stroke still in flight is 28. The front of the light spreads from the hot
// spot once every stroke has landed.
function splashFace(src: THREE.MeshPhysicalMaterial) {
  const u = {
    uR: { value: 0 },
    uHot: { value: new THREE.Vector2(45.8, 30.3) },
    uRootInv: { value: new THREE.Matrix4() },
  }
  const m = src.clone()
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
varying vec2 vS;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vec3 q = (uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz;
vS = vec2(q.x * 38.5 + 24.0, 38.5 - q.y * 38.5);`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uR;
uniform vec2 uHot;
varying vec2 vS;
float gh(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
float d = length(vS - uHot);
float v = (55.0 + 152.0 / (1.0 + d * d / 676.0)) / 255.0;
vec3 lit = pow(v, 2.2) * vec3(0.0017, 1.0, 0.009);
vec3 dim = vec3(0.0008, 0.011, 0.0008);
float grain = 1.0 + 0.05 * (gh(floor(vS * 9.0)) - 0.5);
float on = smoothstep(uR, uR - 16.0, d);
totalEmissiveRadiance = mix(dim, lit, on) * grain + vec3(0.02, 0.5, 0.06) * exp(-pow((uR - d) / 3.0, 2.0)) * step(0.5, uR) * step(uR, 95.0);`)
  }
  m.customProgramCacheKey = () => 'zn-splash-face'
  return { m, u }
}

export const znMark: ModelDef = {
  id: 'zn-mark',
  family: 'znn',
  name: 'ZN mark',
  toneMapped: false,
  line: 'The Syrius splash ZN as a lit letter: the strokes drop in, the top bar last, and it lights from inside.',
  from: 'Syrius',
  ref: 'refs/syrius-splash-zn.jpg',
  build() {
    const g = glb('models/zn-mark.glb')
    const model = g.scene.clone(true)
    const face = splashFace(new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: 0.6, envMapIntensity: 0, specularIntensity: 0 }))
    remap(model, {
      M_Face: face.m,
      M_Trim: new THREE.MeshStandardMaterial({ color: 0x0b3d10, metalness: 0.85, roughness: 0.3, envMapIntensity: 0.6 }),
      M_Return: new THREE.MeshStandardMaterial({ color: 0x0d110e, metalness: 0.8, roughness: 0.4, envMapIntensity: 0.5 }),
      M_Groove: new THREE.MeshStandardMaterial({ color: 0x020302, metalness: 0.4, roughness: 0.6 }),
      M_Back: new THREE.MeshStandardMaterial({ color: 0x080a09, metalness: 0.6, roughness: 0.5 }),
      M_Cut: glow(0x0f9a1c, 1),
    })
    const wrap = new THREE.Group()
    wrap.add(model)
    const play = player(model, g.animations)
    const dur = clipsDuration(g.animations)
    const clock = assemblyClock(dur)
    // The last stroke lands 32 frames before the clip ends; the light uses them.
    const lightAt = dur * 30 - 32
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        const f = time * 30
        face.u.uR.value = f < lightAt ? 0 : 100 * ease((f - lightAt) / 30)
        face.u.uHot.value.set(45.8 + Math.sin(t * 0.7) * 4 * settled, 30.3 + Math.sin(t * 0.43) * 6 * settled)
        model.updateWorldMatrix(true, false)
        face.u.uRootInv.value.copy(model.matrixWorld).invert()
        wrap.rotation.y = Math.sin(t * 0.5) * 0.3 * settled
        wrap.rotation.x = Math.sin(t * 0.33) * 0.05 * settled
      },
    }
  },
}
