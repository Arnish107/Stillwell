import { Link } from 'react-router-dom'
import { Download, Printer } from 'lucide-react'
import { Disclosure } from '../components/Disclosure'
import type { Scores } from '../lib/types'
import { FEATURE_LABEL, FUSED_HEADLINE, HEADLINE, overall, verdictOf, VOICE_NOTE, type Verdict } from './interpret'
import { buildSummary } from './summary'
import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

const EXPLAIN = {
  voice: 'The voice model looks at how steady your voice is: small cycle-to-cycle changes in pitch (jitter) and loudness (shimmer), and how much of the sound is noise. It measures the steadiest short stretch it can find in your recording.',
  wave: 'The hand movement model looks at the visual pattern of the wave you drew in the photograph or scan.',
}

function ScoreTable({ s, caption }: { s: Scores; caption: string }) {
  return (
    <table className="w-full border-collapse text-left">
      <caption className="sr-only">{caption}</caption>
      <tbody>
        <tr className="border-t border-rule"><th scope="row" className="py-1 pr-4 font-normal">Comparison training class</th><td className="py-1 tabular-nums">{s.comparison_class.toFixed(4)}</td></tr>
        <tr className="border-t border-rule"><th scope="row" className="py-1 pr-4 font-normal">Parkinson&apos;s training class</th><td className="py-1 tabular-nums">{s.parkinson_associated.toFixed(4)}</td></tr>
      </tbody>
    </table>
  )
}

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section className="grid gap-4 border-t border-rule py-8 md:grid-cols-[1fr_2fr] md:gap-10" aria-labelledby={id}>
      <h2 id={id} className="text-2xl">{title}</h2>
      <div className="measure space-y-4">{children}</div>
    </section>
  )
}

