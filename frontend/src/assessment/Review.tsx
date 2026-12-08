import { describeFusion } from '../lib/fusion'
import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

export default function Review({ go, health }: StepProps) {
  const { take, drawing, startAnalysis, fusion } = useAssessment()
  const ready = !!take || !!drawing
  const rows = [
    { key: 'voice' as const, label: 'Voice assessment', done: !!take, detail: take ? 'Your whole recording will be analyzed. The software picks the steadiest short stretch of it.' : '', edit: 'voice' as const, unavailable: health && !health.voice.available && health.status !== 'loading' },
    { key: 'drawing' as const, label: 'Hand movement assessment', done: !!drawing, detail: drawing ? `File: ${drawing.file.name} (${(drawing.file.size / 1024 / 1024).toFixed(1)} MB)` : '', edit: 'drawing' as const, unavailable: health && !health.wave.available && health.status !== 'loading' },
  ]
  return (
    <div>
      <h1 id="step-heading" tabIndex={-1} className="text-[clamp(2rem,4vw+0.5rem,2.9rem)] outline-none">Review</h1>
      <p className="lede mt-5">Check what you are about to submit. You can go back and replace either one.</p>
      <ul className="mt-8 list-none p-0">
        {rows.map((r) => (
          <li key={r.key} className="grid gap-3 border-t border-rule py-6 sm:grid-cols-[1fr_auto] sm:items-center">
            <div>
              <h2 className="text-2xl">{r.label}</h2>
              <p className="mt-1"><strong>{r.done ? 'Completed' : 'Not completed'}.</strong> <span className="break-all text-soft">{r.detail}</span></p>
              {!r.done && r.unavailable && <p className="mt-1 text-soft">This assessment is currently unavailable on this server.</p>}
            </div>
            <button type="button" className="btn btn-quiet" onClick={() => go(r.edit)}>{r.done ? 'Replace' : 'Complete this'}</button>
          </li>
        ))}
      </ul>
      {!ready && <div className="notice mt-4"><p>Please complete at least one assessment to see results.</p></div>}
      {ready && !(take && drawing) && <div className="notice mt-4"><p>Only one assessment is complete. You will see a result for that one, but <strong>no combined result</strong>, because that needs both.</p></div>}
      {take && drawing && <div className="notice mt-4"><p>With both, you will see three results: voice, hand movement, and {describeFusion(fusion)}.</p></div>}
      <div className="mt-8 flex flex-wrap gap-4 border-t border-rule pt-8">
        <button type="button" className="btn btn-lg" disabled={!ready} onClick={() => { startAnalysis(); go('analysis') }}>Analyze my submission</button>
      </div>
      <p className="mt-4 text-soft">Pressing the button uploads your files for analysis. They are deleted when the analysis ends.</p>
    </div>
  )
}
