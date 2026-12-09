import { Link } from 'react-router-dom'
import { Download, Printer } from 'lucide-react'
import { CONFIG_NOTE, formatScore, HEADLINE, primaryResult, RESULT_LABEL, SCORE_LABEL, SCORE_NOTE } from './interpret'
import { buildSummary } from './summary'
import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

const DISCLAIMER = "Stillwell is an experimental research tool, not a medical diagnosis. This result can be wrong, and it neither confirms nor rules out Parkinson's disease. If you have symptoms that concern you, please speak with a healthcare professional."

export default function Results({ go }: StepProps) {
  const { run, fusion, take, setTake, setDrawing, resetResults } = useAssessment()
  if (run.status !== 'done') return null
  const a = run.data
  const p = primaryResult(a, fusion)
  const date = new Date()

  const download = () => {
    const blob = new Blob([buildSummary(a, fusion, date)], { type: 'text/plain;charset=utf-8' })
    const el = document.createElement('a')
    el.href = URL.createObjectURL(blob)
    el.download = `stillwell-summary-${date.toISOString().slice(0, 10)}.txt`
    el.click()
    setTimeout(() => URL.revokeObjectURL(el.href), 1000)
  }

  const restart = () => {
    if (take) URL.revokeObjectURL(take.url)
    setTake(null); setDrawing(null); resetResults(); go('intro')
  }

  return (
    <div>
      <p className="label">{date.toLocaleDateString(undefined, { dateStyle: 'long' })}</p>

      <div className="mt-5 border-t-2 border-ink pb-10 pt-8">
        {p && (
          <div className="mb-8" data-testid="score-block">
            <p className="label">{SCORE_LABEL[p.scoreKind]}</p>
            <p className="mt-1 font-display text-[clamp(4.5rem,13vw,10rem)] font-medium leading-none tracking-tight" data-testid="fused-score">{formatScore(p.score)}</p>
            <p className="mt-3 max-w-[52ch] text-[.95rem] text-soft" data-testid="score-note">{SCORE_NOTE}</p>
          </div>
        )}
        <h1 id="step-heading" tabIndex={-1} className={p ? 'max-w-[22ch] text-[clamp(1.75rem,2.6vw+0.75rem,2.9rem)] outline-none' : 'max-w-[18ch] text-[clamp(2.5rem,5vw+0.5rem,4.75rem)] outline-none'}>
          {p ? HEADLINE[p.classification] : 'No assessment result.'}
        </h1>
        {p
          ? <p className="mt-6 inline-block border border-ink px-3 py-1.5 font-mono text-[.85rem]" data-testid="result-label">{RESULT_LABEL}</p>
          : <p className="lede mt-6">{a.errors.wave ? a.errors.wave.message : 'The current version bases its result on a drawing, and no drawing was analyzed.'}</p>}
        {(p || a.voice) && <p className="lede mt-5" data-testid="config-note">{CONFIG_NOTE[p ? p.basis : 'drawing']}</p>}
        {a.errors.voice && <p className="mt-3 text-soft">Your voice recording could not be analyzed: {a.errors.voice.message}</p>}
      </div>

      <section className="border-t border-rule py-8" aria-label="Disclaimer">
        <p className="measure" data-testid="disclaimer">{DISCLAIMER}</p>
        <p className="mt-4 flex flex-wrap gap-x-6 gap-y-1">
          <Link to="/symptoms" className="text-link">Symptoms</Link>
          <Link to="/diagnosis" className="text-link">Diagnosis</Link>
          <Link to="/treatment" className="text-link">Treatment</Link>
          <Link to="/resources" className="text-link">Support and helplines</Link>
          <Link to="/research" className="text-link">How this was built</Link>
        </p>
      </section>

      <section className="no-print border-t border-ink py-8" aria-label="Start again, save or print">
        <div className="flex flex-wrap gap-4">
          {p
            ? <button type="button" className="btn btn-lg" onClick={restart}>Start another assessment</button>
            : <button type="button" className="btn btn-lg" onClick={() => go('drawing')}>Add a drawing</button>}
          <button type="button" className="btn btn-quiet btn-lg" onClick={download}><Download size={20} aria-hidden /> Download summary</button>
          <button type="button" className="btn btn-quiet btn-lg" onClick={() => window.print()}><Printer size={20} aria-hidden /> Print</button>
          <button type="button" className="text-link underline" onClick={() => go('review')}>Replace a submission</button>
        </div>
        <p className="measure mt-4 text-soft">The summary is created in your browser and contains no name or identifying details.</p>
      </section>
    </div>
  )
}
