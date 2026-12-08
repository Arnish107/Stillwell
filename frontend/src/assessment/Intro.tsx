import { Link } from 'react-router-dom'
import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

export default function Intro({ go }: StepProps) {
  const { consent, setConsent, fusion } = useAssessment()
  return (
    <div>
      <h1 id="step-heading" tabIndex={-1} className="step-title outline-none">Before you begin</h1>
      <p className="lede mt-5">This is an experimental research tool. Please read what it does and does not do.</p>

      <div className="prose mt-8">
        <h2 className="!mt-0 text-2xl">What it looks at</h2>
        <p>
          Two things: how steady your voice is when you hold an &ldquo;ahhh&rdquo;, and the pattern of a wave you draw by hand. Each is analyzed by its own model, and you see <strong>one result</strong>.
          {fusion?.voice_weight === 0
            ? ' In this version that result is based on the drawing: the voice recording is analyzed for research but does not change it.'
            : ' You can complete just one of the two if you prefer.'}
        </p>
        <p>For the drawing you will need <strong>plain white paper and a blue colored pencil or blue crayon</strong>, and a phone camera or scanner.</p>

        <h2 className="text-2xl">What it cannot tell you</h2>
        <ul>
          <li>It does not diagnose Parkinson&apos;s disease, and it cannot say you do not have it.</li>
          <li>Many other conditions and ordinary differences can produce the same patterns.</li>
          <li>It has not been tested in a clinical study or approved by any regulator.</li>
        </ul>

        <h2 className="text-2xl">What happens to your recording and drawing</h2>
        <p>
          They are sent over an encrypted connection to our server, analyzed, and deleted when the analysis ends. We do not keep them,
          ask who you are, or use them to train anything. The microphone is only on while you prepare and record.
          {' '}<Link to="/privacy">Read the privacy details</Link>.
        </p>
        <p>The whole assessment takes about ten minutes. You can stop at any point.</p>
      </div>

      <label className="check mt-10 border-t border-rule pt-8">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        <span>
          I understand this is an experimental research tool and not a medical diagnosis. I agree to upload my recording and drawing for analysis
          as described above.
        </span>
      </label>

      <div className="mt-8 flex flex-wrap items-center gap-4">
        <button type="button" className="btn btn-lg" disabled={!consent} aria-disabled={!consent} onClick={() => consent && go('voice')}>Continue to voice assessment</button>
        <button type="button" className="text-link text-accent underline disabled:opacity-50" disabled={!consent} onClick={() => consent && go('drawing')}>Skip to the drawing instead</button>
      </div>
      {!consent && <p className="mt-3 text-soft">Tick the box above to continue.</p>}
    </div>
  )
}
