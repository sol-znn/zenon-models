import * as THREE from 'three'
import { C, NOISE_GLSL, glow, halo, obsidian } from '../lib/kit'
import type { ModelDef } from './types'

export function holed(mat: THREE.MeshPhysicalMaterial, cut: number, scale: number, time: { value: number }) {
  mat.onBeforeCompile = (s) => {
    s.uniforms.uTime = time
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vObj;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;')
    s.fragmentShader = s.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>\nvarying vec3 vObj;\nuniform float uTime;\n${NOISE_GLSL}`,
      )
      .replace(
        '#include <clipping_planes_fragment>',
        `#include <clipping_planes_fragment>
        float zcut = zfbm(normalize(vObj) * ${scale.toFixed(2)} + vec3(0.0, uTime * 0.12, uTime * 0.07));
        if (zcut > ${cut.toFixed(3)}) discard;`,
      )
  }
  mat.customProgramCacheKey = () => `holed-${cut}-${scale}`
  return mat
}

export const sentinel: ModelDef = {
  id: 'sentinel-orb',
  family: 'sentinel',
  name: 'Orb',
  line: 'The organic shell from the start of the Syrius clip, held open.',
  from: 'Syrius',
  ref: 'refs/syrius-sentinel.png',
  build(o) {
    const root = new THREE.Group()
    const time = { value: 0 }

    const outer = new THREE.Mesh(
      new THREE.SphereGeometry(1, 128, 96),
      holed(obsidian({ side: THREE.DoubleSide, color: 0x050606, roughness: 0.1, metalness: 0.2, envMapIntensity: 0.5 }), 0.46, 2.0, time),
    )
    root.add(outer)

    const mid = new THREE.Mesh(
      new THREE.SphereGeometry(0.86, 96, 72),
      holed(obsidian({ side: THREE.DoubleSide, color: 0x101414, roughness: 0.35, metalness: 0.3, envMapIntensity: 0.4 }), 0.47, 2.8, time),
    )
    root.add(mid)

    const coreMat = glow(o.accent, 1)
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.28, 3), coreMat)
    root.add(core)
    const h = halo(o.accent, 2.2, 0.5)
    root.add(h)
    const light = new THREE.PointLight(o.accent, 3, 4, 1.4)
    root.add(light)

    const arcs = new THREE.Group()
    const arcMat = glow(o.accent, 1.1)
    const spans = [
      [0.15, 1.1],
      [1.55, 0.95],
      [2.85, 1.25],
      [4.45, 1.15],
    ]
    for (const [start, len] of spans) {
      const g = new THREE.TorusGeometry(1.38, 0.022, 8, 64, len)
      const m = new THREE.Mesh(g, arcMat)
      m.rotation.z = start
      arcs.add(m)
    }
    arcs.rotation.x = 1.15
    root.add(arcs)

    return {
      root,
      tick(t) {
        time.value = t
        outer.rotation.y = t * 0.15
        mid.rotation.y = -t * 0.22
        arcs.rotation.z = -t * 0.4
        arcs.rotation.y = Math.sin(t * 0.3) * 0.25
        const p = 1 + Math.sin(t * 1.7) * 0.35
        coreMat.color.copy(o.accent).multiplyScalar(p)
        light.intensity = 2.6 * p
        h.scale.setScalar(2 + p * 0.4)
      },
    }
  },
}
