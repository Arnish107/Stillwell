import { useLayoutEffect, useRef, useState } from 'react'
import { gsap, safely, ScrollTrigger, useStill, useWide } from '../lib/motion'
import { drawnWave, toPath, vowelHeight } from './shapes'

/** The same 49 marks are rearranged at every stage, so one object can be followed from microphone to result. */
const N = 49

interface Mark { x: number; y: number; w: number; h: number; fill: string; o: number }

const A = 'var(--accent)', M = 'var(--accent-muted)', I = 'var(--ink)', S = 'var(--accent-soft)', B = '#1f4fd1'
const each = (fn: (i: number) => Mark) => Array.from({ length: N }, (_, i) => fn(i))

const wave = drawnWave(96, 148, 368, 250, 3, N)
// which of the 7 x 7 cells the drawn line passes through
const inked = new Set(drawnWave(100, 130, 360, 300, 3, 240).map((p) =>
  Math.min(6, Math.max(0, Math.floor((p.y - 110) / 50))) * 7 + Math.min(6, Math.max(0, Math.floor((p.x - 90) / 54.3)))))

// network: columns of 14, 12, 10, 8, 3 and 2 nodes
const NET = [14, 12, 10, 8, 3, 2].flatMap((count, col) =>
  Array.from({ length: count }, (_, r) => ({ x: 70 + col * 84, y: 280 + (r - (count - 1) / 2) * 25, col })))

// 13 feature rows, 3 or 4 segments each
const ROWS = Array.from({ length: 13 }, (_, row) => (row < 10 ? 4 : 3)).flatMap((count, row) =>
  Array.from({ length: count }, (_, seg) => ({ row, seg, count })))

const LAYOUT: Mark[][] = [
  // 1. microphone check: a quiet, almost flat line
  each((i) => ({ x: 44 + i * 9.7, y: 276 - (i % 7 === 3 ? 5 : 0), w: 5, h: i % 7 === 3 ? 18 : 8, fill: M, o: 1 })),
  // 2. sustained vowel
  each((i) => { const h = vowelHeight(i, N) * 210; return { x: 44 + i * 9.7, y: 280 - h / 2, w: 5, h, fill: A, o: 1 } }),
  // 3. thirteen measurements
  each((i) => {
    const { row, seg } = ROWS[i]
    const len = 120 + ((row * 67) % 150)
    return { x: 190 + seg * (len / 4 + 2), y: 82 + row * 31, w: len / 4, h: 14, fill: row < 5 ? A : row < 11 ? M : I, o: 1 }
  }),
  // 4. the drawing, as dabs of blue pencil on a photographed sheet
  each((i) => ({ x: wave[i].x - 5, y: wave[i].y - 5, w: 10, h: 10, fill: B, o: 1 })),
  // 5. trimmed, squared and sampled
  each((i) => ({ x: 130 + (i % 7) * 43, y: 130 + Math.floor(i / 7) * 43, w: 41, h: 41, fill: inked.has(i) ? I : S, o: 1 })),
  // 6. into the network
  each((i) => ({ x: NET[i].x - 8, y: NET[i].y - 8, w: 16, h: 16, fill: NET[i].col === 5 ? (NET[i].y < 280 ? A : S) : NET[i].col % 2 ? M : A, o: 1 })),
  // 7. the result sheet: the marks become its lines of text
  each((i) => {
    const row = Math.floor(i / 7), col = i % 7
    const w = [52, 40, 64, 34, 56, 44, 30][(col + row) % 7]
    const x = 104 + [52, 40, 64, 34, 56, 44, 30].slice(0, col).reduce((a, _, k) => a + [52, 40, 64, 34, 56, 44, 30][(k + row) % 7] * 0.82 + 6, 0)
    return { x, y: 272 + row * 23, w: w * 0.82, h: 7, fill: S, o: row < 6 ? 1 : 0 }
  }),
]

