import * as THREE from 'three'
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'

const cache = new Map<string, GLTF>()
const draco = new DRACOLoader().setDecoderPath('draco/')
const loader = new GLTFLoader().setDRACOLoader(draco)

export async function preload(urls: string[]) {
  await Promise.all(
    urls.map(async (u) => {
      try {
        cache.set(u, await loader.loadAsync(u))
      } catch (e) {
        console.error('failed to load', u, e)
      }
    }),
  )
}

export function glb(url: string) {
  const g = cache.get(url)
  if (!g) throw new Error(`${url} not preloaded`)
  return g
}

// While the viewer is in Turn, assemblies hold their finished pose and
// procedural cycles stay at the phase they show at t = 0. In Still the
// assembly plays but settled stays 0, so idle sway and bob never turn the
// model off square. The last clock built records its cycle, so the viewer can
// export exactly one assembly as a GIF that loops on the empty frame before it
// starts.
export const playback = { hold: false, still: false, cycle: 0, start: 0, period: 0 }

// Plays a baked assembly clip once, holds the finished pose, takes it apart
// quickly and starts again. t = 0 lands on the finished pose so the stage
// frames the whole asset.
export function assemblyClock(duration: number, hold = 3.5, undo = 1.4, gap = 0.6) {
  const cycle = duration + hold + undo + gap
  playback.cycle = cycle
  playback.start = cycle - duration
  return (t: number) => {
    if (playback.hold) return { time: duration, settled: 1 }
    const c = (t + duration) % cycle
    if (c < duration) return { time: c, settled: 0 }
    // Settled eases in and back out inside the hold, so idle motion that
    // scales with it is at rest again when the undo starts, not cut off.
    if (c < duration + hold) {
      const ramp = Math.min(0.6, hold / 2)
      const settled = playback.still ? 0 : Math.min(1, (c - duration) / ramp, (duration + hold - c) / ramp)
      return { time: duration, settled }
    }
    if (c < duration + hold + undo) {
      const u = (c - duration - hold) / undo
      return { time: duration * (1 - u * u), settled: 0 }
    }
    return { time: 0, settled: 0 }
  }
}

export function clipsDuration(clips: THREE.AnimationClip[]) {
  return Math.max(...clips.map((c) => c.duration))
}

export function player(root: THREE.Object3D, clips: THREE.AnimationClip[]) {
  const mixer = new THREE.AnimationMixer(root)
  const actions = clips.map((c) => {
    const a = mixer.clipAction(c)
    a.setLoop(THREE.LoopOnce, 1)
    a.clampWhenFinished = true
    a.play()
    return a
  })
  return (time: number) => {
    for (const a of actions) a.time = Math.min(time, a.getClip().duration - 1e-4)
    mixer.update(0)
  }
}

export type Wipe = {
  uIn: { value: number }
  uRootInv: { value: THREE.Matrix4 }
  uAxis: { value: THREE.Vector3 }
  uEdge: { value: THREE.Color }
}

export function makeWipe(axis: THREE.Vector3, edge: THREE.Color): Wipe {
  return { uIn: { value: 0 }, uRootInv: { value: new THREE.Matrix4() }, uAxis: { value: axis.clone().normalize() }, uEdge: { value: edge } }
}

// Reveals a material along an axis of the model root, so parts with their
// own origins and animations share one front. h runs from -1 to 1 across a
// unit-radius model; fragments past uIn are discarded and the front glows.
export function wiped<T extends THREE.Material>(src: T, w: Wipe, key: string): T {
  const m = src.clone() as T
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, w)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
uniform mat4 uRootInv;
uniform vec3 uAxis;
varying float vWipe;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vWipe = dot((uRootInv * modelMatrix * vec4(transformed, 1.0)).xyz, uAxis);`)
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uIn;
uniform vec3 uEdge;
varying float vWipe;`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
if (vWipe > uIn) discard;`)
      .replace('#include <opaque_fragment>', `outgoingLight += uEdge * smoothstep(0.08, 0.0, uIn - vWipe);
#include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => `wipe-${key}`
  return m
}
