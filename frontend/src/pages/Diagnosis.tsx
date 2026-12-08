import { Link } from 'react-router-dom'
import { AssessmentInvite, PageHeader, Rail } from '../components/Page'

export default function Diagnosis() {
  return (
    <>
      <PageHeader
        eyebrow="Diagnosis and medical evaluation"
        title="How Parkinson's is diagnosed"
        lede="There is no single blood test or scan that confirms it. Doctors rely on your story and a careful examination."
      />
      <Rail title="The starting point">
        <p>
          Many people begin with a primary care doctor, who takes a history, checks medicines and basic health, and may
          refer you to a neurologist. Parkinson&apos;s is diagnosed clinically, by recognising a pattern of symptoms and
          signs on examination.
        </p>
      </Rail>
      <Rail title="What the evaluation involves">
        <ul>
          <li><strong>Medical history.</strong> When symptoms began, which side they affect, family history, other conditions, and every medicine and supplement you take.</li>
          <li><strong>Neurological examination.</strong> The doctor watches you walk, checks muscle tone, tests how quickly you can repeat small movements like finger tapping, and looks for tremor at rest and with action.</li>
          <li><strong>Tests where needed.</strong> Blood tests or brain imaging (such as an MRI) may be used to look for other explanations. In uncertain cases a specialist may order a type of scan that looks at dopamine-producing nerve endings.</li>
          <li><strong>Follow-up.</strong> The diagnosis is sometimes revisited over time as symptoms evolve or as you respond to treatment.</li>
        </ul>
      </Rail>
      <Rail title="Movement disorder specialists">
        <p>
          A movement disorder specialist is a neurologist with extra training in conditions like Parkinson&apos;s. Seeing one
          can be especially useful when the diagnosis is unclear, when symptoms started at a younger age, or when treatment
          is not working as expected. Ask your doctor for a referral, or see our <Link to="/resources">resource library</Link> for ways
          to find a specialist.
        </p>
      </Rail>
      <Rail title="Other conditions can look similar">
        <p>
          Essential tremor, tremor or stiffness caused by certain medicines, vascular changes in the brain, thyroid problems,
          depression, normal-pressure hydrocephalus and related conditions called atypical parkinsonism can resemble
          Parkinson&apos;s. This is one reason why a screening result from an app should never replace an examination.
        </p>
      </Rail>
      <Rail title="Preparing for an appointment">
        <ul>
          <li>Write down your symptoms, when each began, and what makes them better or worse.</li>
          <li>Bring a complete list of medicines, vitamins and supplements.</li>
          <li>If you can, bring a family member or friend who has noticed changes.</li>
          <li>A short phone video of a tremor, walking or a task that is difficult can help, particularly if symptoms come and go.</li>
          <li>Note any family history of Parkinson&apos;s or tremor.</li>
        </ul>
      </Rail>
      <Rail title="Questions you might ask">
        <ul>
          <li>What do you think is causing my symptoms, and what else could it be?</li>
          <li>Which tests, if any, do I need, and why?</li>
          <li>Should I see a movement disorder specialist?</li>
          <li>Which symptoms should I watch for, and when should I call you?</li>
          <li>What can I do now: exercise, therapy, changes at home?</li>
          <li>Are there research studies I could consider?</li>
          <li>Where can my family and I find reliable support?</li>
        </ul>
      </Rail>
      <Rail title="Why this website cannot diagnose">
        <p>
          The assessment on this site looks at two narrow things, a short voice recording and one drawing, using models trained
          on small research datasets. Neither is a recognised diagnostic test. A result from it, in either direction, should not
          change what you do about symptoms that concern you.
        </p>
      </Rail>
      <AssessmentInvite />
    </>
  )
}
