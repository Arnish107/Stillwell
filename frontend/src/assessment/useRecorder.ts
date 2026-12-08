import { useCallback, useEffect, useRef, useState } from 'react'

export type RecState = 'idle' | 'preparing' | 'ready' | 'countdown' | 'recording' | 'done' | 'denied' | 'unsupported' | 'error'
export const RECORD_SECONDS = 10

const MIME_CANDIDATES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', 'audio/mp4']

export interface Take { blob: Blob; url: string; mime: string }

/**
 * Microphone lifecycle for the sustained-vowel task.
 *   prepare()  -> permission + stream + analyser + MediaRecorder created, NOT recording
 *   begin()    -> 3,2,1 countdown; MediaRecorder.start() is called in the same tick that "START" is shown
 *   (auto)     -> stop() is scheduled for exactly RECORD_SECONDS after start; the user never has to stop it
 * The microphone stream is released as soon as the recording ends, is cancelled, or the component unmounts.
 */
export function useRecorder() {
  const [state, setState] = useState<RecState>('idle')
  const [count, setCount] = useState<number | null>(null)
  const [elapsed, setElapsed] = useState(0)
  const [level, setLevel] = useState(0)
  const [take, setTake] = useState<Take | null>(null)
  const [announce, setAnnounce] = useState('')
  const [processing, setProcessing] = useState<{ agc?: boolean; ns?: boolean; ec?: boolean } | null>(null)

  const stream = useRef<MediaStream | null>(null)
  const ctx = useRef<AudioContext | null>(null)
  const analyser = useRef<AnalyserNode | null>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const chunks = useRef<Blob[]>([])
  const timers = useRef<number[]>([])
  const raf = useRef<number>(0)
  const cancelled = useRef(false)
  const startedAt = useRef(0)

  const clearTimers = () => { timers.current.forEach(clearTimeout); timers.current = [] }
  const release = useCallback(() => {
    cancelAnimationFrame(raf.current)
    clearTimers()
    stream.current?.getTracks().forEach((t) => t.stop())
    stream.current = null
    void ctx.current?.close().catch(() => {})
    ctx.current = null
    analyser.current = null
    setLevel(0)
  }, [])

  useEffect(() => () => {
    cancelled.current = true
    if (recorder.current && recorder.current.state !== 'inactive') recorder.current.stop()
    release()
  }, [release])

  // Live level for the "microphone ready" meter. Reads real samples; nothing is stored.
  const meterLoop = useCallback(() => {
    const a = analyser.current
    if (!a) return
    const buf = new Float32Array(a.fftSize)
    let last = 0
    const tick = (now: number) => {
      if (!analyser.current) return
      if (now - last > 60) {
        a.getFloatTimeDomainData(buf)
        let s = 0
        for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i]
        setLevel(Math.sqrt(s / buf.length))
        last = now
      }
      raf.current = requestAnimationFrame(tick)
    }
    raf.current = requestAnimationFrame(tick)
  }, [])

  const prepare = useCallback(async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') { setState('unsupported'); return }
    setState('preparing')
    try {
      const s = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 },
      })
      stream.current = s
      const st = s.getAudioTracks()[0]?.getSettings() as MediaTrackSettings
      const on = (v: unknown) => v === true || (typeof v === 'string' && v !== 'false' && v !== 'none')
      setProcessing({ agc: on(st.autoGainControl), ns: on(st.noiseSuppression), ec: on(st.echoCancellation) })
      const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      ctx.current = new AC()
      if (ctx.current.state === 'suspended') await ctx.current.resume()
      const src = ctx.current.createMediaStreamSource(s)
      analyser.current = ctx.current.createAnalyser()
      analyser.current.fftSize = 2048
      src.connect(analyser.current) // deliberately not connected to the speakers: no feedback, nothing played
      const mimeType = MIME_CANDIDATES.find((m) => MediaRecorder.isTypeSupported(m))
      recorder.current = new MediaRecorder(s, mimeType ? { mimeType } : undefined)
      cancelled.current = false
      meterLoop()
      setState('ready')
      setAnnounce('Microphone is ready.')
    } catch (e) {
      release()
      const name = (e as DOMException)?.name
      setState(name === 'NotAllowedError' || name === 'SecurityError' ? 'denied' : 'error')
    }
  }, [meterLoop, release])

  const finish = useCallback(() => {
    const rec = recorder.current
    if (!rec) return
    const mime = rec.mimeType || 'audio/webm'
    release()
    if (cancelled.current) { chunks.current = []; setState('idle'); return }
    const blob = new Blob(chunks.current, { type: mime })
    chunks.current = []
    setTake({ blob, url: URL.createObjectURL(blob), mime })
    setState('done')
    setAnnounce('Recording complete. You can listen to it, record again, or continue.')
  }, [release])

  const begin = useCallback(() => {
    const rec = recorder.current
    if (!rec || state !== 'ready') return
    cancelAnimationFrame(raf.current) // stop the idle meter; the recording view reads the analyser itself
    setState('countdown')
    setCount(3); setAnnounce('Three')
    timers.current.push(
      window.setTimeout(() => { setCount(2); setAnnounce('Two') }, 1000),
      window.setTimeout(() => { setCount(1); setAnnounce('One') }, 2000),
      window.setTimeout(() => {
        // Recording starts here, at zero, in the same tick that START is shown. No delay is added.
        chunks.current = []
        rec.ondataavailable = (e) => { if (e.data.size) chunks.current.push(e.data) }
        rec.onstop = finish
        rec.start()
        startedAt.current = performance.now()
        setCount(0); setState('recording'); setElapsed(0)
        setAnnounce('Start. Say ahhh now and keep going.')
        timers.current.push(
          window.setTimeout(() => setAnnounce('Halfway. Keep saying ahhh.'), 5000),
          window.setTimeout(() => { if (rec.state !== 'inactive') rec.stop() }, RECORD_SECONDS * 1000),
        )
        const loop = () => {
          setElapsed(Math.min(RECORD_SECONDS, (performance.now() - startedAt.current) / 1000))
          raf.current = requestAnimationFrame(loop)
        }
        raf.current = requestAnimationFrame(loop)
      }, 3000),
    )
  }, [finish, state])

  const cancel = useCallback(() => {
    cancelled.current = true
    const rec = recorder.current
    if (rec && rec.state !== 'inactive') rec.stop() // finish() sees the flag and discards
    else { release(); setState('idle') }
    clearTimers()
    setCount(null); setElapsed(0)
    setAnnounce('Cancelled. Nothing was kept.')
  }, [release])

  const discard = useCallback(() => {
    setTake((t) => { if (t) URL.revokeObjectURL(t.url); return null })
    setState('idle'); setCount(null); setElapsed(0)
  }, [])

  const adopt = useCallback((t: Take) => { setTake(t); setState('done') }, [])

  return { state, count, elapsed, level, take, announce, processing, analyser, prepare, begin, cancel, discard, adopt }
}
