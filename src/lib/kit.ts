import * as THREE from 'three'

export const C = {
  green: new THREE.Color('#00d557'),
  greenHi: new THREE.Color('#7bf06c'),
  teal: new THREE.Color('#00b98a'),
  blue: new THREE.Color('#0061eb'),
  cyan: new THREE.Color('#1fb6ff'),
  pink: new THREE.Color('#f91690'),
  ink: new THREE.Color('#0b0d0e'),
}

export function rng(seed: number) {
  let s = seed >>> 0
  return () => {
    s = (s + 0x6d2b79f5) >>> 0
    let t = s
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function obsidian(opts: Partial<THREE.MeshPhysicalMaterialParameters> = {}) {
  return new THREE.MeshPhysicalMaterial({
    color: 0x0e1111,
    metalness: 0.55,
    roughness: 0.22,
    clearcoat: 1,
    clearcoatRoughness: 0.08,
    ...opts,
  })
}

export function gunmetal(opts: Partial<THREE.MeshStandardMaterialParameters> = {}) {
  return new THREE.MeshStandardMaterial({ color: 0x2a2f31, metalness: 0.85, roughness: 0.35, ...opts })
}

export function glow(color: THREE.Color | number | string, intensity = 1) {
  const m = new THREE.MeshBasicMaterial({ color, toneMapped: false })
  m.color.multiplyScalar(intensity)
  m.userData.glow = true
  return m
}

export function additive(color: THREE.Color | number | string, opacity = 1) {
  return tag(new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    toneMapped: false,
  }))
}

export function tag<T extends THREE.Material>(m: T): T {
  m.userData.glow = true
  return m
}

let dotTex: THREE.Texture | null = null
export function dotTexture() {
  if (dotTex) return dotTex
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const g = c.getContext('2d')!
  const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32)
  grd.addColorStop(0, 'rgba(255,255,255,1)')
  grd.addColorStop(0.25, 'rgba(255,255,255,.65)')
  grd.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = grd
  g.fillRect(0, 0, 64, 64)
  dotTex = new THREE.CanvasTexture(c)
  dotTex.colorSpace = THREE.SRGBColorSpace
  return dotTex
}

export function points(positions: Float32Array, colors: Float32Array, size: number) {
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  g.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  const m = new THREE.PointsMaterial({
    size,
    map: dotTexture(),
    vertexColors: true,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    sizeAttenuation: true,
    toneMapped: false,
  })
  return new THREE.Points(g, m)
}

export function halo(color: THREE.Color, scale: number, opacity = 0.6) {
  const s = new THREE.Sprite(
    new THREE.SpriteMaterial({
      map: dotTexture(),
      color,
      transparent: true,
      opacity,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    }),
  )
  s.scale.setScalar(scale)
  return s
}

export function rod(a: THREE.Vector3, b: THREE.Vector3, r: number, mat: THREE.Material, sides = 6) {
  const d = new THREE.Vector3().subVectors(b, a)
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, d.length(), sides, 1), mat)
  m.position.copy(a).addScaledVector(d, 0.5)
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())
  return m
}

export function hexPrism(radius: number, height: number, mat: THREE.Material) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, height, 6, 1), mat)
  return m
}

export function hexShape(r: number, rot = 0) {
  const s = new THREE.Shape()
  for (let i = 0; i < 6; i++) {
    const a = rot + (i * Math.PI) / 3
    const p = [Math.cos(a) * r, Math.sin(a) * r] as const
    if (i === 0) s.moveTo(...p)
    else s.lineTo(...p)
  }
  s.closePath()
  return s
}

export const NOISE_GLSL = /* glsl */ `
float zh(vec3 p){p=fract(p*0.3183099+.1);p*=17.0;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float zn(vec3 x){vec3 i=floor(x);vec3 f=fract(x);f=f*f*(3.0-2.0*f);
return mix(mix(mix(zh(i),zh(i+vec3(1,0,0)),f.x),mix(zh(i+vec3(0,1,0)),zh(i+vec3(1,1,0)),f.x),f.y),
mix(mix(zh(i+vec3(0,0,1)),zh(i+vec3(1,0,1)),f.x),mix(zh(i+vec3(0,1,1)),zh(i+vec3(1,1,1)),f.x),f.y),f.z);}
float zfbm(vec3 p){float v=0.0;float a=.5;for(int i=0;i<4;i++){v+=a*zn(p);p*=2.03;a*=.5;}return v;}
`
