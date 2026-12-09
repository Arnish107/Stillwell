import type { AnalysisResult, Classification, FusionInfo } from '../lib/types'

/** Which inputs produced the one result shown to the participant. */
export type Basis = 'drawing' | 'voice' | 'both'

export interface Primary {
  classification: Classification
  basis: Basis
  /** The server's own number for the Parkinson's-associated class, as returned (0 to 1). Never recomputed here. */
  score: number
  /** 'fused': the server's weighted late-fusion output (both inputs analysed). 'model': a drawing-only run, where no fusion exists. */
  scoreKind: 'fused' | 'model'
}

/** Server score (0 to 1; already a percentage if above 1) shown as a percentage with two decimals. */
export function formatScore(score: number): string {
  const pct = score <= 1 ? score * 100 : score
  return pct.toFixed(2) + '%'
}

export const SCORE_LABEL = { fused: 'Fused Model Score', model: 'Model Score' } as const
export const SCORE_NOTE = "Experimental model output for the Parkinson's-associated group. It is not a clinically validated probability of having Parkinson's disease."


/**
 * Chooses the single result to show. It never computes or changes a score: it only picks among outputs the server returned.
 *  - both inputs analyzed: the server's combined output, labelled by the inputs that actually had weight;
 *  - drawing only: the drawing output (if the drawing carries weight);
 *  - voice only: nothing while the voice has zero weight, because a result must not rest on an input the model excludes.
 */
export function primaryResult(a: AnalysisResult, fusion: FusionInfo | null): Primary | null {
  if (a.fused) {
    const basis: Basis = a.fused.voice_weight === 0 ? 'drawing' : a.fused.voice_weight === 1 ? 'voice' : 'both'
    return { classification: a.fused.classification, basis, score: a.fused.scores.parkinson_associated, scoreKind: 'fused' }
  }
  if (a.wave && fusion?.wave_weight !== 0) return { classification: a.wave.classification, basis: 'drawing', score: a.wave.scores.parkinson_associated, scoreKind: 'model' }
  if (a.voice && fusion && fusion.voice_weight > 0) return { classification: a.voice.classification, basis: 'voice', score: a.voice.scores.parkinson_associated, scoreKind: 'model' }
  return null
}

export const HEADLINE: Record<Classification, string> = {
  parkinson_associated: "Closer to the Parkinson's-associated training group.",
  comparison_class: 'Closer to the comparison training group.',
}

export const RESULT_LABEL = 'Experimental assessment result'

export function meaning(p: Primary): string {
  const found = p.classification === 'parkinson_associated'
  const group = found ? "people with Parkinson's than examples from people without it" : "people without Parkinson's than examples from people with it"
  if (p.basis === 'drawing') return `The image model found the line you drew more like drawings from ${group.replace('examples', 'drawings')}, among the drawings it learned from.`
  if (p.basis === 'voice') return `The voice model found your measurements more like recordings from ${group.replace('examples', 'recordings')}, among the recordings it learned from.`
  return `Taken together, the two models found your samples more like those from ${group}, among the data they learned from.`
}

export function nextStep(p: Primary): string {
  return p.classification === 'parkinson_associated'
    ? 'This is not a diagnosis. It would be reasonable to talk with a healthcare professional about it, especially if you have noticed tremor, slowness, stiffness or changes in handwriting, voice or walking.'
    : "This does not rule out Parkinson's disease or another condition. If you have symptoms that concern you, please speak with a healthcare professional, whatever this result says."
}

export const LIMITS = [
  'The model can be wrong in either direction. Other conditions, and ordinary differences between people, can produce similar patterns.',
  'This is a classification, not a probability that you have anything and not a measure of severity.',
  'It learned from a small research dataset. Lighting, paper, pencil and equipment differ at home and can change the output.',
]

/** One plain sentence on what the saved fusion weights rely on. The numbers and the evidence are on the Research page. */
export const CONFIG_NOTE: Record<Basis, string> = {
  drawing: 'The current model configuration relies on drawing classification, so a voice recording does not change the result.',
  voice: 'The current model configuration relies on voice classification. The voice model has not been validated on outside recordings.',
  both: 'The current model configuration combines voice and drawing classification. The voice model has not been validated on outside recordings.',
}
