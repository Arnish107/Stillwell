import { useEffect, useRef, useState, type RefObject } from 'react'
import { gsap, safely, ScrollTrigger, useStill, useWide } from '../lib/motion'

const SIZE = 46
// Remembered for this visit only. Nothing is written to the browser's storage (see the privacy page).
let chosen = true

/**
 * "Ripple", Stillwell's small companion: a drop of water wearing the wave from the mark. It sits on the top edge of a few
 * homepage illustrations (elements marked data-perch) and hops to the next as you scroll. It never follows the cursor,
 * never receives clicks, exists only on this page, and is absent when reduced motion is requested or on narrow screens.
 */
export default function Companion({ page }: { page: RefObject<HTMLDivElement | null> }) {
  const still = useStill()
  const wide = useWide()
  const [on, setOn] = useState(() => chosen)
  const body = useRef<HTMLDivElement>(null)
  const squash = useRef<SVGSVGElement>(null)
  const available = wide && !still

  // a passive effect: the parent's ref is not attached yet when a child's layout effect runs
  useEffect(() => {
    if (!on || !available || !page.current || !body.current) return
    const el = body.current, host = page.current
    return safely(() => {
    let current: HTMLElement | null = null

    const spot = (perch: HTMLElement) => {
      const p = perch.getBoundingClientRect(), base = page.current!.getBoundingClientRect()
      return { x: p.left - base.left - SIZE / 2, y: p.top - base.top - SIZE + 3 }
    }
    const hop = (perch: HTMLElement) => {
      if (perch === current) return
      const first = current === null
      current = perch
      const to = spot(perch)
      gsap.killTweensOf([el, squash.current])
      if (first) { gsap.set(el, { ...to, visibility: 'visible' }); return }
      const from = { x: Number(gsap.getProperty(el, 'x')), y: Number(gsap.getProperty(el, 'y')) }
      const lean = to.x >= from.x ? 14 : -14
      const apex = Math.min(from.y, to.y) - 90
      gsap.timeline()
        .to(squash.current, { scaleY: 0.72, scaleX: 1.22, duration: 0.12 })
        .to(squash.current, { scaleY: 1.18, scaleX: 0.88, rotation: lean, duration: 0.18 })
        .to(el, { x: to.x, duration: 0.72, ease: 'none' }, '<')
        .to(el, { y: apex, duration: 0.34, ease: 'power2.out' }, '<')
        .to(el, { y: to.y, duration: 0.38, ease: 'power2.in' }, '>')
        .to(squash.current, { scaleY: 0.7, scaleX: 1.26, rotation: 0, duration: 0.1 })
        .to(squash.current, { scaleY: 1, scaleX: 1, duration: 0.45, ease: 'elastic.out(1, 0.5)' })
    }

    const ctx = gsap.context(() => {
      const perches = [...page.current!.querySelectorAll<HTMLElement>('[data-perch]')]
      perches.forEach((p) => ScrollTrigger.create({ trigger: p, start: 'top 82%', end: 'top 18%', onEnter: () => hop(p), onEnterBack: () => hop(p) }))
      if (perches[0]) hop([...perches].reverse().find((p) => p.getBoundingClientRect().top < window.innerHeight * 0.82) ?? perches[0])
    })
    // stay seated when the layout changes (fonts arriving, window resizing)
    const resize = new ResizeObserver(() => { if (current) gsap.set(el, spot(current)) })
    resize.observe(host)
    return () => { resize.disconnect(); gsap.killTweensOf(el); ctx.revert() }
    })
  }, [on, available, page])

  if (!available) return null

  const toggle = () => {
    const next = !on
    chosen = next
    setOn(next)
  }

  return (
    <>
      {on && (
        <div ref={body} aria-hidden className="pointer-events-none absolute left-0 top-0 z-20" style={{ width: SIZE, height: SIZE, visibility: 'hidden' }}>
          <svg ref={squash} viewBox="0 0 46 46" width={SIZE} height={SIZE} style={{ transformOrigin: '50% 100%' }}>
            <path d="M23 3 C30 13 40 21 40 30 C40 39 33 44 23 44 C13 44 6 39 6 30 C6 21 16 13 23 3 Z" fill="var(--accent)" stroke="var(--ink)" strokeWidth="1.5" />
            <path d="M12 34 C14 28 17 28 19 34 S24 39 26 34 S30 31 33 34" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" />
            <g fill="#fff"><circle cx="18" cy="24" r="3.4" /><circle cx="29" cy="24" r="3.4" /></g>
            <g fill="var(--ink)"><circle cx="18.8" cy="24.4" r="1.6" /><circle cx="29.8" cy="24.4" r="1.6" /></g>
          </svg>
        </div>
      )}
      <button type="button" onClick={toggle} aria-pressed={on}
        className="no-print fixed bottom-3 left-3 z-30 min-h-11 cursor-pointer border border-ink bg-paper px-3 font-mono text-[.75rem] text-ink hover:bg-wash">
        Companion: {on ? 'on' : 'off'}
      </button>
    </>
  )
}
