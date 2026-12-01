import * as THREE from 'three'

export const ZN_W = 48
export const ZN_H = 77
export const ZN_OUTER: [number, number][] = [
  [0, 0], [47.98, 0], [47.98, 9.3], [15.75, 29.93], [48, 29.93], [48, 77], [39.47, 77],
  [8.37, 52.86], [8.37, 77], [0, 77], [0, 28.63], [30.87, 9.43], [0, 9.43],
]
export const ZN_HOLE: [number, number][] = [[39.47, 39.3], [39.48, 64.46], [8.37, 39.33]]

export function znShape(height = 2) {
  const k = height / ZN_H
  const v = ([x, y]: [number, number]) => new THREE.Vector2((x - ZN_W / 2) * k, (ZN_H / 2 - y) * k)
  const s = new THREE.Shape(ZN_OUTER.map(v))
  s.holes.push(new THREE.Path(ZN_HOLE.map(v)))
  return s
}

export function drawZn(g: CanvasRenderingContext2D, cx: number, cy: number, height: number) {
  const k = height / ZN_H
  g.save()
  g.translate(cx - (ZN_W / 2) * k, cy - height / 2)
  g.scale(k, k)
  g.beginPath()
  ZN_OUTER.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)))
  g.closePath()
  ZN_HOLE.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)))
  g.closePath()
  g.fill('evenodd')
  g.restore()
}

export function znSegments(height = 2) {
  const k = height / ZN_H
  const out: THREE.Vector3[] = []
  for (const loop of [ZN_OUTER, ZN_HOLE]) {
    for (let i = 0; i < loop.length; i++) {
      const [x0, y0] = loop[i]
      const [x1, y1] = loop[(i + 1) % loop.length]
      out.push(new THREE.Vector3((x0 - ZN_W / 2) * k, (ZN_H / 2 - y0) * k, 0), new THREE.Vector3((x1 - ZN_W / 2) * k, (ZN_H / 2 - y1) * k, 0))
    }
  }
  return out
}
