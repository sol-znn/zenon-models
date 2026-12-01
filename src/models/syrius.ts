import * as THREE from 'three'
import { glow, halo, obsidian, rng } from '../lib/kit'
import { holed } from './sentinel'
import { assemblyClock, clipsDuration, glb, makeWipe, playback, player, wiped } from '../lib/glb'
import type { ModelDef } from './types'

export const GLBS = ['models/pillar.glb', 'models/sentinel.glb', 'models/zts.glb', 'models/znn-logo.glb', 'models/znn-neon.glb','models/zenoglyphs.glb', 'models/nightsky.glb']

export const syriusPillar: ModelDef = {
  id: 'pillar',
  family: 'pillar',
  faithful: true,
  name: 'Pillar',
  line: 'The Syrius Pillar, modelled in Blender: the core lands, the shell flies in through its cage, the rings drop.',
  from: 'Syrius',
  ref: 'refs/syrius-pillar/f082.png',
  build(o) {
    const g = glb('models/pillar.glb')
    const model = g.scene.clone(true)
    const core = glow(o.accent, 1.6)
    const ring = glow(o.accent, 1.3)
    const slit = glow(o.accent, 0.8)
    const skin: Record<string, THREE.Material> = {
      M_Panel: new THREE.MeshPhysicalMaterial({ color: 0x343d3b, metalness: 0.55, roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.12 }),
      M_PanelMid: new THREE.MeshPhysicalMaterial({ color: 0x48514f, metalness: 0.6, roughness: 0.34, clearcoat: 0.5 }),
      M_Post: new THREE.MeshStandardMaterial({ color: 0x1b2120, metalness: 0.85, roughness: 0.3 }),
      M_Trim: new THREE.MeshStandardMaterial({ color: 0x59625f, metalness: 0.9, roughness: 0.2 }),
      M_Inner: new THREE.MeshStandardMaterial({ color: 0x060808, metalness: 0.1, roughness: 0.8 }),
      M_Cage: new THREE.MeshStandardMaterial({ color: 0x3c4543, metalness: 0.75, roughness: 0.28 }),
    }
    const glassMat = new THREE.MeshPhysicalMaterial({ color: 0x35604a, emissive: o.accent, emissiveIntensity: 0.1, metalness: 0, roughness: 0.05, transparent: true, opacity: 0.4, depthWrite: false, clearcoat: 1 })
    const byName: Record<string, THREE.Material> = { ...skin, M_Core: core, M_Ring: ring, M_Slit: slit, M_Glass: glassMat }
    const swap = (src: THREE.Material) => byName[src.name] ?? src
    const rings: THREE.Object3D[] = []
    let coreObj: THREE.Object3D | null = null
    model.traverse((n) => {
      const m = n as THREE.Mesh
      if (!m.isMesh) return
      m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
      const mats = Array.isArray(m.material) ? m.material : [m.material]
      if (mats.includes(glassMat)) m.renderOrder = 2
      if (n.name === 'Core') coreObj = n
    })
    model.traverse((n) => {
      if (n.name.startsWith('Ring_')) rings.push(n)
    })
    // The cage is wiped on from the bottom and dissolved upward behind the
    // landing panels, with a green edge on each front, as in the Syrius clip.
    const wipe = { uIn: { value: 0 }, uOut: { value: 0 }, uMin: { value: 0 }, uMax: { value: 1 }, uEdge: { value: o.accent.clone().multiplyScalar(2.2) } }
    let cage: THREE.Mesh | null = null
    model.traverse((n) => {
      if (n.name === 'Cage' && (n as THREE.Mesh).isMesh) cage = n as THREE.Mesh
    })
    const cageMesh = cage as THREE.Mesh | null
    if (cageMesh) {
      cageMesh.geometry.computeBoundingBox()
      wipe.uMin.value = cageMesh.geometry.boundingBox!.min.y
      wipe.uMax.value = cageMesh.geometry.boundingBox!.max.y
      const m = (cageMesh.material as THREE.Material).clone()
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, wipe)
        sh.vertexShader = sh.vertexShader
          .replace('#include <common>', `#include <common>
uniform float uMin;
uniform float uMax;
varying float vH;`)
          .replace('#include <begin_vertex>', `#include <begin_vertex>
vH = (position.y - uMin) / (uMax - uMin);`)
        sh.fragmentShader = sh.fragmentShader
          .replace('#include <common>', `#include <common>
uniform float uIn;
uniform float uOut;
uniform vec3 uEdge;
varying float vH;`)
          .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
if (vH > uIn || vH < uOut) discard;`)
          .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
totalEmissiveRadiance += uEdge * (smoothstep(0.05, 0.0, uIn - vH) + smoothstep(0.05, 0.0, vH - uOut));`)
      }
      m.customProgramCacheKey = () => 'pillar-cage-wipe'
      cageMesh.material = m
    }
    const glowSprite = halo(o.accent, 1.4, 0.35)
    model.add(glowSprite)
    model.position.y = -1.3
    const wrap = new THREE.Group()
    wrap.add(model)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    let lastTime = 0
    // The mixer only writes a property when its sampled value changes, so a
    // held clip leaves the last bob in place; take it off before playing.
    const bob = rings.map(() => 0)
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        rings.forEach((r, i) => (r.position.y -= bob[i]))
        play(time)
        if (cageMesh) {
          const f = time * 30
          wipe.uIn.value = -0.08 + 1.16 * ease((f - 36) / 44)
          wipe.uOut.value = -0.08 + 1.16 * ease((f - 70) / 72)
          cageMesh.visible = time >= lastTime && wipe.uIn.value > 0 && wipe.uOut.value < 1.05
        }
        lastTime = time
        rings.forEach((r, i) => {
          bob[i] = Math.sin(t * 1.6 - i * 0.7) * 0.025 * settled
          r.position.y += bob[i]
        })
        if (coreObj) glowSprite.position.copy((coreObj as THREE.Object3D).position)
        const p = 1.3 + Math.sin(t * 2.2) * 0.35
        core.color.copy(o.accent).multiplyScalar(p)
        ring.color.copy(o.accent).multiplyScalar(1.1 + Math.sin(t * 2.2 + 1) * 0.25 * settled)
        glowSprite.material.opacity = 0.2 + 0.12 * p * (coreObj ? (coreObj as THREE.Object3D).scale.x : 1)
        wrap.rotation.y = Math.PI / 4 + t * 0.2
      },
    }
  },
}

