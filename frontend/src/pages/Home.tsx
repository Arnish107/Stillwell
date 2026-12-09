import { useRef } from 'react'
import { Link } from 'react-router-dom'
import { ReferenceWave, ShrinkingScript, VoiceDiagram } from '../components/Graphics'
import Closing from '../home/Closing'
import Companion from '../home/Companion'
import HeroCanvas from '../home/HeroCanvas'
import Story from '../home/Story'

const Perch = ({ at }: { at: string }) => <span data-perch className="absolute top-0 block h-0 w-0" style={{ left: at }} />

const SECTION = 'wrap border-t border-ink py-16 md:py-28'

export default function Home() {
  const page = useRef<HTMLDivElement>(null)
  return (
    <div ref={page} className="relative">
      <section className="wrap grid-12 items-start pb-16 pt-10 md:pb-24 md:pt-16">
        <div className="lg:col-span-5 lg:pt-6">
          <p className="label">A student research project. Not a diagnosis.</p>
          <h1 className="mt-5 text-[clamp(3rem,5.2vw+0.4rem,5.6rem)]">Recognizing the <span className="em">signs.</span> Finding a way forward.</h1>
          <p className="lede mt-7">Explore an experimental screening tool that looks at voice and hand-movement patterns associated with Parkinson&apos;s disease.</p>
          <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-3">
            <Link to="/assessment" className="btn btn-lg">Begin assessment</Link>
            <a href="#how-it-works" className="text-link">See how it works</a>
          </div>
        </div>
        <div className="relative mt-8 lg:col-span-7 lg:mt-0">
          <Perch at="82%" />
          <HeroCanvas />
        </div>
      </section>

      <section className={SECTION} aria-labelledby="condition">
        <div className="grid-12">
          <p className="label lg:col-span-3">The condition</p>
          <h2 id="condition" className="lg:col-span-9">Parkinson&apos;s often begins <span className="em">quietly.</span></h2>
        </div>
        <div className="grid-12 mt-12">
          <div className="measure space-y-5 lg:col-span-5 lg:col-start-4">
            <p className="text-xl leading-snug">It is a progressive condition of the nervous system: a hand that trembles at rest, handwriting that shrinks, a softer voice, movements that feel slower than they used to.</p>
            <p className="text-soft">None of these signs prove anything by themselves, and many have other causes. But noticing them and talking to a doctor early means the chance to get an accurate diagnosis, to start exercise and therapy sooner, and to plan with people who know the condition well.</p>
            <p className="flex flex-wrap gap-x-8">
              <Link to="/understanding-parkinsons" className="text-link">Read about Parkinson&apos;s disease</Link>
              <Link to="/symptoms" className="text-link">Symptoms and early signs</Link>
            </p>
          </div>
          <figure className="relative m-0 self-end lg:col-span-4">
            <Perch at="12%" />
            <div className="plate p-4"><ShrinkingScript /></div>
            <figcaption className="label mt-3">Handwriting that grows smaller is one possible sign. Illustration.</figcaption>
          </figure>
        </div>
      </section>

      <section className="border-t border-ink bg-warm" aria-labelledby="two">
        <div className="wrap py-16 md:py-28">
          <div className="grid-12">
            <p className="label lg:col-span-3">Two physical signals</p>
            <h2 id="two" className="lg:col-span-9">What your voice and your hand can <span className="em">show.</span></h2>
          </div>
          <article className="grid-12 mt-14 items-center border-t border-rule pt-10">
            <div className="lg:col-span-4">
              <h3 className="text-4xl">Voice</h3>
              <p className="mt-4 text-soft">A steady “ahhh” for ten seconds. The software measures how much pitch and loudness vary from one cycle to the next in its steadiest short stretch.</p>
              <p className="mt-4 border-l-2 border-[var(--warn-border)] pl-4">In an outside test this voice model did no better than guessing, so it does not count toward your result. <Link to="/research">What we tested</Link></p>
            </div>
            <div className="relative lg:col-span-7 lg:col-start-6">
              <Perch at="30%" />
              <div className="plate px-3 py-6"><VoiceDiagram /></div>
            </div>
          </article>
          <article className="grid-12 mt-14 items-center border-t border-rule pt-10">
            <div className="lg:order-2 lg:col-span-4 lg:col-start-9">
              <h3 className="text-4xl">Hand movement</h3>
              <p className="mt-4 text-soft">A wave drawn in blue on white paper, then photographed or scanned. An image model compares the pattern of the line with drawings from people with and without Parkinson&apos;s.</p>
              <p className="mt-4 text-soft">In this version, the assessment result comes from this drawing.</p>
            </div>
            <figure className="m-0 lg:order-1 lg:col-span-7">
              <ReferenceWave className="block h-auto w-full" />
              <figcaption className="label mt-3">The pattern to draw. Yours does not need to match it exactly.</figcaption>
            </figure>
          </article>
        </div>
      </section>

      <section id="how-it-works" className={SECTION} aria-labelledby="how">
        <div className="grid-12 mb-6 lg:mb-10">
          <p className="label lg:col-span-3">The assessment</p>
          <h2 id="how" className="lg:col-span-9">Follow one recording and one drawing <span className="em">through.</span></h2>
        </div>
        <Story />
      </section>

      <section className="border-t border-ink bg-wash" aria-labelledby="method">
        <div className="wrap grid-12 py-16 md:py-28">
          <div className="lg:col-span-5">
            <p className="label">Models and methods</p>
            <h2 id="method" className="mt-4">Small data, stated <span className="em">plainly.</span></h2>
            <p className="mt-6 max-w-md">These models learned from small public research datasets, not from phones and laptops at home. Accuracy on that data is not the same as how well they would work for patients, and no medical regulator has reviewed them.</p>
            <p className="mt-6"><Link to="/research" className="btn btn-quiet">Read methods, results and limits</Link></p>
          </div>
          <div className="relative lg:col-span-6 lg:col-start-7">
            <Perch at="90%" />
            <table className="w-full border-collapse border-t border-ink text-left">
              <caption className="sr-only">The two models at a glance</caption>
              <thead>
                <tr className="label"><td className="py-3" /><th scope="col" className="py-3 pr-3 font-medium">Voice</th><th scope="col" className="py-3 font-medium">Drawing</th></tr>
              </thead>
              <tbody>
                {[
                  ['Model', 'Logistic regression', 'MobileNetV2 (transfer learning)'],
                  ['Learned from', '195 recordings', '1,734 wave images'],
                  ['Receives', '13 measurements', '224 × 224 pixels'],
                  ['In the result now', 'No', 'Yes'],
                ].map(([k, v, w]) => (
                  <tr key={k} className="border-t border-rule align-top">
                    <th scope="row" className="label py-4 pr-3">{k}</th><td className="py-4 pr-3">{v}</td><td className="py-4">{w}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className={SECTION} aria-labelledby="support">
        <div className="grid-12">
          <div className="lg:col-span-5">
            <p className="label">Information and support</p>
            <h2 id="support" className="mt-4">The most useful next step is usually a <span className="em">conversation.</span></h2>
          </div>
          <ul className="m-0 list-none p-0 lg:col-span-6 lg:col-start-7">
            {[
              ['/resources', 'Resource library', 'Helplines, support groups, caregiver resources and ways to find a specialist.'],
              ['/diagnosis', 'What a medical evaluation involves', 'How doctors assess symptoms, and how to prepare questions.'],
              ['/treatment', 'Treatment and management', 'Medicines, exercise, therapy and day-to-day support.'],
            ].map(([to, title, text]) => (
              <li key={to} className="border-t border-ink last:border-b">
                <Link to={to} className="group block py-6 text-ink no-underline">
                  <span className="block text-3xl font-medium leading-tight tracking-[-0.025em] group-hover:text-accent">{title}</span>
                  <span className="mt-2 block text-soft">{text}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="border-t border-ink bg-accentsoft" aria-labelledby="ready">
        <div className="wrap py-20 md:py-32">
          <h2 id="ready" className="display">Ready when<br />you are.</h2>
          <div className="grid-12 mt-10 items-end">
            <p className="measure lg:col-span-6">About ten minutes, one recording and one drawing. It cannot tell you whether you have Parkinson&apos;s, and it cannot say that you do not.</p>
            <p className="lg:col-span-4 lg:col-start-9 lg:text-right"><Link to="/assessment" className="btn btn-lg">Begin assessment</Link></p>
          </div>
        </div>
      </section>

      <Closing />
      <Companion page={page} />
    </div>
  )
}
