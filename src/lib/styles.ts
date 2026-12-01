import * as THREE from 'three'
import { MeshSurfaceSampler } from 'three/examples/jsm/math/MeshSurfaceSampler.js'
import { C, dotTexture } from './kit'
import { AURORA, auroraMaterial } from './aurora'
import type { Built, BuildOpts, ModelDef } from '../models/types'

export const shared = { time: { value: 0 } }

export interface Style {
  id: string
  name: string
  well: string
  opts: () => BuildOpts
  fov?: number
  el?: number
  apply?: (root: THREE.Object3D, o: BuildOpts) => void
}

const greenOpts = () => ({ accent: C.green.clone(), second: C.blue.clone() })

function meshes(root: THREE.Object3D) {
  const out: THREE.Mesh[] = []
  root.traverse((o) => {
    if ((o as THREE.Mesh).isMesh) out.push(o as THREE.Mesh)
  })
  return out
}

function isGlow(m: THREE.Material | THREE.Material[]) {
  return !Array.isArray(m) && m.userData.glow === true
}

function carry(from: THREE.Material, to: THREE.Material) {
  if (from.onBeforeCompile !== THREE.Material.prototype.onBeforeCompile) {
    to.onBeforeCompile = from.onBeforeCompile
    to.customProgramCacheKey = from.customProgramCacheKey.bind(from)
  }
  to.side = from.side
  return to
}

function remap(root: THREE.Object3D, fn: (m: THREE.Material, mesh: THREE.Mesh) => THREE.Material | null) {
  const cache = new Map<THREE.Material, THREE.Material>()
  for (const mesh of meshes(root)) {
    const one = (m: THREE.Material) => {
      if (m.userData.glow) return m
      if (!cache.has(m)) cache.set(m, carry(m, fn(m, mesh) ?? m))
      return cache.get(m)!
    }
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(one) : one(mesh.material)
  }
}

function recolorGlow(root: THREE.Object3D, color: THREE.Color) {
  root.traverse((o) => {
    if ((o as THREE.PointLight).isPointLight) (o as THREE.PointLight).color.copy(color)
  })
}

const holoVert = /* glsl */ `
varying vec3 vN; varying vec3 vV; varying float vY;
void main(){
  vec4 mv = modelViewMatrix * vec4(position,1.0);
  vN = normalize(normalMatrix * normal); vV = -mv.xyz;
  vY = (modelMatrix * vec4(position,1.0)).y;
  gl_Position = projectionMatrix * mv;
}`
const holoFrag = /* glsl */ `
uniform vec3 uColor; uniform float uTime;
varying vec3 vN; varying vec3 vV; varying float vY;
void main(){
  float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.2);
  float scan = smoothstep(0.6, 1.0, sin(vY * 70.0 - uTime * 3.0));
  float band = smoothstep(0.96, 1.0, sin(vY * 3.0 - uTime * 1.5));
  gl_FragColor = vec4(uColor * (0.06 + f * 1.5 + scan * 0.12 + band * 0.5), 1.0);
}`

function hologram(color: THREE.Color) {
  return new THREE.ShaderMaterial({
    uniforms: { uColor: { value: color }, uTime: shared.time },
    vertexShader: holoVert,
    fragmentShader: holoFrag,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
    toneMapped: false,
  })
}

function edges(root: THREE.Object3D, color: THREE.Color, fill: number) {
  const line = new THREE.LineBasicMaterial({ color, toneMapped: false })
  line.userData.glow = true
  const solid = new THREE.MeshBasicMaterial({ color: fill, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 })
  for (const mesh of meshes(root)) {
    if (isGlow(mesh.material)) continue
    const e = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 24), line)
    mesh.add(e)
    const src = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material
    mesh.material = carry(src, solid.clone())
  }
}

function toonGradient() {
  const d = new Uint8Array([60, 150, 255])
  const t = new THREE.DataTexture(d, 3, 1, THREE.RedFormat)
  t.minFilter = t.magFilter = THREE.NearestFilter
  t.needsUpdate = true
  return t
}

