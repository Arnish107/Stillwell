import type { AnalysisResult, FusionInfo } from '../lib/types'
import { CONFIG_NOTE, formatScore, HEADLINE, LIMITS, meaning, nextStep, primaryResult, RESULT_LABEL, SCORE_LABEL, SCORE_NOTE } from './interpret'

/** Plain-text summary built entirely in the browser. It is never sent anywhere. */
export function buildSummary(a: AnalysisResult, fusion: FusionInfo | null, date = new Date()): string {
  const p = primaryResult(a, fusion)
  const L: string[] = []
  L.push('STILLWELL: EXPERIMENTAL SCREENING SUMMARY', '='.repeat(42), '')
  L.push(`Date: ${date.toLocaleDateString(undefined, { dateStyle: 'long' })}`, '')
  L.push('THIS IS NOT A MEDICAL DIAGNOSIS. Stillwell is an experimental science and engineering project, not a medical device.', '')
  L.push(RESULT_LABEL.toUpperCase(), '-'.repeat(RESULT_LABEL.length))
  if (p) L.push(`${SCORE_LABEL[p.scoreKind]}: ${formatScore(p.score)}`, SCORE_NOTE, '', HEADLINE[p.classification], '', meaning(p), CONFIG_NOTE[p.basis], '', nextStep(p))
  else L.push('No assessment result was produced. The current version needs an analyzed drawing.')
  if (a.errors.wave) L.push('', 'Drawing: ' + a.errors.wave.message)
  if (a.errors.voice) L.push('', 'Voice: ' + a.errors.voice.message)
  if (!p && a.voice) L.push('', CONFIG_NOTE.drawing)
  L.push('', 'LIMITATIONS', '-'.repeat(11), ...LIMITS.map((l) => '- ' + l))
  L.push('- Please talk with a healthcare professional about any symptoms that concern you.', '')
  L.push(`Model: ${a.model.model_id} v${a.model.version}. Methods and measured results: see the Research page.`, '')
  L.push('Your recording and drawing were deleted from the server after analysis. This summary exists only in the file you saved.')
  return L.join('\n')
}
