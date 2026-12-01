import { playback } from './glb'
import * as THREE from 'three'

export const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x)
export const smooth = (x: number) => {
  const u = clamp01(x)
  return u * u * (3 - 2 * u)
}
export const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3)
export const easeIn = (x: number) => Math.pow(clamp01(x), 3)

// Canvas gradient as a texture; stop 0 is the top (or the left when wide).
export function gradientTexture(stops: [number, string][], wide = false) {
  const c = document.createElement('canvas')
  c.width = wide ? 256 : 4
  c.height = wide ? 4 : 256
  const g = c.getContext('2d')!
  const grd = wide ? g.createLinearGradient(0, 0, 256, 0) : g.createLinearGradient(0, 0, 0, 256)
  for (const [o, s] of stops) grd.addColorStop(o, s)
  g.fillStyle = grd
  g.fillRect(0, 0, c.width, c.height)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  return t
}

export function inPoly(x: number, y: number, poly: readonly (readonly [number, number])[]) {
  let inside = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i]
    const [xj, yj] = poly[j]
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside
  }
  return inside
}

// Voronoi cells of a disc: each seed's cell, clipped by the disc polygon.
export function discVoronoi(seeds: THREE.Vector2[], radius: number, sides = 64) {
  const disc: THREE.Vector2[] = []
  for (let i = 0; i < sides; i++) {
    const a = (i / sides) * Math.PI * 2
    disc.push(new THREE.Vector2(Math.cos(a) * radius, Math.sin(a) * radius))
  }
  return seeds.map((s, i) => {
    let cell = disc
    seeds.forEach((o, j) => {
      if (i === j) return
      const n = o.clone().sub(s)
      const mid = o.clone().add(s).multiplyScalar(0.5)
      const keep = (p: THREE.Vector2) => p.clone().sub(mid).dot(n) <= 0
      const out: THREE.Vector2[] = []
      for (let k = 0; k < cell.length; k++) {
        const a = cell[k]
        const b = cell[(k + 1) % cell.length]
        const ka = keep(a)
        const kb = keep(b)
        if (ka) out.push(a)
        if (ka !== kb) {
          const da = a.clone().sub(mid).dot(n)
          const db = b.clone().sub(mid).dot(n)
          out.push(a.clone().lerp(b, da / (da - db)))
        }
      }
      cell = out
    })
    return cell
  })
}

export function loop(t: number, period: number, offset = 0) {
  playback.period = Math.max(playback.period, period)
  if (playback.hold) t = 0
  return (((t + offset) % period) + period) % period
}
