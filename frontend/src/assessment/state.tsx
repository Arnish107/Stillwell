import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { analyse, getModelInfo } from '../lib/api'
import type { AnalysisResult, ApiError, FusionInfo } from '../lib/types'
import type { Take } from './useRecorder'

export interface Drawing { file: File; page: number; rotate: number; crop: boolean; pageCount: number; previewUrl: string; width: number; height: number }

export type Run =
  | { status: 'idle' }
  | { status: 'running'; stage: 'sending' | 'analysing'; progress: number }
  | { status: 'done'; data: AnalysisResult }
  | { status: 'error'; error: ApiError }

interface Ctx {
  consent: boolean; setConsent: (b: boolean) => void
  take: Take | null; setTake: (t: Take | null) => void
  drawing: Drawing | null; setDrawing: (d: Drawing | null) => void
  run: Run
  fusion: FusionInfo | null   // the weights the loaded model uses (from /api/model-info); null until known
  analysing: boolean
  startAnalysis: () => void
  cancelAnalysis: () => void
  resetResults: () => void
}

const C = createContext<Ctx | null>(null)
export const useAssessment = () => { const c = useContext(C); if (!c) throw new Error('outside provider'); return c }

/** Everything lives in memory only. Nothing is written to storage; a refresh starts over. */
export function AssessmentProvider({ children }: { children: ReactNode }) {
  const [consent, setConsent] = useState(false)
  const [take, setTake] = useState<Take | null>(null)
  const [drawing, setDrawing] = useState<Drawing | null>(null)
  const [run, setRun] = useState<Run>({ status: 'idle' })
  const [analysing, setAnalysing] = useState(false)
  const [fusion, setFusion] = useState<FusionInfo | null>(null)
  useEffect(() => {
    let alive = true, timer: number
    const get = async () => {
      const i = (await getModelInfo()) as { fusion?: FusionInfo | null } | null
      if (!alive) return
      if (i?.fusion) setFusion(i.fusion); else timer = window.setTimeout(get, 3000)   // the service may still be starting
    }
    void get()
    return () => { alive = false; clearTimeout(timer) }
  }, [])
  const abort = useRef<AbortController | null>(null)

  const resetResults = useCallback(() => setRun({ status: 'idle' }), [])

  const startAnalysis = useCallback(() => {
    const ac = new AbortController()
    abort.current = ac
    setAnalysing(true)
    setRun({ status: 'running', stage: 'sending', progress: 0 })
    void (async () => {
      const r = await analyse(take?.blob ?? null, drawing, (f) => setRun({ status: 'running', stage: f >= 1 ? 'analysing' : 'sending', progress: f }), ac.signal)
      if (ac.signal.aborted) return
      setRun(r.ok ? { status: 'done', data: r.data } : { status: 'error', error: r.error })
      setAnalysing(false)
    })()
  }, [take, drawing])

  const cancelAnalysis = useCallback(() => { abort.current?.abort(); setAnalysing(false); resetResults() }, [resetResults])

  const value = useMemo(() => ({
    consent, setConsent, take, setTake, drawing, setDrawing, run, fusion, analysing, startAnalysis, cancelAnalysis, resetResults,
  }), [consent, take, drawing, run, fusion, analysing, startAnalysis, cancelAnalysis, resetResults])
  return <C.Provider value={value}>{children}</C.Provider>
}