export const STAGES = [
  { name: 'Prepare the microphone', text: 'You allow the microphone and make a test sound. A live line shows that it can hear you. Nothing is recorded yet.' },
  { name: 'Hold one vowel', text: 'After a three-second countdown you say “ahhh” for ten seconds. Recording starts and stops by itself, and you can listen back or try again.' },
  { name: 'Measure the voice', text: 'The software finds the steadiest 0.2-second stretch and measures 13 things about it: five kinds of jitter, six of shimmer and two of noise.' },
  { name: 'Add your drawing', text: 'You draw a wave in blue on white paper, then photograph or scan it. PNG, JPEG and PDF files are accepted.' },
  { name: 'Prepare the image', text: 'Blank paper around the line is trimmed and the picture is resized once to 224 × 224 pixels. The squares here are a coarse stand-in for those pixels.' },
  { name: 'Run the models', text: 'The image goes through a neural network and the 13 measurements through a logistic regression. Both were trained beforehand; nothing learns from your files.' },
  { name: 'Read one result', text: 'You see a single result with its limits. In this version it is based on the drawing: the voice model has not earned a place in it.' },
]

const mono = { fontFamily: 'var(--font-mono)', fontSize: 15, fill: 'var(--ink-soft)' }

function Backdrop({ stage }: { stage: number }) {
  switch (stage) {
    case 0: return (<>
      <path d="M44 280 H516" stroke="var(--rule)" />
      <g fill="none" stroke={I} strokeWidth="2"><rect x="256" y="110" width="48" height="78" rx="24" /><path d="M238 158 C238 218 322 218 322 158 M280 204 V232 M258 232 H302" /></g>
      <text x="280" y="360" textAnchor="middle" style={mono}>listening, not recording</text></>)
    case 1: return (<>
      <path d="M44 440 H516 M44 432 V448 M280 436 V444 M516 432 V448" stroke={I} fill="none" />
      <g style={mono}><text x="44" y="472">0 s</text><text x="280" y="472" textAnchor="middle">5 s</text><text x="516" y="472" textAnchor="end">10 s</text>
        <text x="44" y="108" style={{ fill: 'var(--danger)' }}>● recording</text></g></>)
    case 2: return (<>
      <g style={mono}><text x="40" y="156">jitter × 5</text><text x="40" y="342">shimmer × 6</text><text x="40" y="450">noise × 2</text></g>
      <path d="M172 82 V227 M172 237 V413 M172 423 V468" stroke={I} strokeWidth="1.4" fill="none" /></>)
    case 3: return (<>
      <rect x="56" y="100" width="448" height="344" fill="#fff" stroke={I} strokeWidth="1.2" transform="rotate(-2.4 280 272)" />
      <path d={toPath(wave)} fill="none" stroke={B} strokeWidth="2" opacity=".55" />
      <text x="56" y="486" style={mono}>photo or scan of your page</text></>)
    case 4: return (<>
      <g fill="none" stroke={I} strokeWidth="2"><path d="M110 140 V110 H140 M420 110 H450 V140 M450 420 V450 H420 M140 450 H110 V420" /></g>
      <text x="280" y="492" textAnchor="middle" style={mono}>224 × 224 pixels</text></>)
    case 5: return (<>
      <g stroke={M} strokeWidth=".6" opacity=".5">
        {NET.flatMap((a, i) => NET.filter((b, j) => b.col === a.col + 1 && (i + j) % 5 === 0).map((b, k) => <path key={`${i}-${k}`} d={`M${a.x} ${a.y} L${b.x} ${b.y}`} />))}
      </g>
      <g style={mono}><text x="70" y="500">image network</text><text x="490" y="226" textAnchor="middle">2 groups</text></g>
      <text x="70" y="62" style={mono}>voice: scored separately, not used</text>
      <path d="M70 76 H300" stroke="var(--control-border)" strokeDasharray="5 5" /></>)
    default: return (<>
      <rect x="72" y="90" width="416" height="380" fill="#fff" stroke={I} strokeWidth="1.2" />
      <g fill={I}><text x="104" y="136" style={mono}>Assessment result</text>
        <text x="104" y="184" fontSize="30" fontWeight="500">Closer to one of</text><text x="104" y="220" fontSize="30" fontWeight="500">two training groups</text></g>
      <path d="M104 246 H456" stroke="var(--rule)" />
      <text x="104" y="446" style={{ ...mono, fill: A }}>not a diagnosis</text></>)
  }
}

