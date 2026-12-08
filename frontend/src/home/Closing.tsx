import { useLayoutEffect, useRef } from 'react'
import { gsap, safely, useStill } from '../lib/motion'
import { vowelHeight } from './shapes'
import { MARK_PATH } from '../components/Brand'

const sound = Array.from({ length: 90 }, (_, i) => {
  const h = vowelHeight(i, 90) * 52 * (i % 2 ? 1 : -1) * (1 - (i / 89) ** 2)
  return `${i ? 'L' : 'M'}${(i * 4.9).toFixed(1)} ${(130 + h).toFixed(1)}`
}).join(' ') + ' L536 130'

const hand = 'M1200 130 C1150 40 1105 40 1070 130 S995 214 960 130 S895 62 862 130 S805 178 778 130 S736 106 718 130 S690 134 664 130'

/** The two traces settle into the mark: the end of the homepage. */
export default function Closing() {
  const root = useRef<HTMLDivElement>(null)
  const still = useStill()

  useLayoutEffect(() => {
    if (still) return
    return safely(() => {
    const ctx = gsap.context(() => {
      const draw = { strokeDasharray: 1, strokeDashoffset: 1 }
      gsap.timeline({ scrollTrigger: { trigger: root.current, start: 'top 85%', end: 'bottom bottom', scrub: 0.6 } })
        .fromTo('.c-trace', draw, { strokeDashoffset: 0, ease: 'none', duration: 2 })
        .fromTo('.c-frame', draw, { strokeDashoffset: 0, duration: 0.8 }, '-=0.3')
        .fromTo('.c-mark', draw, { strokeDashoffset: 0, duration: 0.8 }, '<0.2')
        .from('.c-dot', { attr: { r: 0 }, duration: 0.2 })
        .from('.c-word', { opacity: 0, duration: 0.4 }, '<')
    }, root)
    return () => ctx.revert()
    })
  }, [still])

  return (
    <div ref={root} className="relative overflow-hidden border-t border-ink bg-paper pb-10 pt-20">
      <span data-perch className="absolute left-1/2 block h-0 w-0" style={{ top: '5rem' }} />
      <svg viewBox="0 0 1200 330" className="mx-auto block h-auto w-[max(100%,40rem)] max-w-[100rem] max-sm:-ml-[40%]" role="img" aria-label="A sound wave and a drawn wave settle into the Stillwell mark">
        <path className="c-trace" pathLength={1} d={sound} fill="none" stroke="var(--accent)" strokeWidth="2" strokeLinejoin="round" />
        <path className="c-trace" pathLength={1} d={hand} fill="none" stroke="var(--ink)" strokeWidth="2" strokeLinecap="round" />
        <g transform="translate(536 66) scale(3.2)">
          <rect className="c-frame" pathLength={1} x=".5" y=".5" width="39" height="39" fill="var(--surface)" stroke="var(--ink)" strokeWidth=".8" />
          <path className="c-mark" pathLength={1} d={MARK_PATH} fill="none" stroke="var(--accent)" strokeWidth="2.4" strokeLinecap="round" />
          <circle className="c-dot" cx="35" cy="20" r="2.1" fill="var(--ink)" />
        </g>
        <text className="c-word" x="600" y="288" textAnchor="middle" fontSize="76" fontWeight="500" letterSpacing="-3" fill="var(--ink)">Stillwell</text>
      </svg>
    </div>
  )
}
