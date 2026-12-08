import { useEffect, useRef, type RefObject } from 'react'

const SLOTS = 200

/**
 * The real microphone signal (AnalyserNode time-domain samples). Decorative for screen readers.
 * With `seconds` set it also builds a timeline of the loudness actually heard, filling from left to right as you record.
 * Nothing here is stored or sent; it only draws.
 */
export function Waveform({ analyser, height = 120, seconds }: { analyser: RefObject<AnalyserNode | null>; height?: number; seconds?: number }) {
  const canvas = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const c = canvas.current!
    const g = c.getContext('2d')!
    const css = getComputedStyle(document.documentElement)
    const token = (name: string, fallback: string) => css.getPropertyValue(name).trim() || fallback
    const accent = token('--accent', '#1d4fb2'), ink = token('--ink', '#0d1a33'), rule = token('--rule', '#c5d3e8')
    const heard = new Float32Array(SLOTS).fill(-1)
    const started = performance.now()
    let raf = 0, buf = new Float32Array(2048), filled = 0

    const draw = () => {
      const dpr = window.devicePixelRatio || 1
      const w = c.clientWidth, h = c.clientHeight
      if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr) }
      g.setTransform(dpr, 0, 0, dpr, 0, 0)
      g.clearRect(0, 0, w, h)
      const traceHeight = seconds ? h * 0.58 : h
      const mid = traceHeight / 2
      g.strokeStyle = rule; g.lineWidth = 1
      g.beginPath(); g.moveTo(0, mid); g.lineTo(w, mid); g.stroke()

      const a = analyser.current
      let level = 0
      if (a) {
        if (buf.length !== a.fftSize) buf = new Float32Array(a.fftSize)
        a.getFloatTimeDomainData(buf)
        g.strokeStyle = accent; g.lineWidth = 2; g.lineJoin = 'round'
        g.beginPath()
        const gain = 3 // display scaling only: quiet voices are still visible
        for (let i = 0; i < buf.length; i++) {
          const x = (i / (buf.length - 1)) * w
          const y = mid - Math.max(-1, Math.min(1, buf[i] * gain)) * (mid - 3)
          if (i) g.lineTo(x, y)
          else g.moveTo(x, y)
          level += buf[i] * buf[i]
        }
        g.stroke()
        level = Math.sqrt(level / buf.length)
      }

      if (seconds) {
        const base = h - 22, band = h - traceHeight - 30
        const now = Math.min(SLOTS - 1, Math.floor(((performance.now() - started) / (seconds * 1000)) * SLOTS))
        for (; filled <= now; filled++) heard[filled] = level
        for (let i = 0; i < SLOTS; i++) {
          const x = (i / SLOTS) * w
          const v = heard[i]
          const bar = v < 0 ? 2 : Math.max(2, Math.min(1, v * 5) * band)
          g.fillStyle = v < 0 ? rule : ink
          g.fillRect(x, base - bar, Math.max(1, w / SLOTS - 1), bar)
        }
        g.fillStyle = ink
        g.font = `12px ${token('--font-mono', 'monospace')}, monospace`
        g.textBaseline = 'bottom'
        g.textAlign = 'left'; g.fillText('0 s', 2, h - 3)
        g.textAlign = 'right'; g.fillText(`${seconds} s`, w - 2, h - 3)
      }
      raf = requestAnimationFrame(draw)
    }
    raf = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(raf)
  }, [analyser, seconds])

  return <canvas ref={canvas} aria-hidden="true" className="plate block w-full" style={{ height }} />
}
