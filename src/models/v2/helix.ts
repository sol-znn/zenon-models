import * as THREE from 'three'
import { dotTexture, halo, rng } from '../../lib/kit'
import { loop } from '../../lib/forms'
import type { ModelDef } from '../types'

export const GLB_FILES: string[] = []

// The helix is exact, so it is built from its formula rather than baked: two
// identical strands half a turn apart, rungs between them, dust round them.
// It slides along its axis forever. Everything repeats every turn (PITCH), and
// the slide wraps after exactly one turn, so the loop has no seam. The two
// bodies stay at the centre on their strands, so the helix runs under them.
const R = 0.5
const PITCH = 2.2
const K = (Math.PI * 2) / PITCH
const SPAN = 2.6
const PERIOD = 6
const RUNGS = 16

const BLUE = new THREE.Color(0.12, 0.16, 0.95)
const GREEN = new THREE.Color(0.1, 0.85, 0.2)
const VIOLET = new THREE.Color(0.42, 0.24, 0.95)

class Strand extends THREE.Curve<THREE.Vector3> {
  constructor(
    private phase: number,
    private x0: number,
    private x1: number,
  ) {
    super()
  }
  getPoint(u: number, out = new THREE.Vector3()) {
    const x = this.x0 + (this.x1 - this.x0) * u
    return out.set(x, R * Math.cos(K * x + this.phase), R * Math.sin(K * x + this.phase))
  }
}

