import { useCallback, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')

/** "On this page": built from the section headings that are actually rendered, so it can never drift from the content. */
function Contents() {
  const [items, setItems] = useState<{ id: string; text: string }[]>([])
  // A ref callback runs after the whole page is in the DOM but before it is painted, so the list never pushes content down.
  const read = useCallback((node: HTMLElement | null) => {
    if (!node) return
    const heads = [...document.querySelectorAll<HTMLHeadingElement>('main section[data-section] h2')]
    setItems(heads.map((h) => {
      const section = h.closest('section')!
      if (!section.id) section.id = slug(h.textContent ?? '')
      return { id: section.id, text: h.textContent ?? '' }
    }))
  }, [])
  if (items.length < 2) return <span ref={read} hidden />
  return (
    <nav aria-label="On this page" className="mt-10 border-t border-ink">
      <ul className="m-0 grid list-none p-0 sm:grid-cols-2">
        {items.map((i) => (
          <li key={i.id} className="border-b border-rule sm:odd:mr-6">
            <a href={`#${i.id}`} className="flex min-h-12 items-center py-1 text-ink no-underline hover:text-accent">{i.text}</a>
          </li>
        ))}
      </ul>
    </nav>
  )
}

export function PageHeader({ eyebrow, title, lede }: { eyebrow?: string; title: string; lede?: ReactNode }) {
  return (
    <div className="wrap pb-12 pt-12 md:pb-16 md:pt-20">
      {eyebrow && <p className="label">{eyebrow}</p>}
      <div className="grid-12 mt-4">
        <h1 className="lg:col-span-7">{title}</h1>
        <div className="lg:col-span-5 lg:pt-2">
          {lede && <p className="lede">{lede}</p>}
          <Contents />
        </div>
      </div>
    </div>
  )
}

/** Editorial section: heading in the left column, reading column on the right. */
export function Rail({ title, children, id }: { title: ReactNode; children: ReactNode; id?: string }) {
  return (
    <section id={id} data-section className="wrap grid-12 scroll-mt-6 border-t border-ink py-12 md:py-16">
      <h2 className="text-[clamp(1.75rem,2vw+1rem,2.6rem)] lg:sticky lg:top-8 lg:col-span-4 lg:self-start">{title}</h2>
      <div className="prose measure lg:col-span-7 lg:col-start-6">{children}</div>
    </section>
  )
}

export function Caution({ children, title = 'Please remember' }: { children: ReactNode; title?: string }) {
  return (
    <aside className="notice" aria-label={title}>
      <p className="font-bold">{title}</p>
      <div className="mt-1 space-y-2">{children}</div>
    </aside>
  )
}

export function AssessmentInvite({ heading = 'Try the experimental assessment' }: { heading?: string }) {
  return (
    <section className="border-t border-ink bg-accentsoft">
      <div className="wrap grid-12 py-16 md:py-24">
        <h2 className="lg:col-span-7">{heading}</h2>
        <div className="measure lg:col-span-4 lg:col-start-9">
          <p>About ten minutes: a short voice recording and a drawing of a wave. It is a research prototype and it cannot tell you whether you have Parkinson&apos;s.</p>
          <Link to="/assessment" className="btn btn-lg mt-6">Begin assessment</Link>
        </div>
      </div>
    </section>
  )
}
