import { useLayoutEffect, useMemo, useRef, useState } from 'react'
import { gsap, safely, useStill } from '../lib/motion'
import { drawnWave, toPath, vowelHeight } from './shapes'

const BARS = [0.5, 0.34, 0.62, 0.44, 0.28, 0.74, 0.56, 0.4, 0.66, 0.48, 0.3, 0.58, 0.82] // 13 measurements, illustrative only
const GRID = 8
const CELL = 14

/**
 * The hero plate: the two inputs are drawn, turned into what each model actually receives (13 voice measurements, a small
 * image), passed through the two models, and only the drawing branch reaches the result, which is how this version works.
 */
export default function HeroCanvas() {
  const root = useRef<SVGSVGElement>(null)
  const timeline = useRef<gsap.core.Timeline | null>(null)
  const still = useStill()
  const [done, setDone] = useState(false)

  const voice = useMemo(() => {
    const n = 61
    return Array.from({ length: n }, (_, i) => {
      const h = vowelHeight(i, n) * 44 * (i % 2 ? 1 : -1)
      return `${i ? 'L' : 'M'}${(36 + i * 4.1).toFixed(1)} ${(104 + h).toFixed(1)}`
    }).join(' ')
  }, [])
  const wave = useMemo(() => drawnWave(366, 66, 236, 82, 3, 96), [])
  const cells = useMemo(() => {
    const gx = 429, gy = 214
    const hit = new Map<number, { x: number; y: number }>()
    for (const p of wave) {
      const cx = Math.min(GRID - 1, Math.max(0, Math.floor(((p.x - 362) / 244) * GRID)))
      const cy = Math.min(GRID - 1, Math.max(0, Math.floor(((p.y - 60) / 100) * GRID)))
      if (!hit.has(cy * GRID + cx)) hit.set(cy * GRID + cx, p)
    }
    return Array.from({ length: GRID * GRID }, (_, i) => ({
      x: gx + (i % GRID) * CELL, y: gy + Math.floor(i / GRID) * CELL, from: hit.get(i),
    }))
  }, [wave])

  useLayoutEffect(() => {
    if (still) return
    return safely(() => {
    const ctx = gsap.context(() => {
      const draw = { strokeDasharray: 1, strokeDashoffset: 1 }
      const tl = gsap.timeline({ defaults: { ease: 'power2.inOut' }, onComplete: () => setDone(true) })
      tl.fromTo('.h-grid', draw, { strokeDashoffset: 0, duration: 0.7, stagger: 0.025 })
        .from('.h-in-label', { opacity: 0, duration: 0.3 }, '<0.3')
        .fromTo('.h-voice', draw, { strokeDashoffset: 0, duration: 1.3, ease: 'none' })
        .fromTo('.h-wave', draw, { strokeDashoffset: 0, duration: 1.5, ease: 'power1.inOut' }, '<0.35')
        // each measurement bar is pulled down out of the waveform it was measured from
        .from('.h-bar', { attr: { x: (i: number) => 48 + i * 18.6, y: 96, width: 3, height: 18 }, opacity: 0, duration: 0.8, stagger: 0.045 }, '+=0.15')
        // each inked pixel travels from the point on the line that produced it
        .from('.h-ink', { attr: { x: (_: number, el: SVGElement) => Number(el.dataset.x) - 3, y: (_: number, el: SVGElement) => Number(el.dataset.y) - 3, width: 6, height: 6 }, opacity: 0, duration: 0.9, stagger: 0.022 }, '<')
        .from('.h-blank', { opacity: 0, duration: 0.5 }, '-=0.5')
        .from('.h-rep-label', { opacity: 0, duration: 0.3 }, '<')
        .fromTo('.h-link1', draw, { strokeDashoffset: 0, duration: 0.45 })
        .from('.h-model', { opacity: 0, scale: 0.9, transformOrigin: '50% 50%', duration: 0.35, stagger: 0.1 }, '-=0.15')
        .from('.h-node', { attr: { r: 0 }, duration: 0.25, stagger: 0.03 }, '<')
        .fromTo('.h-link2', draw, { strokeDashoffset: 0, duration: 0.6 })
        .from('.h-stub', { opacity: 0, duration: 0.3 }, '<0.2')
        .from('.h-out', { opacity: 0, attr: { height: 4 }, duration: 0.45 }, '-=0.1')
        .from('.h-out-text', { opacity: 0, duration: 0.3 })
      timeline.current = tl
    }, root)
    return () => { ctx.revert(); timeline.current = null }
    })
  }, [still])

  const replay = () => { setDone(false); timeline.current?.restart() }
  const mono = { fontFamily: 'var(--font-mono)', fontSize: 15, fill: 'var(--ink-soft)' }

  return (
    <figure className="plate relative m-0">
      <figcaption className="plate-bar">
        <span className="label">How it works, illustrated. Not patient data.</span>
        {!still && <button type="button" className="chip !min-h-9 !px-3 !py-1 text-[.9rem]" onClick={replay} disabled={!done} style={{ opacity: done ? 1 : 0.35 }}>Replay</button>}
      </figcaption>
      <svg ref={root} viewBox="0 0 640 590" className="block h-auto w-full" role="img"
        aria-label="Illustration of the process. A voice waveform becomes 13 measurements and goes to a voice model, whose output is not used in the result. A hand-drawn wave becomes a small image and goes to an image model, whose output forms the assessment result.">
        <g stroke="var(--rule)" strokeWidth="1" fill="none">
          {[36, 178, 342, 472].map((y) => <path key={y} className="h-grid" pathLength={1} d={`M16 ${y} H624`} />)}
          <path className="h-grid" pathLength={1} d="M320 16 V470" />
        </g>

        <g style={mono}>
          <text className="h-in-label" x="36" y="26">Voice: “ahhh”</text>
          <text className="h-in-label" x="348" y="26">Hand-drawn wave</text>
          <text className="h-rep-label" x="36" y="202">13 measurements</text>
          <text className="h-rep-label" x="348" y="202">Prepared image</text>
        </g>

        <path className="h-voice" pathLength={1} d={voice} fill="none" stroke="var(--accent)" strokeWidth="2" strokeLinejoin="round" />
        <path className="h-wave" pathLength={1} d={toPath(wave)} fill="none" stroke="var(--ink)" strokeWidth="2.4" strokeLinejoin="round" strokeLinecap="round" />

        {BARS.map((v, i) => <rect key={i} className="h-bar" x={44 + i * 19} y={322 - v * 96} width="11" height={v * 96} fill="var(--accent)" />)}
        {cells.map((c, i) => c.from
          ? <rect key={i} className="h-ink" data-x={c.from.x} data-y={c.from.y} x={c.x} y={c.y} width={CELL - 2} height={CELL - 2} fill="var(--ink)" />
          : <rect key={i} className="h-blank" x={c.x} y={c.y} width={CELL - 2} height={CELL - 2} fill="var(--paper-2)" />)}

        <g stroke="var(--control-border)" strokeWidth="1.4" fill="none">
          <path className="h-link1" pathLength={1} d="M165 330 V362" />
          <path className="h-link1" pathLength={1} d="M485 330 V362" />
        </g>

        {[{ x: 165, name: 'Logistic regression' }, { x: 485, name: 'MobileNetV2' }].map((m) => (
          <g key={m.name} className="h-model">
            <rect x={m.x - 105} y="364" width="210" height="84" fill="var(--surface)" stroke="var(--ink)" strokeWidth="1.2" />
            {[-48, -24, 0, 24, 48].map((dx) => <circle key={dx} className="h-node" cx={m.x + dx} cy="392" r="5.5" fill="var(--accent-soft)" stroke="var(--accent)" />)}
            <path d={`M${m.x - 48} 392 H${m.x + 48}`} stroke="var(--accent)" strokeWidth=".8" />
            <text x={m.x} y="431" textAnchor="middle" style={{ ...mono, fill: 'var(--ink)' }}>{m.name}</text>
          </g>
        ))}

        <path className="h-link2" pathLength={1} d="M485 448 V492 H320 V508" fill="none" stroke="var(--accent)" strokeWidth="2.2" />
        <g className="h-stub">
          <path d="M165 448 V484" fill="none" stroke="var(--control-border)" strokeWidth="1.4" strokeDasharray="5 5" />
          <path d="M153 486 H177" stroke="var(--ink)" strokeWidth="2" />
          <text x="165" y="505" textAnchor="middle" style={{ ...mono, fontSize: 14 }}>not used in result</text>
        </g>

        <rect className="h-out" x="150" y="514" width="340" height="62" fill="var(--ink)" />
        <g className="h-out-text" textAnchor="middle">
          <text x="320" y="541" fontSize="19" fill="#fff">Assessment result</text>
          <text x="320" y="563" style={{ ...mono, fontSize: 13, fill: '#bfccb6' }}>closer to one of two training groups</text>
        </g>
      </svg>
    </figure>
  )
}
