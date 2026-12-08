import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

export function PageHeader({ eyebrow, title, lede }: { eyebrow?: string; title: string; lede?: ReactNode }) {
  return (
    <div className="wrap pt-14 pb-10 md:pt-20 md:pb-14">
      <div className="grid gap-6 md:grid-cols-[1fr_2fr] md:gap-12">
        <p className="eyebrow">{eyebrow}</p>
        <div>
          <h1 className="max-w-[18ch]">{title}</h1>
          {lede && <p className="lede mt-6">{lede}</p>}
        </div>
      </div>
    </div>
  )
}

/** Editorial section: a heading in the left rail, content on the right, divided by a thin rule. */
export function Rail({ title, children, id }: { title: ReactNode; children: ReactNode; id?: string }) {
  return (
    <section id={id} className="wrap rule-top grid gap-6 py-10 md:grid-cols-[1fr_2fr] md:gap-12 md:py-14">
      <h2 className="md:sticky md:top-6 md:self-start">{title}</h2>
      <div className="prose measure">{children}</div>
    </section>
  )
}

export function Caution({ children, title = 'Please remember' }: { children: ReactNode; title?: string }) {
  return (
    <aside className="notice" aria-label={title}>
      <p className="font-semibold">{title}</p>
      <div className="mt-1 space-y-2">{children}</div>
    </aside>
  )
}

export function AssessmentInvite({ heading = 'Try the experimental assessment' }: { heading?: string }) {
  return (
    <section className="wrap rule-top mt-6 grid gap-6 py-12 md:grid-cols-[1fr_2fr] md:gap-12">
      <h2>{heading}</h2>
      <div className="measure">
        <p>About ten minutes: a short voice recording and a drawing of a wave. It is a research prototype and it cannot tell you whether you have Parkinson&apos;s.</p>
        <Link to="/assessment" className="btn btn-lg mt-6">Begin assessment</Link>
      </div>
    </section>
  )
}
