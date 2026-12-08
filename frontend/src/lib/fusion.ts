import type { FusionInfo } from './types'

const pct = (x: number) => `${Math.round(x * 100)}%`

/** One sentence describing what the combined output is made of. Never assumes a particular weight. */
export function describeFusion(f: Pick<FusionInfo, 'voice_weight' | 'wave_weight'> | null): string {
  if (!f) return 'a combined output that blends the two model scores'
  if (f.voice_weight === 0) return 'a combined output that, in this model version, uses only the drawing (the weight search gave the voice no weight)'
  if (f.wave_weight === 0) return 'a combined output that, in this model version, uses only the voice (the weight search gave the drawing no weight)'
  return `a combined output that weights the voice ${pct(f.voice_weight)} and the drawing ${pct(f.wave_weight)}`
}

export { pct }