const ease = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x))

let mottle: THREE.Texture | null = null
function mottleMap() {
  if (mottle) return mottle
  const n = 256
  const c = document.createElement('canvas')
  c.width = c.height = n
  const g = c.getContext('2d')!
  g.fillStyle = '#9a9a9a'
  g.fillRect(0, 0, n, n)
  const r = rng(7)
  for (let i = 0; i < 900; i++) {
    const v = 120 + Math.floor(r() * 90)
    g.fillStyle = `rgba(${v},${v},${v},0.18)`
    g.beginPath()
    g.arc(r() * n, r() * n, 4 + r() * 22, 0, Math.PI * 2)
    g.fill()
  }
  mottle = new THREE.CanvasTexture(c)
  mottle.wrapS = mottle.wrapT = THREE.RepeatWrapping
  mottle.repeat.set(3, 2)
  return mottle
}

export const syriusSentinel: ModelDef = {
  id: 'sentinel',
  family: 'sentinel',
  faithful: true,
  name: 'Sentinel',
  line: 'The Syrius Sentinel, modelled in Blender: tiles close into a dark sphere, the ribs rise, the lens lights and follows you.',
  from: 'Syrius',
  ref: 'refs/syrius-sentinel/f068.png',
  build(o) {
    const g = glb('models/sentinel.glb')
    const model = g.scene.clone(true)
    const lensMat = glow(o.accent, 1.5)
    const coreMat = glow(o.accent, 1.4)
    const rough = mottleMap()
    const shell = new THREE.MeshPhysicalMaterial({ color: 0x2b3130, metalness: 0.7, roughness: 0.42, roughnessMap: rough, clearcoat: 0.3, clearcoatRoughness: 0.6 })
    const metal = new THREE.MeshPhysicalMaterial({ color: 0x353c3a, metalness: 0.8, roughness: 0.3, roughnessMap: rough, clearcoat: 0.4 })
    const bright = new THREE.MeshStandardMaterial({ color: 0x5a6462, metalness: 0.95, roughness: 0.22 })
    const groove = new THREE.MeshStandardMaterial({ color: 0x030404, metalness: 0.3, roughness: 0.7 })
    const glass = new THREE.MeshPhysicalMaterial({ color: 0x0c1a12, metalness: 0, roughness: 0.03, transparent: true, opacity: 0.35, clearcoat: 1, depthWrite: false })
    // The shell and everything on it are wiped on from the back of the eye
    // to the front, under the tiles, so nothing pops into view.
    const wipe = makeWipe(new THREE.Vector3(0, 0, 1), o.accent.clone().multiplyScalar(2.4))
    const skin: Record<string, THREE.Material> = {
      M_Shell: wiped(shell, wipe, 'sentinel-shell'),
      M_Rib: wiped(shell, wipe, 'sentinel-shell'),
      M_Cap: wiped(metal, wipe, 'sentinel-metal'),
      M_Bezel: wiped(bright, wipe, 'sentinel-bright'),
      M_Bolt: wiped(bright, wipe, 'sentinel-bright'),
      M_Groove: wiped(groove, wipe, 'sentinel-groove'),
      M_Glass: wiped(glass, wipe, 'sentinel-glass'),
      M_Tile: new THREE.MeshPhysicalMaterial({ color: 0x1d2322, metalness: 0.75, roughness: 0.25, clearcoat: 0.7 }),
      M_TileEdge: glow(o.accent, 1.1),
      M_Lens: lensMat,
      M_Core: coreMat,
    }
    skin.M_Lens = wiped(lensMat, wipe, 'sentinel-lens')
    let lens: THREE.Object3D | null = null
    let hook: THREE.Mesh | null = null
    const tiles: THREE.Object3D[] = []
    const swap = (src: THREE.Material) => skin[src.name] ?? src
    model.traverse((n) => {
      const m = n as THREE.Mesh
      if (n.name.startsWith('Tile_') && n.parent === model) tiles.push(n)
      if (!m.isMesh) return
      m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
      if (n.name === 'LensGlass') m.renderOrder = 2
      if (n.name === 'Lens' || n.parent?.name === 'Lens') lens = n.name === 'Lens' ? n : n.parent
      if (n.name === 'Shell') hook = m
    })

    const time = { value: 0 }
    const blobMat = holed(obsidian({ side: THREE.DoubleSide, color: 0x0a0d0d, roughness: 0.15, metalness: 0.3, envMapIntensity: 0.6, transparent: true }), 0.5, 2.2, time)
    const blob = new THREE.Mesh(new THREE.SphereGeometry(1.03, 96, 72), blobMat)
    model.add(blob)
    const coreHalo = halo(o.accent, 1.6, 0.4)
    model.add(coreHalo)
    const lensHalo = halo(o.accent, 0.55, 0.4)
    model.add(lensHalo)

    // The eye turns toward whichever camera draws it, so it watches the
    // viewer in the gallery orbit and under the viewer's orbit controls.
    const cam = new THREE.Vector3(0, 0, 10)
    const hooked = hook as THREE.Mesh | null
    if (hooked) hooked.onBeforeRender = (_r, _s, camera) => cam.setFromMatrixPosition(camera.matrixWorld)

    const eye = new THREE.Group()
    eye.add(model)
    const wrap = new THREE.Group()
    wrap.add(eye)
    const play = player(model, g.animations)
    const dur = clipsDuration(g.animations)
    const clock = assemblyClock(dur)
    const local = new THREE.Vector3()
    return {
      root: wrap,
      tick(t, dt) {
        const { time: c, settled } = clock(t)
        play(c)
        time.value = t
        const f = c * 30
        wipe.uIn.value = -1.15 + 2.3 * ease((f - 76) / 34)
        model.updateWorldMatrix(true, false)
        wipe.uRootInv.value.copy(model.matrixWorld).invert()
        for (const tl of tiles) tl.visible = tl.position.lengthSq() < 9
        const grow = ease((f - 8) / 30)
        const fade = 1 - ease((f - 70) / 20)
        blob.visible = grow * fade > 0.01
        blob.scale.setScalar(0.3 + 0.7 * grow)
        blobMat.opacity = grow * fade
        coreHalo.material.opacity = 0.35 * ease(f / 12) * (1 - ease((f - 88) / 12))
        const lp = 1.2 + Math.sin(t * 2) * 0.3
        ;(skin.M_Lens as THREE.MeshBasicMaterial).color.copy(o.accent).multiplyScalar(lp)
        coreMat.color.copy(o.accent).multiplyScalar(1.4 + Math.sin(t * 3) * 0.3)
        lensHalo.position.set(0, 0, 1.02)
        lensHalo.material.opacity = 0.45 * ease((f - 124) / 14) * (lp / 1.2)
        ;(skin.M_Lens as THREE.MeshBasicMaterial).color.multiplyScalar(0.15 + 0.85 * ease((f - 118) / 16))

        wrap.updateWorldMatrix(true, false)
        local.copy(cam)
        wrap.worldToLocal(local)
        const roam = playback.hold ? 0 : 1
        const yaw = Math.atan2(local.x, local.z) + roam * (0.42 + Math.sin(t * 0.43) * 0.22 + Math.sin(t * 1.1) * 0.06)
        const pitch = -Math.atan2(local.y, Math.hypot(local.x, local.z)) + roam * (0.12 + Math.sin(t * 0.61 + 1) * 0.1)
        const k = 1 - Math.exp(-Math.min(dt, 0.1) * 3)
        eye.rotation.y += (THREE.MathUtils.euclideanModulo(yaw - eye.rotation.y + Math.PI, Math.PI * 2) - Math.PI) * k
        eye.rotation.x += (pitch - eye.rotation.x) * k
        wrap.rotation.y = Math.sin((c / dur) * Math.PI) * 0.7 * (1 - settled)
      },
    }
  },
}