export default function Results({ go }: StepProps) {
  const { run } = useAssessment()
  if (run.status !== 'done') return null
  const a = run.data
  const vv: Verdict = verdictOf(a.voice, a.errors.voice)
  const wv: Verdict = verdictOf(a.wave, a.errors.wave)
  const odd = a.voice?.odd_features ?? []
  const date = new Date()

  const download = () => {
    const blob = new Blob([buildSummary(a, date)], { type: 'text/plain;charset=utf-8' })
    const el = document.createElement('a')
    el.href = URL.createObjectURL(blob)
    el.download = `stillwell-summary-${date.toISOString().slice(0, 10)}.txt`
    el.click()
    setTimeout(() => URL.revokeObjectURL(el.href), 1000)
  }

  return (
    <div>
      <h1 id="step-heading" tabIndex={-1} className="text-[clamp(2rem,4vw+0.5rem,2.9rem)] outline-none">Your results</h1>
      <p className="mt-3 text-soft">{date.toLocaleDateString(undefined, { dateStyle: 'long' })}</p>
      <div className="notice mt-6">
        <p><strong>This is not a diagnosis.</strong> It is the output of an experimental research tool, and each result below can be wrong. The results say nothing about whether you have Parkinson&apos;s, or how advanced anything might be.</p>
      </div>

      <div className="mt-8">
        <Section id="f-voice" title="Voice assessment">
          <p className="font-serif text-[1.6rem] leading-snug">{HEADLINE[vv]}</p>
          {vv === 'error' && <p>{a.errors.voice?.message}</p>}
          {vv === 'missing' && <p>No recording was included.</p>}
          {a.voice && (
            <div className="notice notice-warn" role="note">
              <p><strong>Not validated on outside recordings.</strong> {VOICE_NOTE}</p>
            </div>
          )}
          {odd.length > 0 && (
            <div className="notice notice-warn" role="note">
              <p className="font-semibold">Some voice measurements were unusual.</p>
              <p className="mt-1">
                {odd.length === 1 ? 'One measurement was' : `${odd.length} measurements were`} far outside the range of the recordings the model learned from
                (more than 3 standard deviations): {odd.map((o) => FEATURE_LABEL[o.feature] ?? o.feature).join(', ')}.
                This can happen with background noise, a different microphone, or a voice that differs from the training group. Please treat the voice result, and the combined result that uses it, with extra caution.
              </p>
            </div>
          )}
          <p className="text-soft">{EXPLAIN.voice}</p>
          {a.voice && <p className="text-soft">This classification may be incorrect, and other conditions can produce similar patterns.</p>}
          {a.voice && (
            <Disclosure summary="Research details">
              <div className="space-y-4">
                <p className="text-soft">Output of a logistic regression. It is a model score, not a clinical probability.</p>
                <ScoreTable s={a.voice.scores} caption="Voice model scores" />
                <p>Recording received: {a.voice.audio.duration_s.toFixed(2)} s, level {a.voice.audio.level_dbfs} dBFS. {a.voice.audio.converted_to_mp3 ? `Converted from ${a.voice.audio.source_format} to MP3.` : 'Uploaded as MP3.'} {a.voice.audio.note}</p>
                <table className="w-full border-collapse text-left">
                  <caption className="pb-1 text-left font-semibold">The 13 measurements used</caption>
                  <tbody>
                    {Object.entries(a.voice.features).map(([k, v]) => {
                      const o = odd.find((x) => x.feature === k)
                      return <tr key={k} className="border-t border-rule"><th scope="row" className="py-1 pr-4 font-normal">{FEATURE_LABEL[k] ?? k}</th>
                        <td className="py-1 tabular-nums">{v.toPrecision(4)}</td><td className="py-1 pl-3 text-soft">{o ? `unusual (z = ${o.z})` : ''}</td></tr>
                    })}
                  </tbody>
                </table>
              </div>
            </Disclosure>
          )}
        </Section>

        <Section id="f-wave" title="Hand movement assessment">
          <p className="font-serif text-[1.6rem] leading-snug">{HEADLINE[wv]}</p>
          {wv === 'error' && <p>{a.errors.wave?.message}</p>}
          {wv === 'missing' && <p>No drawing was included.</p>}
          <p className="text-soft">{EXPLAIN.wave}</p>
          {a.wave && <p className="text-soft">This classification may be incorrect, and other conditions can produce similar patterns.</p>}
          {a.wave && (
            <Disclosure summary="Research details">
              <div className="space-y-4">
                <p className="text-soft">Softmax output of a MobileNetV2 image model. It is a model score, not a clinical probability.</p>
                <ScoreTable s={a.wave.scores} caption="Drawing model scores" />
                <p className="text-soft">Image {a.wave.image.width}×{a.wave.image.height} px{a.wave.image.cropped_to_drawing ? ', trimmed of blank paper,' : ''} resized once to 224×224 by the model.</p>
              </div>
            </Disclosure>
          )}
        </Section>

        <Section id="f-fused" title="Combined output">
          {a.fused ? (
            <>
              <p className="font-serif text-[1.6rem] leading-snug">{FUSED_HEADLINE[a.fused.classification === 'parkinson_associated' ? 'parkinson' : 'comparison']}</p>
              <p>
                {a.fused.modality_excluded === 'voice' ? (
                  <>In this version of the model, the search for the best weight (run on a small validation set) gave the voice <strong>0%</strong> and the drawing <strong>100%</strong>. <strong>The combined output is therefore the drawing result: your voice recording did not change it.</strong> We still show it, and still show your voice result on its own, because the model&apos;s own selection produced it.</>
                ) : a.fused.modality_excluded === 'drawing' ? (
                  <>In this version of the model, the search for the best weight gave the drawing <strong>0%</strong> and the voice <strong>100%</strong>. <strong>The combined output is therefore the voice result: your drawing did not change it.</strong></>
                ) : (
                  <>The combined output blends the two model scores: <strong>{Math.round(a.fused.voice_weight * 100)}% from the voice</strong> and <strong>{Math.round(a.fused.wave_weight * 100)}% from the drawing</strong>. These weights were chosen by a search on a small validation set, not proved on real paired data.</>
                )}
              </p>
              <table className="w-full border-collapse text-left">
                <caption className="pb-1 text-left font-semibold">What each input contributed to the combined Parkinson&apos;s-class score</caption>
                <tbody>
                  <tr className="border-t border-rule"><th scope="row" className="py-1 pr-4 font-normal">Voice ({Math.round(a.fused.voice_weight * 100)}% × {a.voice?.scores.parkinson_associated.toFixed(4)})</th><td className="py-1 tabular-nums">{a.fused.contributions.parkinson_associated.voice.toFixed(4)}</td></tr>
                  <tr className="border-t border-rule"><th scope="row" className="py-1 pr-4 font-normal">Drawing ({Math.round(a.fused.wave_weight * 100)}% × {a.wave?.scores.parkinson_associated.toFixed(4)})</th><td className="py-1 tabular-nums">{a.fused.contributions.parkinson_associated.drawing.toFixed(4)}</td></tr>
                  <tr className="border-t border-rule"><th scope="row" className="py-1 pr-4 font-semibold">Combined</th><td className="py-1 font-semibold tabular-nums">{a.fused.scores.parkinson_associated.toFixed(4)}</td></tr>
                </tbody>
              </table>
              <p className="text-soft">
                It is not a probability, not a diagnosis and not a measure of severity. Combining the two has not been shown to improve accuracy. The method was only tested by pairing recordings and drawings from <em>different</em> people, so it is untested on a real person&apos;s own paired measurements.
              </p>
              <Disclosure summary="Research details">
                <div className="space-y-4">
                  <ScoreTable s={a.fused.scores} caption="Combined output scores" />
                  <p className="text-soft">Combined score = {a.fused.voice_weight} × voice score + {a.fused.wave_weight} × drawing score.</p>
                  <p className="text-soft">How the weight was chosen: {a.fused.how_chosen}</p>
                </div>
              </Disclosure>
            </>
          ) : (
            <>
              <p className="font-serif text-[1.6rem] leading-snug">There is no combined output.</p>
              <p>A combined output needs both a voice recording and a drawing that were both analyzed. We do not estimate a combined result from one input alone.</p>
            </>
          )}
        </Section>

        <Section id="f-overall" title="Putting it together">
          <p>{overall(vv, wv, odd.length, a.fused?.voice_weight ?? null)}</p>
        </Section>
      </div>

      <section className="grid gap-4 border-t border-rule py-8 md:grid-cols-[1fr_2fr] md:gap-10" aria-labelledby="f-next">
        <h2 id="f-next" className="text-2xl">What you can do next</h2>
        <ul className="measure list-disc space-y-3 pl-5 marker:text-accent">
          <li><Link to="/symptoms">Learn about common symptoms</Link> of Parkinson&apos;s.</li>
          <li>Discuss any symptom that persists with a healthcare professional, whatever this result says.</li>
          <li><Link to="/diagnosis">Learn what a neurological evaluation involves</Link> and prepare questions for your appointment.</li>
          <li><Link to="/resources">Find a movement disorder specialist, support groups and helplines</Link>.</li>
          <li>Read about <Link to="/treatment">treatment and management</Link>, which is the same whatever a screening tool says.</li>
        </ul>
      </section>

      <section className="no-print border-t border-rule py-8" aria-label="Save or print">
        <p className="measure text-soft">The summary is created in your browser. It lists the findings, date, model version and limitations, and contains no name or identifying details.</p>
        <div className="mt-4 flex flex-wrap gap-4">
          <button type="button" className="btn" onClick={download}><Download size={20} aria-hidden /> Download summary</button>
          <button type="button" className="btn btn-quiet" onClick={() => window.print()}><Printer size={20} aria-hidden /> Print</button>
          <button type="button" className="btn btn-quiet" onClick={() => go('review')}>Replace a submission</button>
        </div>
      </section>
    </div>
  )
}
