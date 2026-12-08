import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { getHealth } from '../lib/api'
import type { Health } from '../lib/types'
import { AssessmentProvider, useAssessment } from './state'
import Intro from './Intro'
import VoiceStep from './VoiceStep'
import DrawingStep from './DrawingStep'
import Review from './Review'
import Analysis from './Analysis'
import Results from './Results'

export type Step = 'intro' | 'voice' | 'drawing' | 'review' | 'analysis' | 'results'
const STEPS: Step[] = ['intro', 'voice', 'drawing', 'review', 'analysis', 'results']
const LABELS: Record<Step, string> = { intro: 'Introduction', voice: 'Voice', drawing: 'Hand movement', review: 'Review', analysis: 'Analysis', results: 'Results' }

export interface StepProps { go: (s: Step, replace?: boolean) => void; health: Health | null }

function Inner() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { consent, run } = useAssessment()
  const reduce = useReducedMotion()
  const [health, setHealth] = useState<Health | null>(null)
  const [offline, setOffline] = useState(false)

  const requested = (params.get('step') as Step) || 'intro'
  const hasResults = run.status === 'done' || run.status === 'error'
  // Guards: you cannot skip consent, and results only exist after an analysis.
  let step: Step = STEPS.includes(requested) ? requested : 'intro'
  if (step !== 'intro' && !consent) step = 'intro'
  if ((step === 'results' || step === 'analysis') && !hasResults && run.status !== 'running') step = consent ? 'review' : 'intro'
  if (step === 'results' && run.status !== 'done') step = consent ? 'review' : 'intro'

  const go = useCallback((s: Step, replace = false) => navigate(`/assessment?step=${s}`, { replace }), [navigate])

  // Poll health until the models have loaded, so a sleeping/starting service is explained rather than a silent spinner.
  useEffect(() => {
    let stop = false, timer: number
    const poll = async () => {
      const h = await getHealth()
      if (stop) return
      setHealth(h); setOffline(h === null)
      if (!h || h.status === 'loading') timer = window.setTimeout(poll, 2500)
    }
    void poll()
    return () => { stop = true; clearTimeout(timer) }
  }, [])

  // Move focus to each new step's heading, but not on first load (that would skip past the skip link).
  const firstStep = useRef(true)
  useEffect(() => {
    if (firstStep.current) { firstStep.current = false; return }
    document.getElementById('step-heading')?.focus({ preventScroll: false })
  }, [step])

  const idx = STEPS.indexOf(step)
  const props: StepProps = { go, health }
  const progressSteps = STEPS.slice(0, 4)

  return (
    <div className="wrap pb-24 pt-8 md:pt-14">
      {(offline || health?.status === 'loading') && (
        <div className="notice mb-8" role="status">
          <p className="font-semibold">{offline ? 'The assessment service is not reachable yet.' : 'The assessment service is starting.'}</p>
          <p className="mt-1">
            {offline
              ? 'It may be waking up from sleep, which can take a minute or two. This page keeps checking. You can read the instructions meanwhile.'
              : 'The models are loading into memory. This usually takes under a minute. You can read the instructions meanwhile.'}
          </p>
        </div>
      )}

      <div className={idx < 4 ? 'grid-12 items-start' : ''}>
      {idx < 4 && (
        <nav aria-label="Progress" className="lg:sticky lg:top-8 lg:col-span-3">
          <ol className="m-0 grid list-none grid-cols-4 p-0 lg:grid-cols-1">
            {progressSteps.map((s, i) => (
              <li key={s} aria-current={s === step ? 'step' : undefined}
                className={`flex flex-col gap-1 border-t-2 py-2 pr-2 text-[.9rem] leading-tight lg:min-h-16 lg:flex-row lg:gap-4 lg:border-t lg:py-4 lg:text-base ${s === step ? 'border-accent text-ink' : 'border-rule text-soft'}`}>
                <span className={`font-mono text-[.75rem] lg:pt-1 ${s === step ? 'text-accent' : ''}`}>{String(i + 1).padStart(2, '0')}</span>
                <span className={s === step ? 'font-bold' : ''}>{LABELS[s]}{i < idx ? <span className="sr-only"> (done)</span> : null}</span>
              </li>
            ))}
          </ol>
        </nav>
      )}
      <div className={idx < 4 ? 'min-w-0 lg:col-span-8 lg:col-start-5' : 'mx-auto max-w-[68rem]'}>
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={step}
          initial={reduce ? false : { opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={reduce ? { opacity: 0 } : { opacity: 0, y: -6 }}
          transition={{ duration: reduce ? 0 : 0.22, ease: 'easeOut' }}
        >
          {step === 'intro' && <Intro {...props} />}
          {step === 'voice' && <VoiceStep {...props} />}
          {step === 'drawing' && <DrawingStep {...props} />}
          {step === 'review' && <Review {...props} />}
          {step === 'analysis' && <Analysis {...props} />}
          {step === 'results' && <Results {...props} />}
        </motion.div>
      </AnimatePresence>
      </div>
      </div>
    </div>
  )
}

export default function AssessmentPage() {
  return <AssessmentProvider><Inner /></AssessmentProvider>
}
