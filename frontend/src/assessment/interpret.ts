import type { ApiErrorBody, Classification } from '../lib/types'

export type Verdict = 'parkinson' | 'comparison' | 'missing' | 'error'

export function verdictOf(result: { classification: Classification } | null, error: ApiErrorBody | null): Verdict {
  if (result) return result.classification === 'parkinson_associated' ? 'parkinson' : 'comparison'
  return error ? 'error' : 'missing'
}

export const HEADLINE: Record<Verdict, string> = {
  parkinson: "The submitted sample more closely matched the Parkinson's-associated training class.",
  comparison: 'The submitted sample more closely matched the comparison training class.',
  error: 'The sample could not be reliably analyzed.',
  missing: 'This assessment was not completed.',
}

export const FUSED_HEADLINE: Record<'parkinson' | 'comparison', string> = {
  parkinson: "Taken together, the two outputs more closely matched the Parkinson's-associated training class.",
  comparison: 'Taken together, the two outputs more closely matched the comparison training class.',
}

const SEE_A_PROFESSIONAL = 'If you have symptoms that concern you, please speak with a healthcare professional, whatever this result says.'

/** Overall wording. Never a diagnosis, a stage, or reassurance. The combined output exists only when both inputs were analysed. */
export function overall(v: Verdict, w: Verdict, oddCount: number, voiceWeight: number | null = null): string {
  const valid = (x: Verdict) => x === 'parkinson' || x === 'comparison'
  const caution = oddCount > 0
    ? ' Some of the voice measurements were unusual compared with the recordings the model learned from, so the voice result and the combined result deserve extra caution.'
    : ''
  if (valid(v) && valid(w)) {
    if (v === 'parkinson' && w === 'parkinson')
      return "Both assessments returned patterns associated with the Parkinson's training class. This is not a diagnosis, but it may be appropriate to talk with a healthcare professional about these findings, especially if you have noticed symptoms." + caution
    if (v === 'comparison' && w === 'comparison')
      return "Neither assessment returned a Parkinson's-associated pattern. These results do not rule out Parkinson's disease or another medical condition. " + SEE_A_PROFESSIONAL + caution
    const lean = voiceWeight === null ? 'The combined output blends the two scores.'
      : voiceWeight === 0 ? 'The combined output uses only the drawing, so it simply repeats the drawing result and the voice did not influence it.'
      : voiceWeight === 1 ? 'The combined output uses only the voice, so it simply repeats the voice result and the drawing did not influence it.'
      : `The combined output weights the voice ${Math.round(voiceWeight * 100)}% and the drawing ${Math.round((1 - voiceWeight) * 100)}%, so it leans towards the ${voiceWeight < 0.5 ? 'drawing' : 'voice'}; that does not make it more reliable.`
    return 'The two assessments pointed in different directions, so the overall picture is mixed. ' + lean + ' Each model can be wrong. ' + SEE_A_PROFESSIONAL + caution
  }
  const one = valid(v) ? v : valid(w) ? w : null
  if (one)
    return (one === 'parkinson'
      ? "Only one assessment could be analyzed, and it returned a pattern associated with the Parkinson's training class. "
      : "Only one assessment could be analyzed, and it did not return a Parkinson's-associated pattern. ") +
      'There is no combined result, because that needs both. With only one, the picture is limited, and this does not rule out Parkinson’s disease or another condition. ' + SEE_A_PROFESSIONAL + caution
  return 'Neither assessment could be reliably analyzed, so there is nothing to interpret and no combined result. You can try again, ideally with a quieter recording or a clearer photograph. ' + SEE_A_PROFESSIONAL
}

/** Shown wherever a voice result appears. Evidence: experiments/voice-retraining/REPORT.md, section 6. */
export const VOICE_NOTE = 'In an outside test on 81 short telephone recordings, this voice model did no better than guessing. It has not been validated on outside recordings, so do not rely on the voice result.'

export const FEATURE_LABEL: Record<string, string> = {
  'MDVP:Jitter(%)': 'jitter (percent)', 'MDVP:Jitter(Abs)': 'jitter (absolute)', 'MDVP:RAP': 'jitter (RAP)', 'MDVP:PPQ': 'jitter (PPQ)',
  'Jitter:DDP': 'jitter (DDP)', 'MDVP:Shimmer': 'shimmer', 'MDVP:Shimmer(dB)': 'shimmer (dB)', 'Shimmer:APQ3': 'shimmer (APQ3)',
  'Shimmer:APQ5': 'shimmer (APQ5)', 'MDVP:APQ': 'shimmer (APQ)', 'Shimmer:DDA': 'shimmer (DDA)', NHR: 'noise-to-harmonics ratio', HNR: 'harmonics-to-noise ratio',
}
