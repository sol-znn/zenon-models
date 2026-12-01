import * as THREE from 'three'
import { C, glow } from '../../lib/kit'
import { assemblyClock, clipsDuration, glb, makeWipe, player, wiped } from '../../lib/glb'
import { ease } from '../brand'
import type { BuildOpts, ModelDef } from '../types'

export const GLB_FILES: string[] = ['models/znn-coin.glb', 'models/qsr-coin.glb']

// The pair is built by blender/coin.py from the mainnet bridge's token icons.
// The marks carry the icon's gradient in their vertex colours; the face emits
// it, so with tone mapping off it comes out as the icon draws it. A style
// with its own accent tints the mark with that instead.
function struck(token: 'znn' | 'qsr', o: BuildOpts) {
  const g = glb(`models/${token}-coin.glb`)
  const model = g.scene.clone(true)
  const own = o.accent.equals(C.green)
  const tone = own ? new THREE.Color(token === 'znn' ? 0x55d335 : 0x2350dc) : o.accent.clone()
  const edge = new THREE.Color(token === 'znn' ? 0xd9ffc9 : 0xcbd8ff).multiplyScalar(0.9)
  const dir = token === 'znn' ? 1 : -1
  const wipe = makeWipe(new THREE.Vector3(dir, -0.6, 0), edge)
  const face = new THREE.MeshPhysicalMaterial({ color: 0x000000, emissive: own ? 0xffffff : tone, emissiveIntensity: 1, vertexColors: own, roughness: 0.6, specularIntensity: 0.12, envMapIntensity: 0.06 })
  const side = new THREE.MeshStandardMaterial({ color: own ? 0xffffff : tone, vertexColors: own, emissive: own ? 0xffffff : tone, emissiveIntensity: 0.22, metalness: 0.35, roughness: 0.3 })
  const tint = (m: THREE.Material, key: string) => {
    const w = wiped(m, wipe, `${token}-coin-${key}-${own}`)
    if (!own) return w
    const base = w.onBeforeCompile
    w.onBeforeCompile = (sh, r) => {
      base.call(w, sh, r)
      sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance *= vColor.rgb;`)
    }
    return w
  }
  const byName: Record<string, THREE.Material> = {
    M_Body: new THREE.MeshStandardMaterial({ color: 0x1a1a1a, metalness: 1.0, roughness: 0.4, envMapIntensity: 0.6 }),
    M_Rim: new THREE.MeshPhysicalMaterial({ color: 0x303030, metalness: 0.92, roughness: 0.3, clearcoat: 0.3, clearcoatRoughness: 0.2, envMapIntensity: 0.6 }),
    M_Cut: glow(tone, 1.0),
    M_Face: tint(face, 'face'),
    M_Side: tint(side, 'side'),
  }
  const swap = (s: THREE.Material) => byName[s.name] ?? s
  model.traverse((n) => {
    const m = n as THREE.Mesh
    if (m.isMesh) m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
  })
  const play = player(model, g.animations)
  const clock = assemblyClock(clipsDuration(g.animations))
  const lit = byName.M_Face as THREE.MeshPhysicalMaterial
  // The collar's cut ends glow while the arcs fly and go dark as they close,
  // so no hairline of colour shows through the seams of the finished rim.
  const cut = byName.M_Cut as THREE.MeshBasicMaterial
  const dark = new THREE.Color(0x2a2a2a)
  return {
    root: model,
    tick(t: number) {
      const { time, settled } = clock(t)
      play(time)
      model.updateMatrixWorld(true)
      wipe.uRootInv.value.copy(model.matrixWorld).invert()
      // The marks rise out of the field over frames 72 to 92; the wipe runs
      // across them a frame behind, so face on they draw on instead of
      // appearing whole.
      const f = time * 30 + 1
      wipe.uIn.value = -0.9 + 2.1 * ease((f - 71) / 22)
      cut.color.copy(tone).lerp(dark, ease((f - 66) / 12))
      lit.emissiveIntensity = 1 - 0.06 * settled * (0.5 + 0.5 * Math.sin(t * 1.6))
    },
  }
}

export const znnCoin: ModelDef = {
  id: 'znn-coin',
  family: 'znn',
  name: 'ZNN coin',
  line: 'The ZNN token icon struck as a coin in Blender: the planchet lands, the reeded collar closes, the ZN rises.',
  from: 'Zenon',
  ref: 'refs/coins/znn.png',
  toneMapped: false,
  build: (o) => struck('znn', o),
}

export const qsrCoin: ModelDef = {
  id: 'qsr-coin',
  family: 'qsr',
  name: 'QSR coin',
  line: 'The QSR token icon struck as a coin in Blender, the ZNN coin mirrored: the planchet lands, the collar closes, the Q rises.',
  from: 'Zenon',
  ref: 'refs/coins/qsr.png',
  toneMapped: false,
  build: (o) => struck('qsr', o),
}
