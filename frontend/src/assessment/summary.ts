import type { ApiErrorBody, AnalysisResult } from '../lib/types'
import { FEATURE_LABEL, FUSED_HEADLINE, HEADLINE, overall, verdictOf, VOICE_NOTE } from './interpret'

/** Plain-text summary built entirely in the browser. It is never sent anywhere. */
export function buildSummary(a: AnalysisResult, date = new Date()): string {
  const vv = verdictOf(a.voice, a.errors.voice), wv = verdictOf(a.wave, a.errors.wave)
  const L: string[] = []
  const err = (e: ApiErrorBody | null) => (e ? [e.message] : [])
  const raw = (s: { comparison_class: number; parkinson_associated: number }) =>
    `Raw model output (not a probability): comparison ${s.comparison_class}, Parkinson's-associated ${s.parkinson_associated}`
  L.push('STILLWELL: EXPERIMENTAL SCREENING SUMMARY', '='.repeat(42), '')
  L.push(`Date: ${date.toLocaleDateString(undefined, { dateStyle: 'long' })}`, '')
  L.push('THIS IS NOT A MEDICAL DIAGNOSIS. Stillwell is an experimental science and engineering project, not a medical device.', '')
  L.push('VOICE ASSESSMENT', '-'.repeat(16), HEADLINE[vv])
  if (a.voice) {
    L.push(`NOTE: ${VOICE_NOTE}`)
    L.push(raw(a.voice.scores))
    if (a.voice.odd_features.length)
      L.push('Unusual measurements (more than 3 standard deviations from the training recordings): ' + a.voice.odd_features.map((o) => `${FEATURE_LABEL[o.feature] ?? o.feature} (z = ${o.z})`).join(', '))
  }
  L.push(...err(a.errors.voice))
  L.push('', 'HAND MOVEMENT ASSESSMENT', '-'.repeat(24), HEADLINE[wv])
  if (a.wave) L.push(raw(a.wave.scores))
  L.push(...err(a.errors.wave))
  L.push('', 'COMBINED OUTPUT', '-'.repeat(15))
  if (a.fused) {
    L.push(FUSED_HEADLINE[a.fused.classification === 'parkinson_associated' ? 'parkinson' : 'comparison'])
    L.push(raw(a.fused.scores))
    L.push(`Weighted ${Math.round(a.fused.voice_weight * 100)}% voice and ${Math.round(a.fused.wave_weight * 100)}% drawing. ${a.fused.modality_excluded ? `The ${a.fused.modality_excluded} was given zero weight, so the combined output equals the other result. ` : ''}The weights were chosen by a search on simulated validation pairs from a very small number of people.`)
    L.push(`Contribution to the Parkinson's-class score: voice ${a.fused.contributions.parkinson_associated.voice}, drawing ${a.fused.contributions.parkinson_associated.drawing}.`)
  } else L.push('Not produced: it needs both a voice recording and a drawing that were both analysed.')
  L.push('', 'OVERALL', '-'.repeat(7), overall(vv, wv, a.voice?.odd_features.length ?? 0, a.fused?.voice_weight ?? null), '')
  L.push(`Model: ${a.model.model_id} v${a.model.version}`, '', 'LIMITATIONS', '-'.repeat(11))
  L.push(
    '- The models were trained on small research datasets and have not been clinically validated.',
    '- The combined method was only tested by pairing recordings and drawings from DIFFERENT people. It has not been tested on paired measurements from the same person.',
    '- The voice model analyses one short steady stretch (0.2 s) of your recording, which may hide irregularity.',
    '- Other conditions can produce similar patterns. A classification can be wrong in either direction.',
    '- Recording equipment, background noise, lighting, paper and pencil all affect results.',
    '- Scores are raw model outputs, not the chance that you have any condition, and not a measure of severity.',
    '- Please talk with a healthcare professional about any symptoms that concern you.', '',
    'Your recording and drawing were deleted from the server after analysis. This summary exists only in the file you saved.',
  )
  return L.join('\n')
}
