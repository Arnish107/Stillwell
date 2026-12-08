import { useRef, useState } from 'react'
import { Camera, FileUp, RotateCw } from 'lucide-react'
import { ReferenceWave } from '../components/Graphics'
import { previewDrawing } from '../lib/api'
import { fitUnderLimit } from '../lib/shrink'
import { useAssessment, type Drawing } from './state'
import type { StepProps } from './AssessmentPage'

// The hosting platform refuses request bodies over 4.5 MB before they reach the app; the recording adds a little, so stay under 4 MB.
const MAX_MB = 4

const CONFIRMS = [
  ['paper', 'I used plain white paper.'],
  ['blue', 'I used a blue colored pencil or blue crayon.'],
  ['visible', 'My entire drawing is clearly visible.'],
] as const

export default function DrawingStep({ go, health }: StepProps) {
  const { drawing: saved, setDrawing, resetResults } = useAssessment()
  const [draft, setDraft] = useState<Drawing | null>(saved)
  const [busy, setBusy] = useState<{ progress: number; waiting: boolean } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [note, setNote] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const [ok, setOk] = useState<Record<string, boolean>>(saved ? { paper: true, blue: true, visible: true } : {})
  const fileInput = useRef<HTMLInputElement>(null)
  const unavailable = health && !health.wave.available && health.status !== 'loading'
  const confirmed = CONFIRMS.every(([k]) => ok[k])

  const load = async (file: File, page = 0, rotate = 0, crop = draft?.crop ?? true) => {
    setError(null)
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`That file is larger than ${MAX_MB} MB. ${file.type === 'application/pdf' ? 'Please scan again at a lower quality, or photograph the page instead.' : 'We could not make it small enough. Please try a photograph at a lower resolution.'}`)
      return
    }
    setBusy({ progress: 0, waiting: false })
    const r = await previewDrawing(file, page, rotate, crop, (f) => setBusy({ progress: f, waiting: f >= 1 }))
    setBusy(null)
    if (!r.ok) { setError(r.error.message); return }
    setDraft({ file, page, rotate, crop, pageCount: r.data.page_count, previewUrl: r.data.image_data_url, width: r.data.width, height: r.data.height })
  }

  const onFiles = async (files: FileList | null) => {
    const f = files?.[0]
    if (!f) return
    setNote(null); setOk({})
    const { file, shrunk } = await fitUnderLimit(f, MAX_MB * 1024 * 1024).catch(() => ({ file: f, shrunk: false }))
    if (shrunk) setNote(`Your photo was ${(f.size / 1024 / 1024).toFixed(1)} MB, so we made it smaller (${(file.size / 1024 / 1024).toFixed(1)} MB) to fit the ${MAX_MB} MB upload limit. Its colours were kept.`)
    void load(file)
  }

  return (
    <div>
      <h1 id="step-heading" tabIndex={-1} className="text-[clamp(2rem,4vw+0.5rem,2.9rem)] outline-none">Hand movement assessment</h1>
      <p className="lede mt-5">You will draw a wave on paper, photograph or scan it, and upload the picture.</p>

      {unavailable && (
        <div className="notice notice-warn mt-6">
          <p className="font-semibold">The hand movement assessment is not available right now.</p>
          <p className="mt-1">The drawing model is not available on this server. You can continue with the voice assessment only.</p>
          <button type="button" className="btn mt-4" onClick={() => go('review')}>Continue to review</button>
        </div>
      )}

      <div className="notice mt-8" role="note">
        <p className="text-lg font-semibold">Please use plain white paper and a blue colored pencil or blue crayon.</p>
        <p className="mt-1">This assessment is built for a blue drawing on a white background. Please decide on these materials before you start to draw.</p>
      </div>

      <section className="mt-10" aria-labelledby="need-h">
        <h2 id="need-h" className="text-2xl">What you will need</h2>
        <ul className="mt-3 list-disc space-y-2 pl-6 marker:text-accent">
          <li>A plain, unlined white sheet of paper.</li>
          <li>A blue colored pencil or blue crayon.</li>
          <li>A smartphone camera or scanner.</li>
        </ul>
      </section>

      <section className="mt-10 grid gap-8 md:grid-cols-[1fr_1.15fr]" aria-labelledby="how-h">
        <figure>
          <ReferenceWave className="w-full" />
          <figcaption className="mt-2 text-soft">Example wave pattern (an illustration): one blue line sweeping back and forth across the page. Yours does not need to match it exactly.</figcaption>
        </figure>
        <div>
          <h2 id="how-h" className="text-2xl">Drawing instructions</h2>
          <ol className="mt-3 list-decimal space-y-3 pl-6 marker:font-semibold marker:text-accent">
            <li>Place the white sheet of paper on a flat surface.</li>
            <li>Use a blue colored pencil or blue crayon to draw the wave pattern shown here.</li>
            <li>Draw naturally at a comfortable pace without intentionally correcting irregularities in the wave.</li>
            <li>Place the completed drawing in a well-lit area.</li>
            <li>Take a clear photograph of the drawing directly from above, or scan it using your phone.</li>
            <li>Ensure the entire wave is visible before uploading the image.</li>
          </ol>
        </div>
      </section>

      <section className="mt-10 border-t border-rule pt-8" aria-labelledby="photo-h">
        <h2 id="photo-h" className="text-2xl">Taking a good photograph</h2>
        <ul className="mt-3 list-disc space-y-2 pl-6 marker:text-accent">
          <li>Use good, even lighting.</li>
          <li>Avoid shadows covering the drawing.</li>
          <li>Hold the camera directly above the paper.</li>
          <li>Keep the entire drawing visible.</li>
          <li>Avoid blurry photographs.</li>
          <li>Avoid including unrelated objects or markings.</li>
          <li>Make sure the blue drawing is clearly distinguishable from the white background.</li>
        </ul>
        <details className="disclosure mt-5 border-y border-rule">
          <summary>How to scan with a phone instead</summary>
          <div className="prose pb-5 pl-9">
            <p><strong>iPhone or iPad:</strong> open the Notes app, start a new note, tap the camera icon and choose &ldquo;Scan Documents&rdquo;. Hold the phone above the sheet in good light, tap Save, then share the note as a PDF.</p>
            <p><strong>Android:</strong> open the Google Drive app, tap &ldquo;+&rdquo; and choose &ldquo;Scan&rdquo;. Photograph the sheet and save it; the PDF appears in Drive where you can download it.</p>
            <p>A plain photograph taken with your camera works just as well as a scan.</p>
          </div>
        </details>
      </section>

      <section className="mt-10" aria-labelledby="upload-h">
        <h2 id="upload-h" className="text-2xl">Add your drawing</h2>
        <p className="mt-2 text-soft">
          You can take a photo now, choose a photo you already have, or upload a PNG, JPEG or PDF. <strong>Files must be under {MAX_MB} MB.</strong> We make large photos
          smaller automatically and keep their colours. A PDF over {MAX_MB} MB has to be scanned again at a lower quality.
        </p>

        {!draft && (
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            <label className="btn btn-lg focus-within:outline focus-within:outline-[3px] focus-within:outline-offset-4 focus-within:outline-[var(--focus)]">
              <Camera size={22} aria-hidden /> Take a photo
              <input type="file" accept="image/*" capture="environment" className="sr-only" aria-label="Take a photo of your drawing with the camera" onChange={(e) => { void onFiles(e.target.files); e.target.value = '' }} />
            </label>
            <label
              className={`flex min-h-14 cursor-pointer items-center justify-center gap-3 border-2 border-dashed p-4 text-center ${dragging ? 'border-accent bg-wash' : 'border-[var(--control-border)] bg-surface'} focus-within:outline focus-within:outline-[3px] focus-within:outline-offset-4 focus-within:outline-[var(--focus)]`}
              onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => { e.preventDefault(); setDragging(false); void onFiles(e.dataTransfer.files) }}
            >
              <FileUp size={22} aria-hidden className="text-accent" />
              <span><strong>Choose a photo, PNG, JPEG or PDF</strong><span className="block text-soft">or drag it here</span></span>
              <input ref={fileInput} type="file" className="sr-only" accept="image/png,image/jpeg,image/*,application/pdf,.pdf,.png,.jpg,.jpeg"
                aria-label="Choose a photo, PNG, JPEG or PDF of your drawing" onChange={(e) => { void onFiles(e.target.files); e.target.value = '' }} />
            </label>
          </div>
        )}

        {busy && (
          <div className="mt-4" role="status">
            <p>{busy.waiting ? 'Preparing your preview…' : `Uploading… ${Math.round(busy.progress * 100)}%`}</p>
            <div className="mt-2 h-3 bg-wash"><div className="h-full bg-accent" style={{ width: `${Math.round(busy.progress * 100)}%` }} /></div>
          </div>
        )}
        {note && <div className="notice mt-4" role="status"><p>{note}</p></div>}
        {error && <div className="notice notice-error mt-4" role="alert"><p>{error}</p></div>}

        {draft && !busy && (
          <div className="mt-4">
            <p><strong>File:</strong> <span className="break-all">{draft.file.name}</span> <span className="text-soft">({(draft.file.size / 1024).toFixed(0)} KB)</span></p>
            <p className="mt-2 text-soft">This is the picture that will be analyzed. Check that your whole wave is visible, the right way up, blue on white.</p>
            <img src={draft.previewUrl} alt="Preview of your drawing" className="mt-3 max-h-[28rem] w-full border border-rule bg-surface object-contain" />

            <label className="check mt-4">
              <input type="checkbox" checked={draft.crop} onChange={(e) => void load(draft.file, draft.page, draft.rotate, e.target.checked)} />
              <span>
                <strong>Trim the empty paper around my drawing (recommended).</strong>
                <span className="block text-soft">The model learned from pictures where the drawing fills the frame. Only blank margin is removed. Your line and its colour are not changed.</span>
              </span>
            </label>

            <div className="mt-4 flex flex-wrap items-center gap-4">
              {draft.pageCount > 1 && (
                <label className="flex items-center gap-2">
                  <span>Page</span>
                  <select className="control" value={draft.page} onChange={(e) => void load(draft.file, Number(e.target.value), draft.rotate)}>
                    {Array.from({ length: draft.pageCount }, (_, i) => <option key={i} value={i}>{i + 1} of {draft.pageCount}</option>)}
                  </select>
                </label>
              )}
              <button type="button" className="btn btn-quiet" onClick={() => void load(draft.file, draft.page, (draft.rotate + 90) % 360)}>
                <RotateCw size={20} aria-hidden /> Rotate a quarter turn
              </button>
              <button type="button" className="btn btn-quiet" onClick={() => { setDraft(null); setNote(null); setOk({}) }}>Replace file</button>
            </div>

            <fieldset className="mt-8 border-t border-rule pt-6">
              <legend className="text-lg font-semibold">Before you continue, please confirm</legend>
              <div className="mt-3 space-y-3">
                {CONFIRMS.map(([k, label]) => (
                  <label key={k} className="check">
                    <input type="checkbox" checked={!!ok[k]} onChange={(e) => setOk({ ...ok, [k]: e.target.checked })} />
                    <span>{label}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="mt-6 flex flex-wrap items-center gap-4">
              <button type="button" className="btn btn-lg" disabled={!confirmed} aria-disabled={!confirmed}
                onClick={() => { if (confirmed) { setDrawing(draft); resetResults(); go('review') } }}>Use this drawing</button>
              {!confirmed && <span className="text-soft">Tick all three boxes to continue.</span>}
            </div>
          </div>
        )}
      </section>

      <div className="mt-10 flex flex-wrap gap-x-8 gap-y-2 border-t border-rule pt-6">
        <button type="button" className="text-link underline" onClick={() => go('voice')}>Back to voice assessment</button>
        {!draft && <button type="button" className="text-link underline" onClick={() => go('review')}>Skip the hand movement assessment</button>}
      </div>
    </div>
  )
}
