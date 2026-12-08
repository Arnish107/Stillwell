import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { Menu, X } from 'lucide-react'
import { Logo } from './Graphics'

const NAV = [
  ['/understanding-parkinsons', "Understanding Parkinson's"],
  ['/symptoms', 'Symptoms'],
  ['/diagnosis', 'Diagnosis'],
  ['/treatment', 'Treatment'],
  ['/resources', 'Resources'],
  ['/research', 'Research'],
] as const

const navClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-11 items-center px-1 no-underline ${isActive ? 'font-semibold text-ink underline decoration-2 underline-offset-8' : 'text-ink hover:underline'}`

export function Header({ focused }: { focused: boolean }) {
  const [open, setOpen] = useState(false)

  if (focused) {
    // During the assessment the header is reduced to a name and a way out.
    return (
      <header className="border-b border-rule no-print">
        <div className="wrap flex items-center justify-between py-3">
          <Link to="/" className="no-underline text-ink"><Logo /></Link>
          <Link to="/" className="text-link">Leave the assessment</Link>
        </div>
      </header>
    )
  }

  return (
    <header className="border-b border-rule bg-paper no-print">
      <div className="wrap flex items-center justify-between gap-6 py-3">
        <Link to="/" className="no-underline text-ink" aria-label="Stillwell, home"><Logo /></Link>
        <nav aria-label="Main" className="hidden items-center gap-5 lg:flex">
          {NAV.map(([to, label]) => <NavLink key={to} to={to} className={navClass}>{label}</NavLink>)}
          <Link to="/assessment" className="btn">Begin assessment</Link>
        </nav>
        <button type="button" className="btn btn-quiet lg:hidden" aria-expanded={open} aria-controls="mobile-nav" onClick={() => setOpen(!open)}>
          {open ? <X size={22} aria-hidden /> : <Menu size={22} aria-hidden />}
          <span>{open ? 'Close' : 'Menu'}</span>
        </button>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label="Main" className="wrap flex flex-col border-t border-rule pb-4 lg:hidden">
          {NAV.map(([to, label]) => (
            <NavLink key={to} to={to} className={(s) => navClass(s) + ' border-b border-rule py-2'} onClick={() => setOpen(false)}>{label}</NavLink>
          ))}
          <Link to="/assessment" className="btn mt-4" onClick={() => setOpen(false)}>Begin assessment</Link>
        </nav>
      )}
    </header>
  )
}

export function Footer() {
  return (
    <footer className="mt-24 border-t border-rule bg-wash no-print">
      <div className="wrap grid gap-10 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div className="measure">
          <Logo />
          <p className="mt-4 text-soft">
            Stillwell is an experimental science and engineering project. It is not a medical device, it does not diagnose
            Parkinson&apos;s disease, and it cannot replace an evaluation by a healthcare professional.
          </p>
          <p className="mt-4 text-soft">If you are worried about your health, please speak with a doctor.</p>
        </div>
        <nav aria-label="Learn" className="flex flex-col">
          <h2 className="mb-2 text-lg">Learn</h2>
          {NAV.map(([to, label]) => <Link key={to} to={to} className="text-link">{label}</Link>)}
        </nav>
        <nav aria-label="About this project" className="flex flex-col">
          <h2 className="mb-2 text-lg">This project</h2>
          <Link to="/assessment" className="text-link">Begin assessment</Link>
          <Link to="/research" className="text-link">Methods and limitations</Link>
          <Link to="/privacy" className="text-link">Privacy</Link>
        </nav>
      </div>
    </footer>
  )
}
