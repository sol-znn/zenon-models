import * as THREE from 'three'
import { glow, gunmetal, halo, hexShape, obsidian, tag } from '../../lib/kit'
import type { ModelDef } from '../types'
import { nudges, pillarModel, pillarSkin, rootWipe, shade } from '../pillar'
import { assemblyClock, makeWipe, wiped } from '../../lib/glb'
import { ease } from '../brand'

const crystal: ModelDef = {
  id: 'pillar-crystal',
  family: 'pillar',
  name: 'Crystal',
  line: 'The opening frame of the Syrius Pillar: a hex crystal hanging point down over its gem.',
  from: 'Syrius',
  ref: 'refs/syrius-pillar-early.png',
  build(o) {
    const root = new THREE.Group()
    const prof = [
      new THREE.Vector2(0, -1.15),
      new THREE.Vector2(0.48, -0.25),
      new THREE.Vector2(0.52, 0.55),
      new THREE.Vector2(0.4, 0.9),
      new THREE.Vector2(0, 0.95),
    ]
    const g = new THREE.LatheGeometry(prof, 6)
    g.computeVertexNormals()
    const mat = new THREE.MeshPhysicalMaterial({ color: 0x5f6d6c, metalness: 0.4, roughness: 0.32, clearcoat: 1, flatShading: true })
    const body = new THREE.Mesh(g, mat)
    body.position.y = 0.7
    root.add(body)
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(g, 20), tag(new THREE.LineBasicMaterial({ color: o.accent, transparent: true, opacity: 0.35, toneMapped: false })))
    body.add(edges)
    const gemMat = glow(o.accent, 1.3)
    const gem = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.42, 6), gemMat)
    gem.position.y = -1.05
    root.add(gem)
    const hh = halo(o.accent, 1.3, 0.5)
    hh.position.y = -1.05
    root.add(hh)
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.05, 0.5, 6, 1, true), glow(o.accent, 0.6))
    beam.position.y = -0.55
    root.add(beam)
    return {
      root,
      tick(t) {
        body.rotation.y = t * 0.35
        body.position.y = 0.7 + Math.sin(t * 1.2) * 0.07
        gem.rotation.y = -t * 0.9
        gemMat.color.copy(o.accent).multiplyScalar(1.1 + Math.sin(t * 2.4) * 0.35)
        beam.scale.y = 0.6 + Math.sin(t * 1.2) * 0.25
      },
    }
  },
}

const obelisk: ModelDef = {
  id: 'pillar-obelisk',
  family: 'pillar',
  name: 'Obelisk',
  line: 'A hex obelisk in floating segments, modelled in Blender, light leaking through every seam.',
  from: 'New',
  build(o) {
    const skin = pillarSkin(o)
    // The core and its seam discs are drawn up from the plinth.
    const wipe = makeWipe(new THREE.Vector3(0, 1, 0), o.accent.clone().multiplyScalar(2.2))
    const core = wiped(skin.core, wipe, 'pillar-obelisk-core')
    const seam = wiped(skin.slit, wipe, 'pillar-obelisk-seam')
    skin.byName.M_Core = core
    skin.byName.M_Slit = seam
    const { model, nodes, play, duration } = pillarModel('models/pillar-obelisk.glb', skin.byName, skin.glass)
    shade(skin.byName)
    const segs: THREE.Object3D[] = []
    for (let i = 0; nodes.has(`Seg_${i}`); i++) segs.push(nodes.get(`Seg_${i}`)!)
    const gem = nodes.get('Gem')
    const glowSprite = halo(o.accent, 0.7, 0.3)
    model.add(glowSprite)
    model.position.y = -1.75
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
        wipe.uIn.value = -0.1 + 3.25 * ease((f - 26) / 46)
        rootWipe(wipe, model)
        segs.forEach((n, i) => idle.nudge(n, Math.sin(t * 1.3 - i * 0.6) * 0.012 * settled))
        const p = 1.3 + Math.sin(t * 2.2) * 0.3
        core.color.copy(o.accent).multiplyScalar(p)
        seam.color.copy(o.accent).multiplyScalar(0.75 + 0.25 * Math.sin(t * 2.2 + 0.8))
        if (gem) {
          idle.nudge(gem, 0, Math.sin(t * 0.8) * 1.2 * settled)
          glowSprite.position.copy(gem.position)
          glowSprite.material.opacity = 0.25 * ease((f - 130) / 12) * (p / 1.3)
        }
      },
    }
  },
}

