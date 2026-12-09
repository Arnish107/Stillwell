import { useSyncExternalStore } from 'react'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

export { gsap, ScrollTrigger }

/**
 * Runs an animation setup. Every diagram is rendered complete first, so if the animation library fails for any reason the
 * page simply stays in that finished, readable state instead of crashing.
 */
export function safely(setup: () => (() => void) | void): (() => void) | void {
  try {
    return setup()
  } catch (error) {
    console.warn('Animation unavailable; showing the static page.', error)
  }
}

safely(() => { gsap.registerPlugin(ScrollTrigger) })

function mediaHook(query: string) {
  const subscribe = (cb: () => void) => {
    const m = window.matchMedia(query)
    m.addEventListener('change', cb)
    return () => m.removeEventListener('change', cb)
  }
  return () => useSyncExternalStore(subscribe, () => window.matchMedia(query).matches, () => false)
}

/** True when the visitor asked their system for less motion. Every animation then shows its finished state. */
export const useStill = mediaHook('(prefers-reduced-motion: reduce)')
export const useWide = mediaHook('(min-width: 60rem)')