export const syriusZts: ModelDef = {
  id: 'zts',
  family: 'zts',
  faithful: true,
  name: 'ZTS token',
  line: 'The Syrius token coin, modelled in Blender: shards sweep in with green broken edges, close into a machined face, and the letters land.',
  from: 'Syrius',
  ref: 'refs/syrius-zts/f045.png',
  build(o) {
    const g = glb('models/zts.glb')
    const model = g.scene.clone(true)
    const metal = (color: number, rough: number) => new THREE.MeshStandardMaterial({ color, metalness: 0.62, roughness: rough })
    const byName: Record<string, THREE.Material> = {
      M_Plate: metal(0x2a2824, 0.5),
      M_Relief: metal(0x3b3833, 0.42),
      M_ReliefHi: metal(0x57534b, 0.36),
      M_Rim: new THREE.MeshPhysicalMaterial({ color: 0x0d0e0e, metalness: 0.5, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.15 }),
      M_Cut: glow(o.accent, 1.2),
      M_Ring: glow(o.accent, 1.35),
      M_Glyph: new THREE.MeshStandardMaterial({ color: o.accent, emissive: o.accent, emissiveIntensity: 0.6, metalness: 0.1, roughness: 0.35 }),
    }
    const swap = (src: THREE.Material) => byName[src.name] ?? src
    model.traverse((n) => {
      const m = n as THREE.Mesh
      if (m.isMesh) m.material = Array.isArray(m.material) ? m.material.map(swap) : swap(m.material)
    })
    const glyph = byName.M_Glyph as THREE.MeshStandardMaterial
    const wrap = new THREE.Group()
    wrap.add(model)
    const play = player(model, g.animations)
    const clock = assemblyClock(clipsDuration(g.animations))
    return {
      root: wrap,
      tick(t) {
        const { time, settled } = clock(t)
        play(time)
        glyph.emissiveIntensity = 0.55 + Math.sin(t * 2) * 0.1 * settled
        wrap.rotation.y = -0.45 + Math.sin(t * 0.45) * 0.4 * settled
        wrap.rotation.x = Math.sin(t * 0.3) * 0.08 * settled
      },
    }
  },
}
