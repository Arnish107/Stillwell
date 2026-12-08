import { useEffect, useRef, type RefObject } from 'react'

/** Oscilloscope of the real microphone signal (AnalyserNode time-domain data). Decorative for screen readers. */
export function Waveform({ analyser, height = 120 }: { analyser: RefObject<AnalyserNode | null>; height?: number }) {
  const canvas = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const c = canvas.current!
    const g = c.getContext('2d')!
    let raf = 0
    const color = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#315c4b'
    const rule = getComputedStyle(document.documentElement).getPropertyValue('--rule').trim() || '#dadfd8'
    const draw = () => {
      const dpr = window.devicePixelRatio || 1
      const w = c.clientWidth, h = c.clientHeight
      if (c.width !== w * dpr || c.height !== h * dpr) { c.width = w * dpr; c.height = h * dpr }
      g.setTransform(dpr, 0, 0, dpr, 0, 0)
      g.clearRect(0, 0, w, h)
      g.strokeStyle = rule; g.lineWidth = 1
      g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke()
      const a = analyser.current
      if (a) {
        const buf = new Float32Array(a.fftSize)
        a.getFloatTimeDomainData(buf)
        g.strokeStyle = color; g.lineWidth = 2.5; g.lineJoin = 'round'
        g.beginPath()
        const gain = 3 // display scaling only: quiet voices are still visible
        for (let i = 0; i < buf.length; i++) {
          const x = (i / (buf.length - 1)) * w
          const y = h / 2 - Math.max(-1, Math.min(1, buf[i] * gain)) * (h / 2 - 3)
          if (i) g.lineTo(x, y)
          else g.moveTo(x, y)
        }
        g.stroke()
      }
      raf = requestAnimationFrame(draw)
    }
    raf = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(raf)
  }, [analyser])

  return <canvas ref={canvas} aria-hidden="true" className="block w-full border border-rule bg-surface" style={{ height }} />
}
