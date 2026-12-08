import { Link } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { HeroWave, ReferenceWave, VoiceDiagram } from '../components/Graphics'
import { AssessmentInvite } from '../components/Page'

export default function Home() {
  return (
    <>
      <section className="wrap grid items-center gap-10 pb-16 pt-12 md:grid-cols-[1.15fr_1fr] md:gap-16 md:pb-24 md:pt-20">
        <div>
          <p className="eyebrow">An experimental research project</p>
          <h1 className="mt-4">Recognizing the signs. Finding a way forward.</h1>
          <p className="lede mt-6">
            Explore an experimental screening tool that analyzes voice and hand movement patterns associated with Parkinson&apos;s disease.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-x-8 gap-y-3">
            <Link to="/assessment" className="btn btn-lg">Begin assessment <ArrowRight size={20} aria-hidden /></Link>
            <a href="#how-it-works" className="text-link">Learn how it works</a>
          </div>
          <p className="mt-8 max-w-md text-soft">It is not a diagnosis and not a medical device. It is a student science and engineering project.</p>
        </div>
        <HeroWave />
      </section>

      <section className="wrap rule-top grid gap-6 py-14 md:grid-cols-[1fr_2fr] md:gap-12 md:py-20">
        <h2>Why early recognition matters</h2>
        <div className="prose measure">
          <p>
            Parkinson&apos;s disease is a progressive condition of the nervous system. It often begins quietly: a hand that trembles
            at rest, handwriting that shrinks, a softer voice, movements that feel slower than they used to.
          </p>
          <p>
            None of these signs prove anything by themselves, and many have other causes. But noticing them and talking to a
            doctor early means the chance to get an accurate diagnosis, to start exercise and therapy sooner, and to plan with
            people who know the condition well.
          </p>
          <p><Link to="/understanding-parkinsons" className="text-link">Read about Parkinson&apos;s disease</Link> · <Link to="/symptoms" className="text-link">Symptoms and early signs</Link></p>
        </div>
      </section>

      <section className="wrap rule-top py-14 md:py-20" aria-labelledby="two-methods">
        <div className="grid gap-6 md:grid-cols-[1fr_2fr] md:gap-12">
          <h2 id="two-methods">Two separate ways of looking</h2>
          <p className="lede">Each is analyzed by its own model and shown on its own. If you complete both, a third, combined output is also shown, clearly labelled as the combination of the two.</p>
        </div>
        <div className="mt-12 grid gap-14 md:grid-cols-2 md:gap-16">
          <article>
            <VoiceDiagram />
            <h3 className="mt-6">Your voice</h3>
            <p className="mt-2 text-soft">
              You say a steady &ldquo;ahhh&rdquo; for ten seconds. The software finds the steadiest short stretch of it and measures
              how much the pitch and loudness vary from one cycle to the next. A simple statistical model compares those 13
              measurements with recordings from people with and without Parkinson&apos;s.
            </p>
          </article>
          <article>
            <ReferenceWave className="w-full" />
            <h3 className="mt-6">Your hand movement</h3>
            <p className="mt-2 text-soft">
              You draw a wave on white paper with a blue colored pencil or crayon, photograph or scan it, and upload the picture.
              An image model compares the pattern of the line with drawings from people with and without Parkinson&apos;s.
            </p>
          </article>
        </div>
      </section>

      <section id="how-it-works" className="wrap rule-top grid gap-6 py-14 md:grid-cols-[1fr_2fr] md:gap-12 md:py-20">
        <h2>How the assessment works</h2>
        <ol className="measure list-none space-y-0 p-0">
          {[
            ['Read and agree', 'We explain what the tool can and cannot do. You choose whether to continue.'],
            ['Record your voice', 'A countdown, then ten seconds of “ahhh”. You can listen back and record again.'],
            ['Add a drawing', 'Draw a wave on plain white paper with a blue colored pencil or crayon, photograph or scan it, and upload it. You see exactly what will be analyzed.'],
            ['See your results', 'You see the voice result, the drawing result and, if you did both, a combined output, each explained with its limits and with suggestions for what to do next.'],
          ].map(([t, d], i) => (
            <li key={t} className="grid grid-cols-[2.5rem_1fr] gap-4 border-t border-rule py-5 first:border-t-0 first:pt-0">
              <span className="font-serif text-3xl text-accent" aria-hidden>{i + 1}</span>
              <div><h3>{t}</h3><p className="mt-1 text-soft">{d}</p></div>
            </li>
          ))}
        </ol>
      </section>

      <section className="wrap rule-top grid gap-6 py-14 md:grid-cols-[1fr_2fr] md:gap-12 md:py-20">
        <h2>Information and support</h2>
        <div className="prose measure">
          <p>
            Whatever the assessment says, the most useful next step is usually a conversation. We have collected plain-language
            guides and links to established organizations, including helplines, support groups, caregiver resources and ways to
            find a specialist.
          </p>
          <p className="flex flex-wrap gap-x-8">
            <Link to="/resources" className="text-link">Resource library</Link>
            <Link to="/diagnosis" className="text-link">What a medical evaluation involves</Link>
            <Link to="/treatment" className="text-link">Treatment and management</Link>
          </p>
        </div>
      </section>

      <section className="rule-top bg-wash py-14 md:py-20">
        <div className="wrap grid gap-6 md:grid-cols-[1fr_2fr] md:gap-12">
          <h2>What this project cannot do</h2>
          <div className="prose measure">
            <p>We want to be direct about the limits.</p>
            <ul>
              <li>It cannot diagnose Parkinson&apos;s disease, and it cannot say you do not have it.</li>
              <li>Its models were trained on small datasets collected in research settings, not on recordings made on phones and laptops at home.</li>
              <li>Its measured accuracy on the training data is not the same as how well it would work for patients.</li>
              <li>It has not been reviewed or approved by any medical regulator.</li>
            </ul>
            <p><Link to="/research" className="text-link">Read the methods, data and results in full</Link></p>
          </div>
        </div>
      </section>

      <AssessmentInvite heading="Ready when you are" />
    </>
  )
}
