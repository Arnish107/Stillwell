import { useState } from 'react'
import { ExternalLink } from 'lucide-react'
import { PageHeader } from '../components/Page'

type Cat = 'learn' | 'support' | 'caregivers' | 'care' | 'research' | 'appointment'
const CATS: [Cat | 'all', string][] = [
  ['all', 'All'], ['learn', 'Learn'], ['support', 'Helplines and support groups'], ['caregivers', 'Caregivers'],
  ['care', 'Find care'], ['research', 'Research opportunities'], ['appointment', 'Prepare for an appointment'],
]

interface Item { title: string; org: string; url: string; about: string; cats: Cat[]; phone?: string }

// Every URL below was requested and checked while writing this page (see TEST-REPORT.md).
const ITEMS: Item[] = [
  { title: "What is Parkinson's?", org: "Parkinson's Foundation", url: 'https://www.parkinson.org/understanding-parkinsons/what-is-parkinsons', about: 'A clear overview of the condition, symptoms and treatment.', cats: ['learn'] },
  { title: 'Free publications library', org: "Parkinson's Foundation", url: 'https://www.parkinson.org/resources-support/pd-library', about: "Guides on symptoms, medicines, exercise, mental health and living well, free to read or order.", cats: ['learn', 'caregivers'] },
  { title: "Parkinson's 101", org: 'The Michael J. Fox Foundation', url: 'https://www.michaeljfox.org/parkinsons-101', about: "Plain-language introduction to Parkinson's disease, from the leading research funder.", cats: ['learn'] },
  { title: "What is Parkinson's disease?", org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/what-is-parkinsons/', about: 'Background, symptoms and what to expect.', cats: ['learn'] },
  { title: "Parkinson's disease", org: 'National Institute of Neurological Disorders and Stroke', url: 'https://www.ninds.nih.gov/health-information/disorders/parkinsons-disease', about: 'Medical information and research updates from the US National Institutes of Health.', cats: ['learn', 'research'] },
  { title: "Parkinson's disease", org: 'National Institute on Aging', url: 'https://www.nia.nih.gov/health/parkinsons-disease', about: "Causes, symptoms, diagnosis and treatment of Parkinson's, written for older adults.", cats: ['learn'] },
  { title: "Parkinson's disease fact sheet", org: 'World Health Organization', url: 'https://www.who.int/news-room/fact-sheets/detail/parkinson-disease', about: 'A global perspective on prevalence, care and access.', cats: ['learn'] },
  { title: 'Helpline', org: "Parkinson's Foundation", url: 'https://www.parkinson.org/resources-support/helpline', about: 'Free information and support from trained specialists, in English and Spanish.', cats: ['support', 'care'], phone: '1-800-473-4636 (1-800-4PD-INFO)' },
  { title: 'Helpline and support', org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/resources-support/', about: 'Information and referral, including local support resources.', cats: ['support', 'care'], phone: '1-800-223-2732' },
  { title: 'Helpline', org: "Parkinson's UK", url: 'https://www.parkinsons.org.uk/support/helpline', about: 'Free, confidential advice for anyone affected by Parkinson’s in the UK.', cats: ['support'], phone: '0808 800 0303' },
  { title: 'Find your local chapter', org: "Parkinson's Foundation", url: 'https://www.parkinson.org/resources-support/find-your-chapter', about: 'Local chapters, events and support in the United States.', cats: ['support', 'care'] },
  { title: 'Newly diagnosed', org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/newly-diagnosed/', about: 'Guidance for the first weeks and months after a diagnosis.', cats: ['support', 'learn'] },
  { title: 'Newly diagnosed', org: "Parkinson's UK", url: 'https://www.parkinsons.org.uk/support/newly-diagnosed', about: 'Practical and emotional support after diagnosis.', cats: ['support'] },
  { title: 'Care partner resources', org: "Parkinson's Foundation", url: 'https://www.parkinson.org/resources-support/carepartners', about: 'Support for the people who care for someone with Parkinson’s.', cats: ['caregivers'] },
  { title: 'Resources for care partners', org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/resources-support/for-care-partners/', about: 'Guides, programs and tips for caregivers.', cats: ['caregivers'] },
  { title: 'Caring for someone with Parkinson’s', org: "Parkinson's UK", url: 'https://www.parkinsons.org.uk/support/caring-for-someone', about: 'Advice for carers on everyday support and looking after yourself.', cats: ['caregivers'] },
  { title: 'Hospital safety guide', org: "Parkinson's Foundation", url: 'https://www.parkinson.org/resources-support/hospital-safety-guide', about: 'Preparing for a hospital stay: medicine timing and what staff should know.', cats: ['caregivers', 'appointment'] },
  { title: 'Rehabilitation resource center', org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/resources-support/rehab-resource-center/', about: 'Physical, occupational and speech therapy for Parkinson’s, and how to find it.', cats: ['care'] },
  { title: 'Exercise', org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/living-with-parkinsons-disease/exercise/', about: 'Why exercise matters and where to begin.', cats: ['care', 'learn'] },
  { title: 'Getting a diagnosis', org: "Parkinson's UK", url: 'https://www.parkinsons.org.uk/support/getting-a-diagnosis', about: 'What to expect from tests and appointments, and how to prepare.', cats: ['appointment', 'care'] },
  { title: 'Join a study', org: "Parkinson's Foundation", url: 'https://www.parkinson.org/advancing-research/join-study', about: 'Research studies recruiting people with and without Parkinson’s.', cats: ['research'] },
  { title: 'Fox Trial Finder', org: 'The Michael J. Fox Foundation', url: 'https://www.michaeljfox.org/trial-finder', about: 'Match with clinical studies by location and eligibility.', cats: ['research'] },
  { title: 'Clinical trials', org: 'American Parkinson Disease Association', url: 'https://www.apdaparkinson.org/research/clinical-trials/', about: 'Understanding clinical trials and finding one.', cats: ['research'] },
  { title: 'ClinicalTrials.gov', org: 'US National Library of Medicine', url: 'https://clinicaltrials.gov/', about: 'The public registry of clinical studies worldwide. Search “Parkinson disease”.', cats: ['research'] },
]

export default function Resources() {
  const [cat, setCat] = useState<Cat | 'all'>('all')
  const shown = ITEMS.filter((i) => cat === 'all' || i.cats.includes(cat))
  return (
    <>
      <PageHeader
        eyebrow="Resources and support"
        title="Where to find reliable help"
        lede="Established organizations that offer information, helplines, support groups and ways to find a specialist. No account is needed to use this page."
      />
      <div className="wrap grid-12 border-t border-ink pb-20 pt-8">
        <div className="lg:sticky lg:top-8 lg:col-span-3 lg:self-start">
        <div role="group" aria-label="Filter resources by category" className="flex flex-wrap gap-2 lg:flex-col lg:gap-0 lg:[&>button]:-mt-px">
          {CATS.map(([k, label]) => (
            <button key={k} type="button" className="chip" aria-pressed={cat === k} onClick={() => setCat(k)}>{label}</button>
          ))}
        </div>
        <p className="label mt-4" role="status">{shown.length} {shown.length === 1 ? 'resource' : 'resources'} shown</p>
        </div>
        <div className="min-w-0 lg:col-span-8 lg:col-start-5">
        <ul className="m-0 list-none p-0">
          {shown.map((i) => (
            <li key={i.url + i.title} className="grid gap-2 border-b border-rule py-6 first:pt-0 md:grid-cols-[13rem_1fr] md:gap-8">
              <p className="label md:pt-2">{i.org}</p>
              <div className="measure">
                <h2 className="text-[1.6rem] leading-tight tracking-[-0.02em]">
                  <a href={i.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-baseline gap-2">
                    {i.title}<ExternalLink size={16} aria-hidden className="translate-y-px" /><span className="sr-only"> (opens in a new tab)</span>
                  </a>
                </h2>
                <p className="mt-1 text-soft">{i.about}</p>
                {i.phone && <p className="mt-2 font-semibold">Phone: {i.phone}</p>}
              </div>
            </li>
          ))}
        </ul>
        <p className="measure mt-8 text-soft">
          Stillwell is not affiliated with, endorsed by, or reviewed by any of these organizations. Details can change, so check each
          site for current information. If you are in an emergency, contact your local emergency number.
        </p>
        </div>
      </div>
    </>
  )
}
