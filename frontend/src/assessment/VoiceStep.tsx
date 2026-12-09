import { useEffect, useRef } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { Mic, RotateCcw } from 'lucide-react'
import { RECORD_SECONDS, useRecorder } from './useRecorder'
import { Waveform } from './Waveform'
import { useAssessment } from './state'
import type { StepProps } from './AssessmentPage'

const INSTRUCTION = 'Take a comfortable breath before the countdown ends. Immediately begin saying \u201cahhh\u201d when recording starts and continue at a comfortable, steady pitch until recording stops.'

export default function VoiceStep({ go, health }: StepProps) {
  const rec = useRecorder()
  const { take: saved, setTake, resetResults } = useAssessment()
  const reduce = useReducedMotion()
  const { state, count, elapsed, level, take, announce } = rec

  // Returning from a later step: show the earlier recording instead of asking again.
  const adopted = useRef(false)
  const { adopt } = rec
  useEffect(() => {
    if (saved && !adopted.current) { adopted.current = true; adopt(saved) }
  }, [saved, adopt])

  const unavailable = health && !health.voice.available && health.status !== 'loading'
  const heading = <h1 id="step-heading" tabIndex={-1} className="step-title outline-none">Voice assessment</h1>

  const continueBtn = (
    <button type="button" className="btn btn-lg" onClick={() => { if (take) { setTake(take); resetResults(); go('drawing') } }}>Continue</button>
  )

  return (
    <div>
      <div className="sr-only" role="status" aria-live="polite" aria-atomic="true">{announce}</div>

      {(state === 'idle' || state === 'preparing' || state === 'denied' || state === 'unsupported' || state === 'error') && (
        <>
          {heading}
          <p className="lede mt-5">Find a quiet place and sit comfortably. You will be asked to make a continuous &ldquo;ahhh&rdquo; sound for 10 seconds.</p>

          {unavailable && (
            <div className="notice notice-warn mt-6"><p className="font-semibold">The voice assessment is not available right now.</p>
              <p className="mt-1">You can skip it and do the hand movement assessment instead.</p></div>
          )}

          <ol className="steps mt-8">
            <li>Position your microphone comfortably near you.</li>
            <li>Press &ldquo;Begin recording&rdquo; when you are ready. A 3, 2, 1 countdown follows.</li>
            <li>Take a comfortable breath before the countdown ends.</li>
            <li>The moment recording begins, say &ldquo;ahhhhhhh&rdquo; and keep going for the full 10 seconds.</li>
            <li>The recording stops by itself. You can stop it, or record again, at any time.</li>
          </ol>

          <div className="notice mt-8">
            <p className="font-semibold">What to do</p>
            <p className="mt-1">{INSTRUCTION}</p>
            <p className="mt-2">Please do not speak words, hum, whisper, or deliberately change the pitch. Do not strain: if you feel uncomfortable, stop at any time.</p>
          </div>

          {state === 'denied' && (
            <div className="notice notice-error mt-6" role="alert">
              <p className="font-semibold">The microphone is blocked.</p>
              <p className="mt-1">Click the lock or settings icon beside the web address, set Microphone to &ldquo;Allow&rdquo;, then press the button again. Nothing is recorded until you press &ldquo;Begin recording&rdquo;.</p>
            </div>
          )}
          {state === 'unsupported' && (
            <div className="notice notice-error mt-6" role="alert"><p>This browser cannot record audio. Please try a recent version of Chrome, Edge, Firefox or Safari, or skip to the drawing.</p></div>
          )}
          {state === 'error' && (
            <div className="notice notice-error mt-6" role="alert"><p>We could not find a working microphone. Check that one is connected and not in use by another app, then try again.</p></div>
          )}

          <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3">
            <button type="button" className="btn btn-lg" onClick={rec.prepare} disabled={state === 'preparing' || !!unavailable}>
              <Mic size={22} aria-hidden /> {state === 'preparing' ? 'Waiting for permission…' : 'Prepare microphone'}
            </button>
            <button type="button" className="text-link underline" onClick={() => go('drawing')}>Skip the voice assessment</button>
          </div>
        </>
      )}

      {state === 'ready' && (
        <>
          {heading}
          <p className="mt-6 flex items-center gap-3 text-lg" role="status">
            <span className="inline-block h-3 w-3 bg-accent" aria-hidden />
            <strong>Microphone ready.</strong>
            <span className="text-soft">{level > 0.01 ? 'We can hear you.' : 'Make a sound to check it is working.'}</span>
          </p>
          <div className="mt-4"><Waveform analyser={rec.analyser} height={130} /></div>
          <p className="mt-4 text-soft">This level display is only for checking the microphone. Nothing is being recorded yet. Press the button when you are comfortable, then take a breath.</p>
          {rec.processing && (rec.processing.agc || rec.processing.ns || rec.processing.ec) && (
            <p className="mt-3 text-soft">Your browser kept some automatic sound processing switched on. You can still record; it may change how the sound measures.</p>
          )}
          <div className="mt-8 flex flex-wrap items-center gap-6">
            <button type="button" className="btn btn-lg" onClick={rec.begin}>Begin recording</button>
            <button type="button" className="btn btn-quiet" onClick={rec.cancel}>Turn microphone off</button>
          </div>
        </>
      )}

      {state === 'countdown' && (
        <div className="grid min-h-[26rem] place-items-center text-center" aria-live="off">
          <h1 className="sr-only">Voice assessment: countdown</h1>
          <div>
            <p className="mx-auto max-w-xl text-lg text-soft">{INSTRUCTION}</p>
            <div className="relative mx-auto mt-6 grid h-72 place-items-center" aria-hidden>
              <AnimatePresence mode="popLayout">
                <motion.span
                  key={count}
                  className="text-[clamp(10rem,28vw,17rem)] font-medium leading-none tracking-[-0.05em] text-accent"
                  initial={reduce ? false : { opacity: 0, scale: 0.85 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={reduce ? { opacity: 0 } : { opacity: 0, scale: 1.1 }}
                  transition={{ duration: reduce ? 0 : 0.25 }}
                >{count}</motion.span>
              </AnimatePresence>
            </div>
            <button type="button" className="btn btn-quiet mt-4" onClick={rec.cancel}>Cancel</button>
          </div>
        </div>
      )}

      {state === 'recording' && (
        <div className="min-h-[26rem] text-center">
          <h1 className="sr-only">Voice assessment: recording</h1>
          <p className="flex items-center justify-center gap-3 text-xl font-bold" role="presentation">
            <span className="inline-block h-4 w-4 rounded-full bg-[var(--danger)]" aria-hidden /> Recording
          </p>
          <p className="mt-2 text-[clamp(5rem,14vw,8rem)] font-medium leading-none tracking-[-0.04em] text-accent tabular-nums" aria-hidden>{elapsed < 1 ? 'START' : Math.floor(elapsed)}</p>
          <p className="mt-2 font-mono text-lg tabular-nums text-soft" aria-hidden>{elapsed.toFixed(1)} of {RECORD_SECONDS} seconds</p>
          <div className="mt-6 text-left"><Waveform analyser={rec.analyser} height={210} seconds={RECORD_SECONDS} /></div>
          <div className="mt-3 h-2 w-full bg-wash" role="progressbar" aria-label="Recording progress" aria-valuemin={0} aria-valuemax={RECORD_SECONDS} aria-valuenow={Math.round(elapsed)}>
            <div className="h-full bg-accent" style={{ width: `${(elapsed / RECORD_SECONDS) * 100}%` }} />
          </div>
          <p className="mt-6 text-3xl font-medium">Keep saying &ldquo;ahhh&rdquo; continuously.</p>
          <button type="button" className="btn btn-quiet mt-6" onClick={rec.cancel}>Stop and cancel</button>
        </div>
      )}

      {state === 'done' && take && (
        <>
          {heading}
          <div className="notice mt-6" role="status"><p className="font-semibold">Recording finished.</p>
            <p className="mt-1">Listen if you like. If it sounds as you intended, continue; otherwise record again. Your whole recording will be analyzed, and the software picks the steadiest short stretch of it.</p></div>
          <audio controls src={take.url} className="mt-6 w-full" aria-label="Playback of your recording" />
          <div className="mt-8 flex flex-wrap items-center gap-4">
            {continueBtn}
            <button type="button" className="btn btn-quiet btn-lg" onClick={() => { rec.discard(); setTake(null); resetResults() }}>
              <RotateCcw size={20} aria-hidden /> Record again
            </button>
          </div>
        </>
      )}
    </div>
  )
}
