import { useId, useState, type ReactNode } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'

/** Button-controlled expansion. Content is fully available when motion is reduced; only the height tween is skipped. */
export function Disclosure({ summary, children, defaultOpen = false }: { summary: string; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen)
  const reduce = useReducedMotion()
  const id = useId()
  return (
    <div className="border-y border-rule">
      <button type="button" className="flex min-h-12 w-full items-center gap-3 py-3 text-left font-semibold text-ink" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        <span aria-hidden className="grid h-7 w-7 flex-none place-items-center rounded-full border-[1.5px] border-current leading-none">{open ? '−' : '+'}</span>
        {summary}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            id={id}
            key="content"
            initial={reduce ? false : { height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={reduce ? { opacity: 0 } : { height: 0, opacity: 0 }}
            transition={{ duration: reduce ? 0 : 0.28, ease: [0.4, 0, 0.2, 1] }}
            style={{ overflow: 'hidden' }}
          >
            <div className="pb-6 pt-1">{children}</div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
