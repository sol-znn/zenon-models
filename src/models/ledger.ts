import * as THREE from 'three'
import { glow, hexShape, obsidian, tag } from '../lib/kit'
import type { ModelDef } from './types'

function momentumTile(accent: THREE.Color) {
  const g = new THREE.ExtrudeGeometry(hexShape(0.42, Math.PI / 6), {
    depth: 0.14,
    bevelEnabled: true,
    bevelThickness: 0.025,
    bevelSize: 0.025,
    bevelSegments: 2,
  })
  g.center()
  const tile = new THREE.Mesh(g, obsidian({ color: 0x0f1413 }))
  const edge = new THREE.LineSegments(
    new THREE.EdgesGeometry(g, 30),
    tag(new THREE.LineBasicMaterial({ color: accent, toneMapped: false })),
  )
  tile.add(edge)
  const core = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.2, 6), glow(accent, 1.2))
  core.rotation.x = Math.PI / 2
  tile.add(core)
  return tile
}

export const momentumChain: ModelDef = {
  id: 'momentum-chain',
  family: 'ledger',
  name: 'Momentum chain',
  line: 'Momentums landing one after another, each linked to the last.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const N = 7
    const gap = 0.62
    const tiles: THREE.Mesh[] = []
    const links: THREE.Mesh[] = []
    const linkMat = glow(o.accent, 0.9)
    for (let i = 0; i < N; i++) {
      const t = momentumTile(o.accent)
      root.add(t)
      tiles.push(t)
      const l = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, gap - 0.18, 6), linkMat)
      l.rotation.x = Math.PI / 2
      root.add(l)
      links.push(l)
    }
    const period = 1.6
    return {
      root,
      tick(t) {
        const phase = (t % period) / period
        for (let i = 0; i < N; i++) {
          const k = i - phase
          const z = (k - (N - 1) / 2) * gap
          const tile = tiles[i]
          let y = Math.sin(k * 0.9) * 0.08
          let s = 1
          if (i === N - 1) {
            const land = Math.min(1, phase * 2.2)
            const e = 1 - Math.pow(1 - land, 3)
            y += (1 - e) * 1.4
            s = 0.4 + 0.6 * e
          }
          if (i === 0) s = Math.max(0, 1 - phase * 1.4)
          tile.position.set(Math.cos(k * 0.5) * 0.12, y, z)
          tile.rotation.set(0, 0, k * 0.08)
          tile.scale.setScalar(Math.max(0.001, s))
          const l = links[i]
          l.visible = i < N - 1 && !(i === N - 2 && phase < 0.45)
          l.position.set(tile.position.x, y, z + gap / 2)
        }
        root.rotation.y = -0.9 + Math.sin(t * 0.2) * 0.15
      },
    }
  },
}
