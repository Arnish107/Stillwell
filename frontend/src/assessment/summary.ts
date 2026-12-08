import type { AnalysisResult, FusionInfo } from '../lib/types'
import { BASIS_LABEL, HEADLINE, LIMITS, meaning, nextStep, primaryResult, VOICE_NOTE } from './interpret'

/** Plain-text summary built entirely in the browser. It is never sent anywhere. */
export function buildSummary(a: AnalysisResult, fusion: FusionInfo | null, date = new Date()): string {
  const p = primaryResult(a, fusion)
  const L: string[] = []
  L.push('STILLWELL: EXPERIMENTAL SCREENING SUMMARY', '='.repeat(42), '')
  L.push(`Date: ${date.toLocaleDateString(undefined, { dateStyle: 'long' })}`, '')
  L.push('THIS IS NOT A MEDICAL DIAGNOSIS. Stillwell is an experimental science and engineering project, not a medical device.', '')
  L.push('ASSESSMENT RESULT', '-'.repeat(17))
  if (p) L.push(HEADLINE[p.classification], BASIS_LABEL[p.basis] + '.', '', meaning(p), '', nextStep(p))
  else L.push('No assessment result was produced. The current version needs an analyzed drawing.')
  if (a.errors.wave) L.push('', 'Drawing: ' + a.errors.wave.message)
  if (a.errors.voice) L.push('', 'Voice: ' + a.errors.voice.message)
  if (a.voice) {
    L.push('', p && p.basis !== 'drawing' ? VOICE_NOTE : 'Your voice recording did not influence a result. ' + VOICE_NOTE)
  }
  L.push('', 'LIMITATIONS', '-'.repeat(11), ...LIMITS.map((l) => '- ' + l))
  L.push('- Please talk with a healthcare professional about any symptoms that concern you.', '')
  L.push(`Model: ${a.model.model_id} v${a.model.version}. Methods and measured results: see the Research page.`, '')
  L.push('Your recording and drawing were deleted from the server after analysis. This summary exists only in the file you saved.')
  return L.join('\n')
}
