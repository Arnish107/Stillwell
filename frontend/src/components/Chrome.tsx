import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { Logo } from './Brand'

const NAV = [
  ['/understanding-parkinsons', "Understanding Parkinson's"],
  ['/symptoms', 'Symptoms'],
  ['/diagnosis', 'Diagnosis'],
  ['/treatment', 'Treatment'],
  ['/resources', 'Resources'],
  ['/research', 'Research'],
] as const

const navClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-11 items-center text-[1rem] text-ink no-underline underline-offset-[.6rem] hover:underline ${isActive ? 'underline decoration-accent decoration-2' : ''}`

export function Header({ focused }: { focused: boolean }) {
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  useEffect(() => {
    const close = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [])

  if (focused) {
    // During the assessment the header is reduced to the name and a way out.
    return (
      <header className="no-print border-b border-ink bg-paper">
        <div className="wrap flex items-center justify-between gap-4 py-3">
          <Link to="/" className="inline-flex min-h-11 items-center no-underline" aria-label="Stillwell, home"><Logo /></Link>
          <Link to="/" className="text-link">Leave the assessment</Link>
        </div>
      </header>
    )
  }

  return (
    <header className="no-print border-b border-ink bg-paper">
      <div className="wrap flex items-center justify-between gap-6 py-3">
        <Link to="/" className="inline-flex min-h-11 items-center no-underline" aria-label="Stillwell, home"><Logo /></Link>
        <nav aria-label="Main" className="hidden items-center gap-6 xl:flex">
          {NAV.map(([to, label]) => <NavLink key={to} to={to} className={navClass}>{label}</NavLink>)}
          <Link to="/assessment" className="btn">Begin assessment</Link>
        </nav>
        <button type="button" className="btn btn-quiet xl:hidden" aria-expanded={open} aria-controls="mobile-nav" onClick={() => setOpen(!open)}>
          {open ? 'Close' : 'Menu'}
          <span aria-hidden className="grid w-5 gap-[5px]">
            <i className={`block h-[1.5px] bg-current transition-transform ${open ? 'translate-y-[3.25px] rotate-45' : ''}`} />
            <i className={`block h-[1.5px] bg-current transition-transform ${open ? '-translate-y-[3.25px] -rotate-45' : ''}`} />
          </span>
        </button>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label="Main" className="wrap flex flex-col border-t border-rule pb-5 xl:hidden" key={pathname}>
          {NAV.map(([to, label]) => (
            <NavLink key={to} to={to} className="flex min-h-14 items-center border-b border-rule text-2xl text-ink no-underline aria-[current=page]:text-accent" onClick={() => setOpen(false)}>{label}</NavLink>
          ))}
          <Link to="/assessment" className="btn btn-lg mt-5" onClick={() => setOpen(false)}>Begin assessment</Link>
        </nav>
      )}
    </header>
  )
}

export function Footer() {
  return (
    <footer className="no-print border-t border-ink bg-paper">
      <div className="wrap grid-12 py-14">
        <div className="lg:col-span-5">
          <Logo />
          <p className="mt-5 max-w-md text-soft">
            Stillwell is an experimental science and engineering project. It is not a medical device, it does not diagnose
            Parkinson&apos;s disease, and it cannot replace an evaluation by a healthcare professional.
          </p>
          <p className="mt-4 max-w-md">If you are worried about your health, please speak with a doctor.</p>
        </div>
        <nav aria-label="Learn" className="flex flex-col lg:col-span-4 lg:col-start-7">
          <h2 className="label mb-2">Learn</h2>
          {NAV.map(([to, label]) => <Link key={to} to={to} className="text-link text-ink">{label}</Link>)}
        </nav>
        <nav aria-label="About this project" className="flex flex-col lg:col-span-2">
          <h2 className="label mb-2">This project</h2>
          <Link to="/assessment" className="text-link text-ink">Begin assessment</Link>
          <Link to="/research" className="text-link text-ink">Methods and limitations</Link>
          <Link to="/privacy" className="text-link text-ink">Privacy</Link>
        </nav>
      </div>
    </footer>
  )
}