const colonnade: ModelDef = {
  id: 'pillar-colonnade',
  family: 'pillar',
  name: 'Colonnade',
  line: 'Six hex columns stand guard while the momentum core rises between them.',
  from: 'New',
  build(o) {
    const root = new THREE.Group()
    const col = obsidian({ color: 0x111515 })
    const trim = glow(o.accent, 1)
    const cols: THREE.Group[] = []
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2
      const g = new THREE.Group()
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, 1.9, 6), col)
      shaft.position.y = 0.95
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.15, 0.1, 6), col)
      cap.position.y = 1.95
      const band = new THREE.Mesh(new THREE.CylinderGeometry(0.145, 0.145, 0.03, 6), trim)
      band.position.y = 1.7
      g.add(shaft, cap, band)
      g.position.set(Math.cos(a) * 1.1, 0, Math.sin(a) * 1.1)
      root.add(g)
      cols.push(g)
    }
    const floor = new THREE.Mesh(new THREE.ExtrudeGeometry(hexShape(1.45, 0), { depth: 0.1, bevelEnabled: false }), gunmetal({ color: 0x151a19 }))
    floor.rotation.x = -Math.PI / 2
    root.add(floor)
    const inlay = new THREE.Mesh(new THREE.RingGeometry(0.5, 0.53, 6, 1), glow(o.accent, 0.9))
    inlay.rotation.x = -Math.PI / 2
    inlay.position.y = 0.11
    root.add(inlay)
    const coreMat = glow(o.accent, 1.4)
    const core = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.5, 6), coreMat)
    root.add(core)
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1.1, 0.008, 4, 6), glow(o.second, 1.2))
    ring.rotation.x = Math.PI / 2
    root.add(ring)
    const h = halo(o.accent, 1.6, 0.4)
    root.add(h)
    root.position.y = -1
    const wrap = new THREE.Group()
    wrap.add(root)
    return {
      root: wrap,
      tick(t) {
        const y = 0.5 + ((t * 0.35) % 1) * 1.3
        core.position.y = 0.45 + Math.sin(t * 0.8) * 0.35 + 0.5
        h.position.copy(core.position)
        core.rotation.y = t
        ring.position.y = y
        ring.material.opacity = 1
        coreMat.color.copy(o.accent).multiplyScalar(1.2 + Math.sin(t * 2) * 0.3)
        cols.forEach((c, i) => (c.position.y = Math.max(0, Math.sin(t * 1.4 - i * 1.05)) * 0.06))
        wrap.rotation.y = t * 0.12
      },
    }
  },
}

const monument: ModelDef = {
  id: 'pillar-monument',
  family: 'pillar',
  name: 'Monument',
  line: 'A heavy hex tower of plates, each lit at its edge, modelled in Blender, a gem hovering in its cradle.',
  from: 'New',
  build(o) {
    const skin = pillarSkin(o)
    // The spine is drawn up from the plinth before the plates drop onto it.
    const wipe = makeWipe(new THREE.Vector3(0, 1, 0), o.accent.clone().multiplyScalar(2.2))
    shade(skin.byName)
    skin.byName.M_Inner = wiped(skin.byName.M_Inner, wipe, 'pillar-monument-spine')
    // A glass gem with a lit core reads as cut stone only if the glass is
    // more solid than the Pillar's crown glass.
    const gemGlass = skin.glass.clone()
    gemGlass.opacity = 0.55
    gemGlass.emissiveIntensity = 0.25
    skin.byName.M_Glass = gemGlass
    const { model, nodes, play, duration } = pillarModel('models/pillar-monument.glb', skin.byName, gemGlass)
    const plates: THREE.Object3D[] = []
    for (let i = 0; nodes.has(`Plate_${i}`); i++) plates.push(nodes.get(`Plate_${i}`)!)
    const gem = [nodes.get('Gem'), nodes.get('GemCore')].filter((n): n is THREE.Object3D => !!n)
    const ring = nodes.get('Ring')
    const glowSprite = halo(o.accent, 1.1, 0.35)
    model.add(glowSprite)
    model.position.y = -1.6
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
        wipe.uIn.value = -0.1 + 2.5 * ease((f - 14) / 34)
        rootWipe(wipe, model)
        plates.forEach((p, i) => idle.nudge(p, 0, Math.sin(t * 0.6 - i * 0.35) * 0.06 * settled))
        const bob = Math.sin(t * 1.5) * 0.04 * settled
        gem.forEach((g) => idle.nudge(g, bob, Math.sin(t * 0.8) * 1.2 * settled))
        if (ring) idle.nudge(ring, Math.sin(t * 1.5 - 0.8) * 0.03 * settled)
        const p = 1.3 + Math.sin(t * 2.2) * 0.3
        skin.core.color.copy(o.accent).multiplyScalar(p)
        skin.ring.color.copy(o.accent).multiplyScalar(1.1 + Math.sin(t * 2.2 + 1) * 0.2 * settled)
        if (gem[0]) {
          glowSprite.position.copy(gem[0].position)
          glowSprite.material.opacity = 0.3 * ease((f - 130) / 16) * (p / 1.3)
        }
      },
    }
  },
}

export const DESIGNS: ModelDef[] = [crystal, obelisk, colonnade, monument]
