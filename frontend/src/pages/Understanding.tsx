import { Link } from 'react-router-dom'
import { AssessmentInvite, PageHeader, Rail } from '../components/Page'

export default function Understanding() {
  return (
    <>
      <PageHeader
        eyebrow="Understanding Parkinson's"
        title="What Parkinson's disease is, and what it is not"
        lede="Parkinson's is a progressive neurological condition. It affects movement first for most people, but it reaches well beyond movement."
      />
      <Rail title="What it is">
        <p>
          Parkinson&apos;s disease is a long-term condition in which certain nerve cells in the brain gradually stop working
          or die. The best known of these cells sit in a region called the substantia nigra and make dopamine, a chemical
          messenger that helps coordinate smooth, deliberate movement.
        </p>
        <p>
          As dopamine falls, movement becomes slower and stiffer and may be accompanied by tremor. Other brain and body
          systems are also involved, which is why the condition can affect sleep, mood, digestion and the sense of smell.
        </p>
        <p>
          Parkinson&apos;s is <strong>progressive</strong>, meaning symptoms usually change and tend to increase over years. The
          pace varies a great deal from person to person.
        </p>
      </Rail>
      <Rail title="What causes it">
        <p>
          In most people no single cause is found. Researchers think that a combination of genetic and environmental
          factors is involved, and that the balance differs between people. A small proportion of cases are linked to
          specific inherited gene changes.
        </p>
        <p>There is nothing a person with Parkinson&apos;s did to deserve it, and there is currently no proven way to prevent it.</p>
      </Rail>
      <Rail title="Motor and non-motor symptoms">
        <p>
          Doctors describe two broad groups. <strong>Motor symptoms</strong> are the ones people usually picture: tremor, slowness,
          stiffness, and later, difficulty with balance. <strong>Non-motor symptoms</strong> include a reduced sense of smell,
          constipation, sleep problems, low mood, anxiety, tiredness, and changes in thinking. Some non-motor symptoms
          appear years before movement changes, but they are also common in people who never develop Parkinson&apos;s.
        </p>
        <p><Link to="/symptoms" className="text-link">See the full list of symptoms and early signs</Link></p>
      </Rail>
      <Rail title="No two people are the same">
        <p>
          One person may mainly notice a tremor in one hand; another may have little tremor but marked stiffness and slowness.
          Symptoms often begin on one side of the body. Some people are diagnosed in their forties or earlier, though
          the condition becomes more common with age. How quickly it changes, and how well medicines work, differ widely.
        </p>
      </Rail>
      <Rail title="Why early recognition matters">
        <p>
          Parkinson&apos;s cannot currently be cured, and no treatment is proven to stop its progression. Early recognition
          still matters, for practical reasons:
        </p>
        <ul>
          <li>Symptoms with other causes, some of them treatable, can be identified and managed.</li>
          <li>Exercise, physical therapy and speech therapy can help from early on, and are easier to build into daily life earlier.</li>
          <li>Medicines can ease symptoms when they begin to interfere with daily life.</li>
          <li>People and families get time to learn, find support and plan.</li>
          <li>Research studies are open to people at different stages.</li>
        </ul>
      </Rail>
      <Rail title="Common misconceptions">
        <ul>
          <li><strong>&ldquo;Every tremor is Parkinson&apos;s.&rdquo;</strong> It is not. Essential tremor, medicines, anxiety, thyroid problems and caffeine can all cause tremor. Parkinson&apos;s tremor typically occurs at rest.</li>
          <li><strong>&ldquo;It is just old age.&rdquo;</strong> Slowing down is part of ageing, but Parkinson&apos;s is a specific condition and deserves proper evaluation.</li>
          <li><strong>&ldquo;It only affects older people.&rdquo;</strong> It is more common with age, but younger adults can be diagnosed.</li>
          <li><strong>&ldquo;Nothing can be done.&rdquo;</strong> Medicines, exercise, therapies and, for some people, surgery can improve symptoms and quality of life.</li>
          <li><strong>&ldquo;An app or a test can tell you.&rdquo;</strong> Diagnosis rests on a clinical examination by a doctor experienced with movement disorders. See <Link to="/diagnosis">how diagnosis works</Link>.</li>
        </ul>
      </Rail>
      <AssessmentInvite />
    </>
  )
}
