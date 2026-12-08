import { Link } from 'react-router-dom'
import { AssessmentInvite, Caution, PageHeader } from '../components/Page'

const SIGNS: { group: string; items: [string, string][] }[] = [
  {
    group: 'Movement',
    items: [
      ['Tremor', 'A rhythmic shaking, often starting in one hand or the fingers, most noticeable when the limb is resting and often easing when you use it. It can also affect a leg, the jaw or the lips.'],
      ['Slowness of movement', 'Called bradykinesia. Everyday tasks such as buttoning a shirt, getting out of a chair or brushing teeth take longer. Movements can become smaller, and facial expression may become less animated.'],
      ['Muscle stiffness', 'Stiffness in an arm, leg or the neck that does not go away with stretching. It can cause aching and reduced arm swing when walking.'],
      ['Changes in handwriting', 'Writing becoming noticeably smaller and more crowded over a line, known as micrographia.'],
      ['Changes in walking or balance', 'Shorter, shuffling steps, a stooped posture, or feeling unsteady, especially when turning. Balance problems tend to appear later than other motor symptoms.'],
    ],
  },
  {
    group: 'Voice and speech',
    items: [['Softer speech', 'A quieter, flatter or more hoarse voice. You may feel you are speaking normally while others ask you to repeat yourself.']],
  },
  {
    group: 'Beyond movement',
    items: [
      ['Reduced sense of smell', 'Finding that foods, flowers or smoke smell weaker than before.'],
      ['Sleep disturbances', 'Difficulty sleeping, vivid dreams, or acting out dreams by shouting or moving during sleep. Daytime sleepiness is also common.'],
      ['Constipation', 'Persistent constipation that is a change from your usual pattern.'],
      ['Mood changes', 'Low mood, anxiety or loss of interest and motivation. These can be part of the condition and are treatable.'],
    ],
  },
]

export default function Symptoms() {
  return (
    <>
      <PageHeader
        eyebrow="Symptoms and early signs"
        title="Signs worth mentioning to a doctor"
        lede="Parkinson's looks different in each person. Most of these signs have other, more common explanations."
      />
      <div className="wrap pb-6">
        <Caution title="Having one of these does not mean you have Parkinson's">
          <p>
            Each sign on this page is common in the general population and has many causes. Parkinson&apos;s is considered when
            several appear together, particularly slowness with tremor or stiffness. Only a clinical evaluation can sort this out.
          </p>
        </Caution>
      </div>
      {SIGNS.map((g) => (
        <section key={g.group} data-section className="wrap grid-12 scroll-mt-6 border-t border-ink py-12 md:py-16">
          <h2 className="lg:col-span-4">{g.group}</h2>
          <dl className="measure lg:col-span-7 lg:col-start-6">
            {g.items.map(([t, d]) => (
              <div key={t} className="border-t border-rule py-5 first:border-t-0 first:pt-0">
                <dt className="text-2xl font-medium tracking-[-0.015em]">{t}</dt>
                <dd className="mt-1 text-soft">{d}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
      <section data-section className="wrap grid-12 scroll-mt-6 border-t border-ink py-12 md:py-16">
        <h2 className="lg:col-span-4">When to see a doctor</h2>
        <div className="prose measure lg:col-span-7 lg:col-start-6">
          <p>
            Make an appointment with your primary care doctor if you notice a persistent change that worries you, particularly
            tremor at rest, new slowness or stiffness, or a lasting change in handwriting, voice or walking. Say what you have
            noticed, when it began, and whether it is on one side. Getting medical advice does not mean you expect the worst; it is
            how treatable causes are found.
          </p>
          <p>
            <Link to="/diagnosis" className="text-link">What to expect at an evaluation</Link>
          </p>
        </div>
      </section>
      <AssessmentInvite />
    </>
  )
}
