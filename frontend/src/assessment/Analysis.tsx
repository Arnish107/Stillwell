import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

/** Stages shown here are real request states: bytes being uploaded, then the server working. No invented percentages. */
export default function Analysis({ go }: StepProps) {
  const { run, take, drawing, analysing, cancelAnalysis } = useAssessment()
  const finished = !analysing && run.status !== 'running'
  const sending = run.status === 'running' && run.stage === 'sending'
  const bar = run.status === 'running' && run.stage === 'sending' ? run.progress : null

  const stage = run.status === 'running'
    ? sending ? `Sending to the server… ${Math.round((run.status === 'running' ? run.progress : 0) * 100)}%`
      : 'Upload complete. The server is converting your files, measuring your voice, and analyzing the drawing.'
    : run.status === 'done' ? 'Finished' : run.status === 'error' ? 'Could not be analyzed: ' + run.error.message : 'Waiting to start'

  return (
    <div>
      <h1 id="step-heading" tabIndex={-1} className="step-title outline-none">{finished ? 'Analysis complete' : 'Analyzing'}</h1>
      <p className="lede mt-5">{finished ? (run.status === 'error' ? 'Something went wrong.' : 'Your result is ready.') : 'The voice analysis searches the whole recording for its steadiest stretch, so this can take up to about half a minute. Please keep this page open.'}</p>
      <ul className="mt-8 list-none border-b border-rule p-0" aria-live="polite">
        <li className="border-t border-rule py-5">
          <h2 className="text-xl">Included in this analysis</h2>
          <p className="mt-1 text-soft">Voice recording: {take ? 'yes' : 'not included'}. Drawing: {drawing ? 'yes' : 'not included'}.</p>
        </li>
        <li className="border-t border-rule py-5">
          <h2 className="text-xl">Progress</h2>
          <p className="mt-1 text-soft">{stage}</p>
          {run.status === 'running' && (
            <div className="mt-3 h-3 bg-wash" aria-hidden>
              {bar !== null ? <div className="h-full bg-accent" style={{ width: `${bar * 100}%` }} /> : <div className="h-full w-full bg-accent/30" />}
            </div>
          )}
        </li>
      </ul>
      <div className="mt-8 flex flex-wrap gap-4">
        {finished
          ? run.status === 'error'
            ? <button type="button" className="btn btn-lg" onClick={() => go('review')}>Back to review</button>
            : <button type="button" className="btn btn-lg" onClick={() => go('results')}>See your result</button>
          : <button type="button" className="btn btn-quiet" onClick={() => { cancelAnalysis(); go('review') }}>Cancel</button>}
      </div>
    </div>
  )
}