// Every helix material is cut to the window in the frame of the slide: the
// front end, where new helix comes in, is drawn on at a bright edge; the back
// end fades out over most of a turn. Dust also gathers in at the front.
function windowed<T extends THREE.Material>(m: T, key: string, shift: { value: number }, gather = 0) {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uShift = shift
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform float uShift;
varying float vX;
${gather ? 'attribute vec3 aDir;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vX = position.x + uShift;
${gather ? `transformed += aDir * pow(smoothstep(${(SPAN - 0.9).toFixed(2)}, ${(SPAN + 0.2).toFixed(2)}, vX), 1.5) * ${gather.toFixed(2)};` : ''}`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying float vX;`)
      .replace('#include <opaque_fragment>', `float front = 1.0 - smoothstep(${(SPAN - 0.12).toFixed(2)}, ${SPAN.toFixed(2)}, vX);
float back = smoothstep(${(-SPAN).toFixed(2)}, ${(-SPAN + 1.8).toFixed(2)}, vX);
float edge = exp(-pow((vX - ${(SPAN - 0.16).toFixed(2)}) / 0.07, 2.0));
outgoingLight = (outgoingLight + vec3(0.9, 1.0, 0.95) * edge * ${gather ? '0.6' : '1.4'}) * front * back;
#include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => key
  return m
}

const glowing = (color: THREE.Color, opacity: number) =>
  new THREE.MeshBasicMaterial({ color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })

// A body: white hot where it faces the viewer, its colour at the rim.
function body(color: THREE.Color, key: string) {
  const m = new THREE.MeshBasicMaterial({ color, toneMapped: false })
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
varying float vFace;`)
      .replace('#include <project_vertex>', `#include <project_vertex>
vFace = abs(normalize(normalMatrix * normal).z);`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying float vFace;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
diffuseColor.rgb = mix(diffuseColor.rgb * (0.75 + 0.25 * vFace), vec3(0.88), smoothstep(0.9, 1.0, vFace));`)
  }
  m.customProgramCacheKey = () => `helix-body-${key}`
  m.userData.glow = true
  return m
}

export const helix: ModelDef = {
  id: 'helix',
  faithful: true,
  family: 'helix',
  name: 'Momentum helix',
  line: 'An endless double helix running under a blue and a green body held at its centre. New turns are drawn on at the front and fade out at the back.',
  from: 'Zenon',
  ref: 'refs/zenon-network/dna_000.png',
  toneMapped: false,
  build() {
    const shift = { value: 0 }
    const x0 = -SPAN - 0.1
    const x1 = SPAN + PITCH + 0.1
    const slide = new THREE.Group()
    const strands: [number, THREE.Color][] = [
      [0, BLUE],
      [Math.PI, GREEN],
    ]
    const segs = Math.round((x1 - x0) * 260)
    for (const [phase, c] of strands) {
      const curve = new Strand(phase, x0, x1)
      const core = windowed(glowing(c.clone().lerp(new THREE.Color(1, 1, 1), 0.35), 1), `helix-core-${phase}`, shift)
      const sheath = windowed(glowing(c, 0.32), `helix-sheath-${phase}`, shift)
      const haze = windowed(glowing(c, 0.07), `helix-haze-${phase}`, shift)
      slide.add(new THREE.Mesh(new THREE.TubeGeometry(curve, segs, 0.011, 10, false), core))
      slide.add(new THREE.Mesh(new THREE.TubeGeometry(curve, segs, 0.026, 12, false), sheath))
      slide.add(new THREE.Mesh(new THREE.TubeGeometry(curve, segs, 0.07, 12, false), haze))
    }

    // Rungs: RUNGS per turn, each a thin bar from the blue strand to the green
    // one, violet on the blue half and green on the other, brightest at the ends.
    const rungGeo: THREE.BufferGeometry[] = []
    const base = new THREE.CylinderGeometry(0.0055, 0.0055, 2 * R, 6, 24, true)
    const pos = base.attributes.position
    const col = new Float32Array(pos.count * 3)
    const c = new THREE.Color()
    for (let i = 0; i < pos.count; i++) {
      const u = pos.getY(i) / (2 * R) + 0.5
      c.copy(GREEN).lerp(VIOLET, u).multiplyScalar(0.45 + 0.55 * Math.pow(Math.abs(u - 0.5) * 2, 2))
      col.set([c.r, c.g, c.b], i * 3)
    }
    base.setAttribute('color', new THREE.BufferAttribute(col, 3))
    const first = Math.ceil(x0 / (PITCH / RUNGS))
    const last = Math.floor(x1 / (PITCH / RUNGS))
    for (let n = first; n <= last; n++) {
      const x = (n * PITCH) / RUNGS
      const g = base.clone()
      g.rotateX(K * x)
      g.translate(x, 0, 0)
      rungGeo.push(g)
    }
    const rungs = new THREE.Mesh(mergeAll(rungGeo), windowed(new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }), 'helix-rung', shift))
    slide.add(rungs)

    // Dust: one turn of grains round each strand, tiled along the helix so it
    // repeats exactly every turn. Each grain twinkles a whole number of times
    // per loop, so the loop closes on itself.
    const rand = rng(11)
    const tile = 1400
    const tiles = Math.ceil((x1 - x0) / PITCH) + 1
    const dp: number[] = []
    const dc: number[] = []
    const dd: number[] = []
    const dt: number[] = []
    for (let k = 0; k < tile; k++) {
      const s = rand()
      const along = s * PITCH
      const [phase, sc] = strands[k % 2]
      const spread = 0.02 + 0.1 * Math.pow(rand(), 2.2)
      const a = rand() * Math.PI * 2
      const off = new THREE.Vector3(rand() - 0.5, Math.cos(a) * spread, Math.sin(a) * spread)
      const tw = [rand(), 1 + Math.floor(rand() * 3)]
      const dir = new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).normalize()
      const tint = sc.clone().lerp(new THREE.Color(1, 1, 1), rand() * 0.4).multiplyScalar(0.5 + 0.5 * rand())
      for (let tI = 0; tI < tiles; tI++) {
        const x = x0 + tI * PITCH + along
        if (x > x1) continue
        dp.push(x + off.x * 0.04, R * Math.cos(K * x + phase) + off.y, R * Math.sin(K * x + phase) + off.z)
        dc.push(tint.r, tint.g, tint.b)
        dd.push(dir.x, dir.y, dir.z)
        dt.push(tw[0], tw[1])
      }
    }
    const dustGeo = new THREE.BufferGeometry()
    dustGeo.setAttribute('position', new THREE.Float32BufferAttribute(dp, 3))
    dustGeo.setAttribute('color', new THREE.Float32BufferAttribute(dc, 3))
    dustGeo.setAttribute('aDir', new THREE.Float32BufferAttribute(dd, 3))
    dustGeo.setAttribute('aTw', new THREE.Float32BufferAttribute(dt, 2))
    const dustMat = new THREE.PointsMaterial({ size: 0.035, map: dotTexture(), vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })
    const loopPhase = { value: 0 }
    windowed(dustMat, 'helix-dust', shift, 0.45)
    const dustCompile = dustMat.onBeforeCompile
    dustMat.onBeforeCompile = (sh, r) => {
      dustCompile(sh, r)
      sh.uniforms.uLoop = loopPhase
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>
uniform float uLoop;
attribute vec2 aTw;
varying float vTw;`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
vTw = 0.45 + 0.55 * pow(0.5 + 0.5 * sin(6.2831853 * (uLoop * aTw.y + aTw.x)), 2.0);`)
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
varying float vTw;`)
        .replace('#include <opaque_fragment>', `outgoingLight *= vTw;
#include <opaque_fragment>`)
    }
    slide.add(new THREE.Points(dustGeo, dustMat))

    // The bodies sit at the centre, on their strands where the helix crosses
    // x = 0, so they turn about the axis as the helix runs under them.
    const bodies = strands.map(([phase, col]) => {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.09, 32, 20), body(col, phase ? 'green' : 'blue'))
      const near = halo(col, 0.34, 0.9)
      const far = halo(col, 0.7, 0.28)
      m.add(near, far)
      return { m, phase, near, far }
    })

    // The slide is longer than the window by a turn, so it is left out of
    // the framing; an unseen box the size of the window stands in for it.
    slide.traverse((o) => (o.userData.noBounds = true))
    const frameBox = new THREE.Mesh(
      new THREE.BoxGeometry(2 * SPAN, 2 * R + 0.2, 2 * R + 0.2),
      new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }),
    )
    const root = new THREE.Group()
    root.add(slide, frameBox, ...bodies.map((b) => b.m))
    return {
      root,
      tick(t) {
        const u = loop(t, PERIOD) / PERIOD
        shift.value = -u * PITCH
        slide.position.x = shift.value
        loopPhase.value = u
        for (const b of bodies) {
          const a = K * -shift.value + b.phase
          b.m.position.set(0, R * Math.cos(a), R * Math.sin(a))
          const pulse = 1 + 0.12 * Math.sin(u * Math.PI * 4)
          b.near.material.opacity = 0.9 * pulse
          b.far.material.opacity = 0.28 * pulse
        }
      },
    }
  },
}

function mergeAll(gs: THREE.BufferGeometry[]) {
  let n = 0
  for (const g of gs) n += g.attributes.position.count
  const pos = new Float32Array(n * 3)
  const col = new Float32Array(n * 3)
  const idx: number[] = []
  let o = 0
  for (const g of gs) {
    pos.set(g.attributes.position.array as Float32Array, o * 3)
    col.set(g.attributes.color.array as Float32Array, o * 3)
    const gi = g.index!
    for (let i = 0; i < gi.count; i++) idx.push(gi.getX(i) + o)
    o += g.attributes.position.count
  }
  const out = new THREE.BufferGeometry()
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3))
  out.setAttribute('color', new THREE.BufferAttribute(col, 3))
  out.setIndex(idx)
  return out
}