function outline(root: THREE.Object3D) {
  const ink = new THREE.MeshBasicMaterial({ color: 0x050607, side: THREE.BackSide })
  ink.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace(
      '#include <begin_vertex>',
      '#include <begin_vertex>\ntransformed += normal * 0.018;',
    )
  }
  for (const mesh of meshes(root)) {
    if (isGlow(mesh.material) || !mesh.geometry.attributes.normal) continue
    const hull = new THREE.Mesh(mesh.geometry, ink)
    mesh.add(hull)
  }
}

function dust(root: THREE.Object3D, o: BuildOpts) {
  root.updateMatrixWorld(true)
  for (const mesh of meshes(root)) {
    const glowy = isGlow(mesh.material)
    const g = mesh.geometry
    if (!g.attributes.position || !g.attributes.normal) continue
    g.computeBoundingBox()
    const size = g.boundingBox!.getSize(new THREE.Vector3())
    const s = mesh.getWorldScale(new THREE.Vector3())
    const area = (size.x * s.x * size.y * s.y + size.y * s.y * size.z * s.z + size.x * s.x * size.z * s.z) * 2
    const n = Math.min(9000, Math.max(40, Math.floor(area * (glowy ? 2600 : 1400))))
    const sampler = new MeshSurfaceSampler(mesh).build()
    const pos = new Float32Array(n * 3)
    const col = new Float32Array(n * 3)
    const p = new THREE.Vector3()
    const tint = new THREE.Color()
    for (let i = 0; i < n; i++) {
      sampler.sample(p)
      pos.set([p.x, p.y, p.z], i * 3)
      tint.copy(glowy ? o.accent : o.second).lerp(C.ink, glowy ? 0 : Math.random() * 0.5)
      if (!glowy && Math.random() < 0.08) tint.copy(o.accent)
      col.set([tint.r, tint.g, tint.b], i * 3)
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3))
    const pts = new THREE.Points(
      geo,
      new THREE.PointsMaterial({
        size: glowy ? 0.035 : 0.022,
        map: dotTexture(),
        vertexColors: true,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        toneMapped: false,
      }),
    )
    mesh.add(pts)
    mesh.material = new THREE.MeshBasicMaterial({ visible: false })
  }
}

