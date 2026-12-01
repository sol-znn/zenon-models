import * as THREE from 'three'
import { glow, halo } from '../lib/kit'
import { assemblyClock, clipsDuration, glb, makeWipe, player, wiped, type Wipe } from '../lib/glb'
import type { ModelDef } from './types'

const ease = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x))

// The faithful Pillar's materials, by the names its Blender scripts give them
// (blender/pillar.py, blender/pillar-kit.py), so every Pillar variant baked
// from the kit wears the same metal, glass and greens.
export function pillarSkin(o: { accent: THREE.Color; second: THREE.Color }) {
  const core = glow(o.accent, 1.6)
  const ring = glow(o.accent, 1.3)
  const slit = glow(o.accent, 0.8)
  const slit2 = glow(o.second, 0.8)
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x35604a, emissive: o.accent, emissiveIntensity: 0.1, metalness: 0, roughness: 0.05, transparent: true, opacity: 0.4, depthWrite: false, clearcoat: 1 })
  const byName: Record<string, THREE.Material> = {
    M_Panel: new THREE.MeshPhysicalMaterial({ color: 0x343d3b, metalness: 0.55, roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.12 }),
    M_PanelMid: new THREE.MeshPhysicalMaterial({ color: 0x48514f, metalness: 0.6, roughness: 0.34, clearcoat: 0.5 }),
    M_Post: new THREE.MeshStandardMaterial({ color: 0x1b2120, metalness: 0.85, roughness: 0.3 }),
    M_Trim: new THREE.MeshStandardMaterial({ color: 0x59625f, metalness: 0.9, roughness: 0.2 }),
    M_Inner: new THREE.MeshStandardMaterial({ color: 0x060808, metalness: 0.1, roughness: 0.8 }),
    M_Cage: new THREE.MeshStandardMaterial({ color: 0x3c4543, metalness: 0.75, roughness: 0.28 }),
    M_Core: core,
    M_Ring: ring,
    M_Slit: slit,
    M_Slit2: slit2,
    M_Glass: glass,
  }
  return { byName, core, ring, slit, slit2, glass }
}

// Tapered and stepped variants turn faces up to the room environment's
// ceiling lights, which the square Pillar never does, and their tops flare
// white through the bloom. They take less of the environment and a softer
// clearcoat, so they read as the same dark metal.
export function shade(byName: Record<string, THREE.Material>) {
  for (const k of ['M_Panel', 'M_PanelMid', 'M_Trim']) {
    const m = byName[k] as THREE.MeshPhysicalMaterial
    m.envMapIntensity = k === 'M_Trim' ? 0.5 : 0.4
    if (m.isMeshPhysicalMaterial) m.clearcoatRoughness = 0.35
  }
}

// Clones a baked GLB, swaps its materials by name and returns the named
// nodes the caller animates on top of the clip.
export function pillarModel(url: string, byName: Record<string, THREE.Material>, glass?: THREE.Material) {
  const g = glb(url)
  const model = g.scene.clone(true)
  const nodes = new Map<string, THREE.Object3D>()
  const swap = (s: THREE.Material) => byName[s.name] ?? s
  model.traverse((n) => {
    nodes.set(n.name, n)
    const m = n as THREE.Mesh
    if (!m.isMesh) return
    m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
    const mats = Array.isArray(m.material) ? m.material : [m.material]
    if (glass && mats.includes(glass)) m.renderOrder = 2
  })
  return { model, nodes, play: player(model, g.animations), duration: clipsDuration(g.animations) }
}

// AnimationMixer only writes a property when its sampled value changes, so
// while a clip holds its last frame an idle offset added with += would pile
// up frame on frame. Offsets go through here: undo() takes the last ones off
// before the clip is played, nudge() adds this frame's.
export function nudges() {
  const done: [THREE.Object3D, number, number][] = []
  return {
    undo() {
      for (const [n, dy, dr] of done) {
        n.position.y -= dy
        n.rotation.y -= dr
      }
      done.length = 0
    },
    nudge(n: THREE.Object3D, dy: number, dr = 0) {
      n.position.y += dy
      n.rotation.y += dr
      done.push([n, dy, dr])
    },
  }
}

export function rootWipe(w: Wipe, model: THREE.Object3D) {
  model.updateWorldMatrix(true, false)
  w.uRootInv.value.copy(model.matrixWorld).invert()
}

export const pillar: ModelDef = {
  id: 'pillar-cage',
  family: 'pillar',
  name: 'Cage',
  line: 'The Syrius Pillar caught mid-assembly, modelled in Blender: struts draw up, the crown closes round the core.',
  from: 'Syrius',
  ref: 'refs/syrius-pillar.png',
  build(o) {
    const skin = pillarSkin(o)
    // The box's strut skin is drawn on from the bottom with a green front.
    const wipe = makeWipe(new THREE.Vector3(0, 1, 0), o.accent.clone().multiplyScalar(2.2))
    skin.byName.M_Strut = wiped(skin.byName.M_Cage, wipe, 'pillar-cage-strut')
    const { model, nodes, play, duration } = pillarModel('models/pillar-cage.glb', skin.byName)
    const cores = ['Core', 'Core_1', 'Core_2'].map((n) => nodes.get(n)).filter((n): n is THREE.Object3D => !!n)
    const glowSprite = halo(o.accent, 1.3, 0.3)
    model.add(glowSprite)
    const light = new THREE.PointLight(o.accent, 0, 2.4, 1.6)
    model.add(light)
    model.position.y = -1.5
    const wrap = new THREE.Group()
    wrap.add(model)
    const clock = assemblyClock(duration)
    const idle = nudges()
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        idle.undo()
        play(time)
        const f = time * 30
        wipe.uIn.value = -0.1 + 1.9 * ease((f - 34) / 62)
        rootWipe(wipe, model)
        cores.forEach((c, i) => idle.nudge(c, 0, Math.sin(t * (0.7 + i * 0.2) + i) * 0.9 * settled))
        const p = 1.3 + Math.sin(t * 2.2) * 0.35
        skin.core.color.copy(o.accent).multiplyScalar(p)
        skin.slit.color.copy(o.accent).multiplyScalar(0.7 + 0.2 * Math.sin(t * 2.2 + 1))
        if (cores[0]) {
          glowSprite.position.copy(cores[0].position)
          light.position.copy(cores[0].position)
        }
        const lit = ease((f - 20) / 20)
        glowSprite.material.opacity = (0.16 + 0.08 * p) * lit
        light.intensity = 1.4 * p * lit
      },
    }
  },
}
