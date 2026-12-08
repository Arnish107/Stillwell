/** Shared geometry for the homepage diagrams. Everything here is invented for illustration: no recordings, no patients. */

export interface Pt { x: number; y: number }

/** A hand-drawn style wave sweeping back and forth in `passes` rows inside the box, sampled evenly. */
export function drawnWave(x: number, y: number, w: number, h: number, passes = 3, samples = 49): Pt[] {
  const row = h / (passes - 1)
  return Array.from({ length: samples }, (_, i) => {
    const t = (i / (samples - 1)) * passes
    const p = Math.min(passes - 1, Math.floor(t))
    const f = t - p
    const forward = p % 2 === 0
    const along = forward ? f : 1 - f
    const wobble = Math.sin(i * 2.1) * h * 0.018 + Math.sin(i * 0.9) * h * 0.012
    const turn = f > 0.86 && p < passes - 1 ? ((f - 0.86) / 0.14) ** 2 * row * 0.85 : 0
    return { x: x + along * w, y: y + p * row * (turn ? 1 : 1) + f * row * 0.12 + turn + wobble }
  })
}

export const toPath = (p: Pt[]) => p.map((q, i) => `${i ? 'L' : 'M'}${q.x.toFixed(1)} ${q.y.toFixed(1)}`).join(' ')

/** Height of the illustrative vowel waveform at position i of n. */
export function vowelHeight(i: number, n: number): number {
  const edge = Math.min(1, i / 5, (n - 1 - i) / 5)
  return (0.35 + 0.65 * Math.abs(Math.sin(i * 0.8) * Math.cos(i * 0.21))) * Math.max(0.08, edge)
}
