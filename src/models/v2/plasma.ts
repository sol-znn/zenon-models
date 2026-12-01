import type { ModelDef } from '../types'
import { DESIGNS, FAITHFUL, GLBS } from '../designs/plasma'
export const PLASMA: ModelDef[] = [FAITHFUL, ...DESIGNS]
export const GLB_FILES: string[] = GLBS
