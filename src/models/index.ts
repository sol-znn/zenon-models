import type { Family, ModelDef } from './types'
import { pillar } from './pillar'
import { syriusPillar, syriusSentinel, syriusZts, GLBS as BASE_GLBS } from './syrius'
import { znMark, GLB_FILES as gZnn } from './v2/znn'
import { znnCoin, qsrCoin, GLB_FILES as gCoins } from './v2/coins'
import { PLASMA, GLB_FILES as gPlasma } from './v2/plasma'
import { helix, GLB_FILES as gHelix } from './v2/helix'
import { lattice, GLB_FILES as gLedger } from './v2/ledger'
import { network, satellite, GLB_FILES as gNetwork } from './v2/network'
import { GLB_FILES as gPillar } from './v2/pillar'

// Each group under v2/ lists the GLBs it bakes, so groups can be rebuilt apart.
export const GLBS = [...BASE_GLBS, ...gZnn, ...gCoins, ...gPlasma, ...gHelix, ...gLedger, ...gNetwork, ...gPillar]
import { sentinel } from './sentinel'
import { BRAND } from './brand'
import { zts } from './zts'
import { pillarSigil } from './marks'
import { momentumChain } from './ledger'
import { spiral, quasar, accelerator } from './cosmos'
import { networkTower, fund, syriusMark } from './site'
import { DESIGNS as dPillar } from './designs/pillar'
import { DESIGNS as dSentinel } from './designs/sentinel'
import { DESIGNS as dZts } from './designs/zts'
import { DESIGNS as dZnn } from './designs/znn'
import { DESIGNS as dHelix } from './designs/helix'
import { DESIGNS as dAccelerator } from './designs/accelerator'
import { DESIGNS as dLedger } from './designs/ledger'
import { DESIGNS as dNetwork } from './designs/network'

export const FAMILIES: { id: Family; name: string }[] = [
  { id: 'pillar', name: 'Pillar' },
  { id: 'sentinel', name: 'Sentinel' },
  { id: 'zts', name: 'ZTS' },
  { id: 'znn', name: 'ZNN' },
  { id: 'qsr', name: 'QSR' },
  { id: 'plasma', name: 'Plasma' },
  { id: 'helix', name: 'Helix' },
  { id: 'accelerator', name: 'Accelerator-Z' },
  { id: 'ledger', name: 'Dual ledger' },
  { id: 'network', name: 'Network' },
  { id: 'cosmos', name: 'Cosmos' },
  { id: 'culture', name: 'Culture' },
  { id: 'zenoglyphs', name: 'Zenoglyphs' },
  { id: 'nightsky', name: 'Night sky' },
]

const ALL: ModelDef[] = [
  syriusPillar, pillar, pillarSigil, networkTower, ...dPillar,
  syriusSentinel, sentinel, ...dSentinel,
  syriusZts, zts, ...dZts,
  znMark, znnCoin, ...dZnn,
  qsrCoin, quasar,
  ...PLASMA,
  helix, ...dHelix,
  accelerator, fund, ...dAccelerator,
  momentumChain, lattice, ...dLedger,
  network, satellite, ...dNetwork,
  spiral,
  syriusMark,
  ...BRAND,
]

// The models rebuilt the faithful way: modelled in Blender, or redrawn to
// their source. Everything else is shown as unfinished.
const FINISHED = new Set([
  'pillar', 'pillar-cage', 'pillar-obelisk', 'pillar-monument',
  'sentinel', 'zts',
  'znn-logo', 'znn-neon', 'zn-mark', 'znn-monolith', 'znn-voxels', 'znn-coin', 'qsr-coin',
  'plasma', 'plasma-orb', 'plasma-cell', 'plasma-fusion',
  'helix', 'lattice', 'ledger-dag', 'network', 'satellite',
  'syrius-mark', 'zenoglyphs', 'nightsky',
])
for (const m of ALL) m.unfinished = !FINISHED.has(m.id)

export const MODELS: ModelDef[] = FAMILIES.flatMap((f) =>
  ALL.filter((m) => m.family === f.id).sort((a, b) => Number(!!b.faithful) - Number(!!a.faithful)),
)
