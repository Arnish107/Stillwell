import { Link } from 'react-router-dom'
import { Caution, PageHeader, Rail, AssessmentInvite } from '../components/Page'

export default function Treatment() {
  return (
    <>
      <PageHeader
        eyebrow="Treatment and management"
        title="Living well with Parkinson's"
        lede="Treatment can ease symptoms and improve quality of life. It is not a cure, and nothing is yet proven to halt the condition's progression."
      />
      <div className="wrap pb-6">
        <Caution title="This page is educational">
          <p>It does not recommend medicines, doses or personal treatment plans. Those must come from your own healthcare team, who know your health and your other medicines.</p>
        </Caution>
      </div>
      <Rail title="Medicines">
        <p>
          Most medicines work by replacing dopamine or mimicking its effects in the brain. Levodopa is the most widely used and
          is generally regarded as the most effective for movement symptoms. Other groups include dopamine agonists, MAO-B
          inhibitors, COMT inhibitors and amantadine. Which is chosen, and when, depends on age, symptoms, other conditions and
          preference.
        </p>
        <p>Take medicines exactly as prescribed, and do not stop or change them without speaking to your doctor. Timing often matters.</p>
      </Rail>
      <Rail title="Exercise and physical activity">
        <p>
          Regular exercise is considered one of the most valuable things a person with Parkinson&apos;s can do. Aerobic activity,
          strength training, balance work and activities like dance, tai chi or boxing-style classes designed for Parkinson&apos;s are
          all used. Aim for what you will enjoy and keep doing, and check with your doctor before starting something strenuous.
        </p>
      </Rail>
      <Rail title="Therapies">
        <ul>
          <li><strong>Physical therapy</strong> helps with walking, posture, balance and fall prevention.</li>
          <li><strong>Occupational therapy</strong> looks at everyday tasks such as dressing, eating, writing and arranging the home to make them safer and easier.</li>
          <li><strong>Speech and language therapy</strong> works on voice volume, clarity, swallowing and communication.</li>
        </ul>
      </Rail>
      <Rail title="Nutrition and general wellness">
        <p>
          A varied diet, enough fluids and fibre help with constipation, which is common. Some people find that protein timing
          affects how well levodopa works, so ask your care team before changing how you eat. Staying socially connected
          and keeping up activities you enjoy are part of treatment too.
        </p>
      </Rail>
      <Rail title="Mental health">
        <p>
          Depression, anxiety and apathy are common in Parkinson&apos;s and are often treatable. They are not a sign of weakness. Tell
          your doctor, and consider counselling, support groups and talking with others who understand.
        </p>
      </Rail>
      <Rail title="Sleep">
        <p>
          Vivid dreams, restless nights and daytime sleepiness can be addressed by reviewing medicines, building routines and treating
          specific sleep disorders. Raise sleep problems at appointments, since they may otherwise be overlooked.
        </p>
      </Rail>
      <Rail title="Surgery for selected patients">
        <p>
          Deep brain stimulation (DBS) uses implanted electrodes to modulate abnormal brain activity. It can reduce tremor and
          medicine-related movement fluctuations for carefully selected people, usually after years of living with the
          condition and when medicines no longer control symptoms well. It does not cure Parkinson&apos;s, and it is not suitable for everyone. Specialist
          assessment is needed.
        </p>
      </Rail>
      <Rail title="What treatment cannot do">
        <p>
          Current treatments manage symptoms. They are not a cure, and none has been shown to slow or stop the underlying
          loss of nerve cells. Research into that goal is active; see <Link to="/resources">research opportunities</Link>.
        </p>
      </Rail>
      <AssessmentInvite />
    </>
  )
}