export const STYLES: Style[] = [
  { id: 'original', name: 'Original', well: '#07090a', opts: greenOpts },
  {
    id: 'quasar',
    name: 'Quasar',
    well: '#05070c',
    opts: () => ({ accent: new THREE.Color('#2f8bff'), second: C.green.clone() }),
    apply: (root) =>
      remap(root, (m) => {
        const c = m.clone() as THREE.MeshStandardMaterial
        if (c.color) c.color.lerp(new THREE.Color('#0a1530'), 0.5)
        return c
      }),
  },
  {
    id: 'hologram',
    name: 'Hologram',
    well: '#020607',
    opts: () => ({ accent: new THREE.Color('#5cffc0'), second: new THREE.Color('#1fb6ff') }),
    apply: (root, o) => remap(root, () => hologram(o.second)),
  },
  {
    id: 'blueprint',
    name: 'Blueprint',
    well: '#061226',
    opts: () => ({ accent: new THREE.Color('#ffffff'), second: new THREE.Color('#7fb4ff') }),
    apply: (root, o) => edges(root, o.second, 0x061226),
  },
  {
    id: 'gold',
    name: 'Gold',
    well: '#0b0906',
    opts: () => ({ accent: new THREE.Color('#ffd27a'), second: new THREE.Color('#ff9d2e') }),
    apply: (root) =>
      remap(root, (m) => {
        const src = m as THREE.MeshStandardMaterial
        return new THREE.MeshPhysicalMaterial({
          color: '#d4a64a',
          metalness: 1,
          roughness: 0.22,
          clearcoat: 0.6,
          map: src.map ?? null,
          bumpMap: src.bumpMap ?? null,
          bumpScale: src.bumpScale ?? 1,
        })
      }),
  },
  {
    id: 'glass',
    name: 'Glass',
    well: '#06090a',
    opts: greenOpts,
    apply: (root) =>
      remap(
        root,
        () =>
          new THREE.MeshPhysicalMaterial({
            color: '#dff7ea',
            metalness: 0,
            roughness: 0.04,
            transmission: 1,
            thickness: 0.6,
            ior: 1.45,
            attenuationColor: new THREE.Color('#7bf0a8'),
            attenuationDistance: 1.4,
            clearcoat: 1,
          }),
      ),
  },
  {
    id: 'clay',
    name: 'Clay',
    well: '#c9d0cc',
    opts: greenOpts,
    apply: (root) =>
      remap(root, () => new THREE.MeshStandardMaterial({ color: '#eef1ef', roughness: 0.92, metalness: 0 })),
  },
  {
    id: 'toon',
    name: 'Toon',
    well: '#0d1f18',
    opts: () => ({ accent: new THREE.Color('#b6ff3b'), second: new THREE.Color('#ff5fa2') }),
    apply: (root) => {
      const grad = toonGradient()
      const palette = ['#1fd17a', '#0c8f57', '#e9fff2', '#173d2e']
      let i = 0
      remap(root, () => new THREE.MeshToonMaterial({ color: palette[i++ % palette.length], gradientMap: grad }))
      outline(root)
    },
  },
  {
    id: 'iso',
    name: 'Iso',
    well: '#eceeed',
    fov: 9,
    el: 0.6,
    opts: () => ({ accent: AURORA.green.clone(), second: AURORA.blue.clone() }),
    apply: (root) => {
      remap(root, (m) => {
        const src = m as THREE.MeshStandardMaterial
        if (src.transparent && src.opacity < 0.5)
          return new THREE.MeshStandardMaterial({ color: '#dfe7e2', transparent: true, opacity: 0.4, roughness: 0.2, depthWrite: false })
        return new THREE.MeshStandardMaterial({ color: '#161616', roughness: 0.6, metalness: 0.15, map: src.map ?? null })
      })
      for (const mesh of meshes(root)) {
        const m = mesh.material as THREE.Material
        if (!Array.isArray(m) && m.userData.glow && m.blending === THREE.AdditiveBlending) mesh.visible = false
      }
      root.traverse((o) => {
        if ((o as THREE.Sprite).isSprite || (o as THREE.Points).isPoints) {
          const pm = (o as THREE.Points).material as THREE.Material
          pm.blending = THREE.NormalBlending
        }
      })
    },
  },
  {
    id: 'aurora',
    name: 'Aurora',
    well: '#06060a',
    opts: () => ({ accent: AURORA.green.clone(), second: AURORA.pink.clone() }),
    apply: (root) => auroraGlow(root),
  },
  {
    id: 'stardust',
    name: 'Stardust',
    well: '#030405',
    opts: () => ({ accent: C.greenHi.clone(), second: new THREE.Color('#3aa0ff') }),
    apply: (root, o) => dust(root, o),
  },
]

function auroraGlow(root: THREE.Object3D) {
  const mats = new Map<THREE.Material, THREE.Material>()
  for (const mesh of meshes(root)) {
    const one = (m: THREE.Material) => {
      if (!m.userData.glow || !(m as THREE.MeshBasicMaterial).isMeshBasicMaterial) return m
      if (!mats.has(m)) {
        const b = m as THREE.MeshBasicMaterial
        const a = auroraMaterial('y', 1.6, 1.5, b.transparent ? b.opacity : 1)
        if (b.blending === THREE.AdditiveBlending) {
          a.blending = THREE.AdditiveBlending
          a.transparent = true
          a.depthWrite = false
        }
        a.side = b.side
        // Models tint their glows every frame through .color; the aurora
        // shader ignores it, but the property has to be there to write to.
        Object.assign(a, { color: b.color.clone() })
        mats.set(m, a)
      }
      return mats.get(m)!
    }
    mesh.material = Array.isArray(mesh.material) ? mesh.material.map(one) : one(mesh.material)
  }
}

export function buildStyled(def: ModelDef, style: Style): Built {
  const o = style.opts()
  const b = def.build(o)
  b.tick(0, 0)
  style.apply?.(b.root, o)
  recolorGlow(b.root, o.accent)
  return b
}
