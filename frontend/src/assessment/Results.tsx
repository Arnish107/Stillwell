import { Link } from 'react-router-dom'
import { Download, Printer } from 'lucide-react'
import { BASIS_LABEL, HEADLINE, LIMITS, meaning, nextStep, primaryResult, VOICE_NOTE } from './interpret'
import { buildSummary } from './summary'
import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="grid-12 border-t border-rule py-8">
      <h2 className="text-2xl lg:col-span-4">{title}</h2>
      <div className="measure space-y-4 lg:col-span-8">{children}</div>
    </section>
  )
}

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
      <p className="label">Assessment result, {date.toLocaleDateString(undefined, { dateStyle: 'long' })}</p>

      <div className="grid-12 mt-5 border-t-2 border-ink pb-10 pt-8">
        <div className="lg:col-span-9">
          <h1 id="step-heading" tabIndex={-1} className="text-[clamp(2.5rem,5vw+0.5rem,4.75rem)] outline-none">
            {p ? HEADLINE[p.classification] : 'No assessment result.'}
          </h1>
          {p
            ? <p className="mt-6 inline-block border border-ink px-3 py-1.5 font-mono text-[.85rem]" data-testid="basis">{BASIS_LABEL[p.basis]}</p>
            : <p className="lede mt-6">{a.errors.wave ? a.errors.wave.message : 'The current version bases its result on a drawing, and no drawing was analyzed.'}</p>}
        </div>
        <p className="self-end lg:col-span-3 lg:text-right"><strong>This is not a diagnosis.</strong><span className="block text-soft">It is the output of an experimental research tool.</span></p>
      </div>

      {p ? (
        <>
          <Block title="What it means">
            <p className="text-xl leading-snug">{meaning(p)}</p>
            {a.voice && p.basis === 'drawing' && <p className="border-l-2 border-[var(--warn-border)] pl-4">Your voice recording did not influence this result. {VOICE_NOTE}</p>}
            {a.voice && p.basis !== 'drawing' && <p className="border-l-2 border-[var(--warn-border)] pl-4">{VOICE_NOTE}</p>}
            {a.errors.voice && <p>Your voice recording could not be analyzed: {a.errors.voice.message}</p>}
          </Block>
          <Block title="How sure it is">
            <ul className="ticks">{LIMITS.map((l) => <li key={l}>{l}</li>)}</ul>
            <p><Link to="/research">How the models were built and what they measured</Link></p>
          </Block>
          <Block title="What to do now"><p>{nextStep(p)}</p></Block>
        </>
      ) : (
        <Block title="What to do now">
          <p>Add a drawing to get a result, or try again with a clearer photograph.</p>
          {a.voice && <p>Your voice recording was processed, but it does not produce a result on its own. {VOICE_NOTE}</p>}
          {a.errors.voice && <p>Your voice recording could not be analyzed: {a.errors.voice.message}</p>}
          <p>If you have symptoms that concern you, please speak with a healthcare professional.</p>
          <p><button type="button" className="btn btn-lg no-print" onClick={() => go('drawing')}>Add a drawing</button></p>
        </Block>
      )}

      <Block title="Learn and find support">
        <ul className="ticks">
          <li><Link to="/symptoms">Common symptoms and early signs</Link></li>
          <li><Link to="/diagnosis">What a neurological evaluation involves</Link></li>
          <li><Link to="/resources">Movement disorder specialists, support groups and helplines</Link></li>
          <li><Link to="/treatment">Treatment and management</Link></li>
        </ul>
      </Block>

      <section className="no-print border-t border-ink py-8" aria-label="Save, print or start again">
        <div className="flex flex-wrap gap-4">
          <button type="button" className="btn btn-lg" onClick={restart}>Start a new assessment</button>
          <button type="button" className="btn btn-quiet btn-lg" onClick={download}><Download size={20} aria-hidden /> Download summary</button>
          <button type="button" className="btn btn-quiet btn-lg" onClick={() => window.print()}><Printer size={20} aria-hidden /> Print</button>
          <button type="button" className="text-link underline" onClick={() => go('review')}>Replace a submission</button>
        </div>
        <p className="measure mt-4 text-soft">The summary is created in your browser and contains no name or identifying details.</p>
      </section>
    </div>
  )
}
