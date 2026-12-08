import { lazy, Suspense, useEffect, useRef } from 'react'
import { Route, Routes, useLocation } from 'react-router-dom'
import { Footer, Header } from './components/Chrome'
import Home from './pages/Home'
import Understanding from './pages/Understanding'
import Symptoms from './pages/Symptoms'
import Diagnosis from './pages/Diagnosis'
import Treatment from './pages/Treatment'
import Resources from './pages/Resources'
import Research from './pages/Research'
import Privacy from './pages/Privacy'
import NotFound from './pages/NotFound'

// Only the assessment (recorder, animation library, upload code) is split out; the text pages are small and load with the shell.
const Assessment = lazy(() => import('./assessment/AssessmentPage'))

const TITLES: Record<string, string> = {
  '/': "Stillwell · Parkinson's research screening and support",
  '/assessment': 'Assessment · Stillwell',
  '/understanding-parkinsons': "Understanding Parkinson's · Stillwell",
  '/symptoms': 'Symptoms and early signs · Stillwell',
  '/diagnosis': 'Diagnosis and medical evaluation · Stillwell',
  '/treatment': 'Treatment and management · Stillwell',
  '/resources': 'Resources and support · Stillwell',
  '/research': 'Research and methodology · Stillwell',
  '/privacy': 'Privacy · Stillwell',
}

export default function App() {
  const { pathname } = useLocation()
  const focused = pathname.startsWith('/assessment')

  const first = useRef(true)
  useEffect(() => {
    document.title = TITLES[pathname] ?? 'Page not found · Stillwell'
    window.scrollTo(0, 0)
    // Move focus to the new page's content on navigation, but not on first load (that would skip past the skip link).
    if (first.current) first.current = false
    else document.getElementById('main')?.focus({ preventScroll: true })
  }, [pathname])

  return (
    <>
      <a className="skip-link" href="#main">Skip to main content</a>
      <Header focused={focused} />
      <main id="main" tabIndex={-1} className="outline-none">
        <Suspense fallback={<p className="wrap min-h-[70vh] py-24 text-soft" role="status">Loading the assessment…</p>}>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/assessment" element={<Assessment />} />
            <Route path="/understanding-parkinsons" element={<Understanding />} />
            <Route path="/symptoms" element={<Symptoms />} />
            <Route path="/diagnosis" element={<Diagnosis />} />
            <Route path="/treatment" element={<Treatment />} />
            <Route path="/resources" element={<Resources />} />
            <Route path="/research" element={<Research />} />
            <Route path="/privacy" element={<Privacy />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </main>
      {!focused && <Footer />}
    </>
  )
}
