import * as THREE from 'three'
import { glow, halo, hexShape, obsidian } from '../lib/kit'
import type { ModelDef } from './types'

export const pillarSigil: ModelDef = {
  id: 'pillar-sigil',
  family: 'pillar',
  name: 'Pillar sigil',
  line: 'The Syrius Pillars icon in 3D: a hex gem over three stacked chevrons.',
  from: 'Syrius',
  build(o) {
    const root = new THREE.Group()
    const gem = new THREE.Mesh(
      new THREE.CylinderGeometry(0.42, 0.42, 0.7, 6, 1),
      new THREE.MeshPhysicalMaterial({ color: o.accent, emissive: o.accent, emissiveIntensity: 0.5, roughness: 0.05, transmission: 0.5, thickness: 0.5, clearcoat: 1 }),
    )
    gem.position.y = 0.95
    root.add(gem)
    const tiers: THREE.Mesh[] = []
    const plate = obsidian({ color: 0x0d1110 })
    const edge = glow(o.accent, 1)
    for (let i = 0; i < 3; i++) {
      const shape = hexShape(0.62, Math.PI / 6)
      shape.holes.push(new THREE.Path(hexShape(0.44, Math.PI / 6).getPoints().reverse()))
      const g = new THREE.ExtrudeGeometry(shape, { depth: i === 2 ? 0.2 : 0.12, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 2 })
      g.rotateX(-Math.PI / 2)
      const m = new THREE.Mesh(g, plate)
      m.position.y = 0.2 - i * 0.32
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.64, 0.012, 4, 6), edge)
      rim.rotation.x = Math.PI / 2
      rim.rotation.z = Math.PI / 6
      rim.position.y = 0.02
      m.add(rim)
      root.add(m)
      tiers.push(m)
    }
    const l = new THREE.PointLight(o.accent, 3, 3)
    l.position.y = 0.95
    const hh = halo(o.accent, 1.8, 0.3)
    hh.position.y = 0.95
    root.add(l, hh)
    root.position.y = -0.2
    return {
      root,
      tick(t) {
        gem.rotation.y = t * 0.6
        gem.position.y = 0.95 + Math.sin(t * 1.4) * 0.06
        tiers.forEach((m, i) => {
          m.rotation.y = Math.sin(t * 0.5 + i * 0.6) * 0.3
          m.position.y = 0.2 - i * 0.32 + Math.sin(t * 1.4 - i * 0.5) * 0.025
        })
      },
    }
  },
}