export default function Story() {
  const [stage, setStage] = useState(0)
  const still = useStill()
  const wide = useWide()
  const svg = useRef<SVGSVGElement>(null)
  const steps = useRef<HTMLOListElement>(null)

  // the height on screen that decides which step is current; lower on narrow screens, where the canvas fills the top half
  const line = wide ? 0.55 : 0.78

  // Native scrolling: ScrollTrigger only reports which step is in view. It never moves or pins the page.
  useLayoutEffect(() => {
    const at = `${line * 100}%`
    return safely(() => {
    const ctx = gsap.context(() => {
      steps.current!.querySelectorAll('li').forEach((li, i) => {
        ScrollTrigger.create({ trigger: li, start: `top ${at}`, end: `bottom ${at}`, onToggle: (t) => { if (t.isActive) setStage(i) } })
      })
    })
    return () => ctx.revert()
    })
  }, [line])

  useLayoutEffect(() => {
    const marks = svg.current!.querySelectorAll('rect.mark')
    const layers = svg.current!.querySelectorAll('g.layer')
    try {
      LAYOUT[stage].forEach((m, i) => {
        gsap.to(marks[i], {
          attr: { x: m.x, y: m.y, width: m.w, height: m.h, rx: stage === 5 ? 8 : 0 }, fill: m.fill, opacity: m.o,
          duration: still ? 0 : 0.75, delay: still ? 0 : i * 0.006, ease: 'power3.inOut', overwrite: true,
        })
      })
      layers.forEach((g, i) => gsap.to(g, { opacity: i === stage ? 1 : 0, duration: still ? 0 : 0.4, delay: still || i !== stage ? 0 : 0.3, overwrite: true }))
    } catch {
      // no animation library: place everything directly
      LAYOUT[stage].forEach((m, i) => Object.entries({ x: m.x, y: m.y, width: m.w, height: m.h, fill: m.fill, opacity: m.o }).forEach(([k, v]) => marks[i].setAttribute(k, String(v))))
      layers.forEach((g, i) => g.setAttribute('opacity', i === stage ? '1' : '0'))
    }
  }, [stage, still])

  const jump = (i: number) => {
    setStage(i)
    const box = steps.current!.children[i].getBoundingClientRect()
    window.scrollTo({ top: window.scrollY + box.top + box.height / 2 - window.innerHeight * line, behavior: still ? 'auto' : 'smooth' })
  }

  return (
    <div className="grid-12 items-start">
      <div className="sticky top-0 z-10 bg-paper pt-2 lg:order-2 lg:col-span-7 lg:col-start-6 lg:top-6 lg:pt-0">
        <figure className="plate m-0">
          <div className="plate-bar">
            <p className="label" aria-live="polite">Stage {stage + 1} of {STAGES.length}: {STAGES[stage].name}</p>
          </div>
          <svg ref={svg} viewBox="0 0 560 540" className="mx-auto block h-auto max-h-[38svh] w-full lg:max-h-[calc(100svh-11rem)]"
            role="img" aria-label={`Illustration of stage ${stage + 1}, ${STAGES[stage].name}`}>
            {STAGES.map((_, i) => <g key={i} className="layer" opacity={i === 0 ? 1 : 0}><Backdrop stage={i} /></g>)}
            {LAYOUT[0].map((m, i) => <rect key={i} className="mark" x={m.x} y={m.y} width={m.w} height={m.h} fill={m.fill} />)}
          </svg>
          <div className="grid grid-cols-7 border-t border-rule bg-surface" role="group" aria-label="Jump to a stage">
            {STAGES.map((s, i) => (
              <button key={s.name} type="button" onClick={() => jump(i)} aria-current={i === stage ? 'step' : undefined} aria-label={`Stage ${i + 1}: ${s.name}`}
                className={`min-h-11 cursor-pointer border-0 border-r border-rule font-mono text-[.8rem] last:border-r-0 ${i === stage ? 'bg-ink text-white' : 'bg-transparent text-soft hover:bg-wash'}`}>
                {i + 1}
              </button>
            ))}
          </div>
        </figure>
      </div>
      <ol ref={steps} className="m-0 list-none p-0 lg:order-1 lg:col-span-4 lg:row-start-1">
        {STAGES.map((s, i) => (
          <li key={s.name} className="flex min-h-[42svh] flex-col justify-center border-b border-rule py-10 last:border-b-0 lg:min-h-[72svh]">
            <p className="label" aria-hidden>{String(i + 1).padStart(2, '0')}</p>
            <h3 className="mt-3 text-[clamp(1.7rem,1.6vw+1rem,2.4rem)]">{s.name}</h3>
            <p className="mt-4 max-w-md text-soft">{s.text}</p>
          </li>
        ))}
      </ol>
    </div>
  )
}
