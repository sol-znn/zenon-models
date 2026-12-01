import type * as THREE from 'three'

export interface Built {
  root: THREE.Object3D
  tick(t: number, dt: number): void
}

export interface BuildOpts {
  accent: THREE.Color
  second: THREE.Color
}

export type Family =
  | 'pillar'
  | 'sentinel'
  | 'zts'
  | 'znn'
  | 'plasma'
  | 'helix'
  | 'accelerator'
  | 'ledger'
  | 'network'
  | 'qsr'
  | 'cosmos'
  | 'culture'
  | 'zenoglyphs'
  | 'nightsky'

export interface ModelDef {
  id: string
  family: Family
  name: string
  line: string
  from: 'Syrius' | 'Zenon' | 'New'
  ref?: string
  faithful?: boolean
  // false draws the model without tone mapping, for flat brand art whose
  // colours ACES would wash out.
  toneMapped?: false
  // Set by the registry for a model not yet rebuilt in Blender; the showcase
  // hides these unless asked.
  unfinished?: boolean
  build(o: BuildOpts): Built
}
