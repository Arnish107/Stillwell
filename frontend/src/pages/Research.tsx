import { useEffect, useState, type ReactNode } from 'react'
import { PageHeader, Rail } from '../components/Page'
import { getModelInfo } from '../lib/api'

/* eslint-disable @typescript-eslint/no-explicit-any */
const pct = (v?: number) => (typeof v === 'number' ? (v * 100).toFixed(1) + '%' : '—')

function Row({ k, children }: { k: ReactNode; children: ReactNode }) {
  return <tr className="border-t border-rule align-top"><th scope="row" className="py-2 pr-4 text-left font-semibold">{k}</th><td className="py-2">{children}</td></tr>
}

function Metrics({ m }: { m?: any }) {
  if (!m) return <span className="text-soft">—</span>
  const c = m.confusion_matrix
  return (
    <span>
      accuracy <strong>{pct(m.accuracy)}</strong> ({pct(m.accuracy_95ci_wilson?.[0])}–{pct(m.accuracy_95ci_wilson?.[1])}), sensitivity {pct(m.sensitivity)}, specificity {pct(m.specificity)},
      precision {pct(m.precision)}, F1 {pct(m.f1)}, balanced accuracy {pct(m.balanced_accuracy)}. Confusion (true healthy / Parkinson&apos;s → predicted): {c?.tn}/{c?.fp} and {c?.fn}/{c?.tp}.
    </span>
  )
}

export default function Research() {
  const [info, setInfo] = useState<any>(null)
  const [loaded, setLoaded] = useState(false)
  useEffect(() => { getModelInfo().then((i) => { setInfo(i); setLoaded(true) }) }, [])
  const v = info?.voice, w = info?.wave, f = info?.fusion_evaluation, fz = info?.fusion

  return (
    <>
      <PageHeader
        eyebrow="Research and methodology"
        title="How this project works, and where it falls short"
        lede="Stillwell is a student science and engineering project. This page describes what was built, what it was trained on, and what has and has not been shown."
      />
      <Rail title="The engineering objective">
        <p>
          To find out whether two easy-to-collect inputs, a short sustained vowel and a hand-drawn wave, can be turned into working screening
          models that people can use from a browser, and whether combining the two helps. The tool is built openly enough that its weaknesses are visible.
        </p>
        <p>
          It is an engineering exercise. It has <strong>not</strong> been tested in a clinical study, reviewed by a regulator or endorsed by any medical organization, and nothing here describes clinical effectiveness.
        </p>
      </Rail>

      <Rail title="Voice model">
        <p>
          <strong>Input:</strong> a ten-second sustained &ldquo;ahhh&rdquo;. The whole recording is converted to MP3 and analysed; nothing is trimmed in advance. The software slides a 0.2-second window along the recording in 0.01-second steps,
          keeps only windows that are at least 95% voiced, and picks the one with the lowest combination of shimmer and jitter. Praat then measures that window.
        </p>
        <p>
          <strong>13 measurements:</strong> five jitter measures (MDVP:Jitter %, absolute, RAP, PPQ, DDP), six shimmer measures (MDVP:Shimmer, in dB, APQ3, APQ5, APQ, DDA), the noise-to-harmonics ratio (NHR) and the harmonics-to-noise ratio (HNR).
        </p>
        <p>
          <strong>Model:</strong> logistic regression with balanced class weighting. The first twelve measurements are right-skewed, so their natural logarithm is taken (HNR is left as it is); they are then standardised with a scaler
          fitted on the training data only. The strength of regularisation (C = 0.03) was picked from a short list using 4-fold stratified cross-validation that keeps each person&apos;s recordings together. Cross-validation scored 0.03 and 0.01 almost identically, so 0.03 was kept because it is the value the supplied notebook chose.
        </p>
        <p>
          <strong>Data:</strong> the Oxford/UCI Parkinson&apos;s voice dataset: {v?.recordings ?? 195} recordings from {v?.people ?? 32} people. People, not recordings, are split into training (about 70%), validation (about 10%) and test (about 20%) groups, within each diagnosis group, so one person never appears on both sides.
        </p>
      </Rail>

      <Rail title="Hand-drawn wave model">
        <p>
          <strong>Input:</strong> a photograph or scan of a wave drawn in blue colored pencil or crayon on plain white paper. The picture is converted to a lossless colour PNG, optionally trimmed of empty paper, then resized once to 224 × 224 pixels and scaled the way MobileNetV2 expects.
        </p>
        <p>
          <strong>Model:</strong> a MobileNetV2 image network pre-trained on ImageNet and kept frozen, with a two-class head added and trained (transfer learning). <strong>Data:</strong> the wave drawings (not the spirals) in the public Kaggle
          &ldquo;Parkinson YOLO dataset&rdquo;: {w?.images ?? 1734} images, split about 80% / 10% / 10% into training, validation and test sets.
        </p>
        <p>
          About half of those training drawings are blue ink on bluish-tinted paper and about half are gray pencil; none is blue on pure white paper. The blue-on-white capture protocol is therefore a small shift from the training images.
        </p>
      </Rail>

      <Rail title="Combining the two">
        {fz ? (
          <>
            <p>
              The combined output is a <strong>weighted late fusion</strong>: combined score = {fz.voice_weight} × voice score + {fz.wave_weight} × drawing score, and the larger of the two class scores wins.
              The voice weight was <strong>chosen by a search</strong>, not set by hand: 21 candidate weights from 0 to 1 in steps of 0.05 were scored by accuracy on {f?.validation_pairs?.toLocaleString() ?? 'a set of'} simulated validation pairs
              ({f?.validation_unique_recordings} recordings from only {f?.validation_unique_people} people, each paired at random with drawings of the same group), and the first weight with the highest accuracy was kept.
            </p>
            {fz.modality_excluded === 'voice' && (
              <p>
                <strong>The search gave the voice zero weight.</strong> Accuracy on the validation pairs was tied at {pct(Math.max(...Object.values<number>(fz.validation_accuracy_by_weight ?? { a: 0 })))} for voice weights {fz.tied_best_weights?.join(', ')}, and ties go to the smaller weight.
                The combined output is therefore identical to the drawing result, and the voice recording does not influence it. On those same validation pairs the voice model alone scored {pct(fz.validation_accuracy_by_weight?.['1.00'] ?? 0)}.
              </p>
            )}
            {fz.modality_excluded === 'drawing' && <p><strong>The search gave the drawing zero weight</strong>, so the combined output is identical to the voice result.</p>}
          </>
        ) : <p className="text-soft" role="status">Loading the fusion details…</p>}
        <p>The combined score is not a probability, not a diagnosis and not a measure of severity. This project does not claim that combining the two improves accuracy.</p>
        <p>The result page shows <strong>one</strong> result, marked as experimental, with one sentence on which classification the current configuration relies on. The separate voice and drawing outputs are still computed and returned by the analysis service for testing and research.</p>
      </Rail>

      <section data-section className="wrap grid-12 scroll-mt-6 border-t border-ink py-12 md:py-16" aria-labelledby="evaluation">
        <h2 id="evaluation" className="lg:sticky lg:top-8 lg:col-span-4 lg:self-start">Results actually measured</h2>
        <div className="min-w-0 space-y-8 lg:col-span-7 lg:col-start-6">
          {!loaded && <p role="status" className="text-soft">Loading the recorded evaluation…</p>}
          {loaded && !info?.available && <p className="notice notice-warn">The assessment service is not reachable right now, so the recorded numbers cannot be shown. They are also in MODEL-EVALUATION.md in the project files.</p>}

          {v && (
            <div>
              <h3>Voice model, independent test set</h3>
              <p className="notice notice-warn mt-3">
                <strong>Not validated on outside recordings.</strong> The numbers below come from the original dataset. On 81 short telephone recordings from a different public dataset, this voice model did no better than guessing (ROC-AUC 0.43, where 0.5 is guessing; 95% interval 0.30 to 0.56).
                That test skipped the app&apos;s minimum-length check, and it cannot show why the model failed.
              </p>
              <p className="mt-2 text-soft">
                {v.split?.test?.recordings} recordings from {v.split?.test?.people} people the model never saw (training: {v.split?.train?.recordings} recordings, {v.split?.train?.people} people; validation: {v.split?.val?.recordings} recordings, {v.split?.val?.people} people).
              </p>
              <table className="mt-3 w-full border-collapse text-left"><tbody>
                <Row k="Test">{<Metrics m={v.test} />}</Row>
                <Row k={`Leave-people-out check (all ${v.people} people, 5 repeats)`}>
                  accuracy {pct(v.leave_people_out_cv_all_people?.mean?.accuracy)}, sensitivity {pct(v.leave_people_out_cv_all_people?.mean?.sensitivity)}, specificity {pct(v.leave_people_out_cv_all_people?.mean?.specificity)}
                </Row>
              </tbody></table>
              <p className="mt-3 text-soft">With only {v.split?.test?.people} test people, one person can move the accuracy by many points. Always predicting &ldquo;Parkinson&apos;s&rdquo; would score {pct(v.test?.majority_class_baseline_accuracy)} on this test set.</p>
            </div>
          )}

          {w && (
            <div>
              <h3>Drawing model, independent test set</h3>
              <p className="mt-2 text-soft">{w.split?.test?.images} images (training: {w.split?.train?.images}; validation: {w.split?.val?.images}).</p>
              <table className="mt-3 w-full border-collapse text-left"><tbody>
                <Row k="Test"><Metrics m={w.test} /></Row>
                <Row k="Drawings with no near-twin in training">
                  {w.near_duplicate_audit?.without_near_twin_in_training ? <>n = {w.near_duplicate_audit.without_near_twin_in_training.n}, accuracy {pct(w.near_duplicate_audit.without_near_twin_in_training.accuracy)}</> : '—'}
                </Row>
              </tbody></table>
              <p className="mt-3 text-soft">
                The drawing dataset has no person identifiers, so it was split by image. {pct(w.near_duplicate_audit?.fraction_of_test_with_near_identical_training_image)} of the test drawings have a near-identical copy in the training set, which can inflate the headline figure.
              </p>
            </div>
          )}

          {f && (
            <div>
              <h3>Combined output, <em>simulated</em> test</h3>
              <div className="notice notice-warn mt-3">
                <p className="font-semibold">This is not a test on real paired measurements.</p>
                <p className="mt-1">
                  The voice and drawing datasets come from different people. To evaluate the combination, each test recording was paired with a random test drawing <em>of the same diagnosis group</em>, repeated {f.pairs / f.unique_voice_recordings} times.
                  That makes {f.pairs?.toLocaleString()} pairs, but they reuse the same {f.unique_voice_recordings} recordings (from {f.unique_voice_people} people) and {f.unique_drawings} drawings over and over. They are <strong>not</strong> {f.pairs?.toLocaleString()} independent trials or people.
                </p>
              </div>
              <table className="mt-3 w-full border-collapse text-left"><tbody>
                <Row k="Voice alone (paired test)">{pct(f.voice_on_paired_test?.accuracy)}</Row>
                <Row k="Drawing alone (paired test)">{pct(f.wave_on_paired_test?.accuracy)}</Row>
                <Row k="Combined (paired test)">{pct(f.fused_on_paired_test?.accuracy)}</Row>
                <Row k="Combined minus the better single model">{f.difference_vs_best_single_percentage_points > 0 ? '+' : ''}{f.difference_vs_best_single_percentage_points} percentage points</Row>
                <Row k="Voice weight used (chosen on validation pairs)">{f.weights?.voice} (drawing {f.weights?.wave})</Row>
              </tbody></table>
              <p className="mt-3 text-soft">
                {f.difference_vs_best_single_percentage_points === 0 ? 'Because the voice received zero weight, the combined output is the drawing result, so the combined and drawing figures are the same by construction. This test therefore gives no evidence that combining the two helps.' : 'A difference like this on a simulated pairing should not be read as proof that combining helps. It was not tested for statistical significance.'}</p>
            </div>
          )}
        </div>
      </section>

      <Rail title="Technical limitations">
        <ul>
          <li><strong>One 0.2-second window.</strong> The voice measurements come from the steadiest 0.2 seconds the software can find, whereas the training measurements came from clinical software on longer recordings. The two are not guaranteed to be comparable.</li>
          <li><strong>Choosing the steadiest window may hide the signal.</strong> Selecting the stretch with the lowest jitter and shimmer could suppress some of the very irregularity this project is trying to measure. The method is used as supplied; its clinical validity has not been tested.</li>
          <li><strong>Recording conditions.</strong> Training recordings came from clinical equipment. Phones and laptops add noise, filtering and compression, and the browser&apos;s recording is compressed again when converted to MP3.</li>
          <li><strong>Unusual measurements.</strong> When a voice measurement lies more than three standard deviations from the training data, the analysis service flags it. The model still produces an answer, so treat those answers with extra caution. The result page does not list these flags, because the voice model does not count toward the result.</li>
          <li><strong>Drawing conditions.</strong> Lighting, shadows, camera angle and the colour of the paper and pencil all change the picture. The model also gives a confident answer for any line drawing, even one that is not a wave.</li>
        </ul>
      </Rail>
      <Rail title="Scientific limitations">
        <ul>
          <li>Small voice dataset: {v?.people ?? 32} people, and a test group of {v?.split?.test?.people ?? 7}. Any figure from it is very uncertain.</li>
          <li>People in the training data had an established diagnosis. Nothing here shows the tool can detect early or pre-symptomatic disease.</li>
          <li>Other conditions (other voice disorders, essential tremor, arthritis, normal ageing) can produce similar patterns and were not part of the comparison.</li>
          <li>The combined method was only evaluated by pairing recordings and drawings from different people. It has never been tested on a person&apos;s own paired measurements.</li>
          <li>Output scores are uncalibrated. A score of 0.9 does not mean a 90% chance of anything.</li>
          <li>No clinical validation has been done.</li>
        </ul>
      </Rail>
      <Rail title="What was corrected">
        <p>
          The supplied notebook scaled all the training data before cross-validating, so each held-out fold had influenced the scaling it was judged under. We now fit the scaler inside every fold when choosing the regularisation strength
          (the final model is fitted exactly as in the notebook). The notebook&apos;s own selection and the corrected one are both recorded in the project files.
        </p>
      </Rail>
      <Rail title="Future research">
        <ul>
          <li>Collect consented voice recordings and drawings from the <em>same</em> people, with clinical labels, and evaluate the combination properly.</li>
          <li>Compare the 0.2-second window with longer windows and with analysis that does not pick the steadiest stretch.</li>
          <li>Choose and validate the fusion weight on real paired data from the same people; the current weight comes from simulated pairs built from {f?.validation_unique_people ?? 3} validation people.</li>
          <li>Study blue-on-white photographs taken on phones, and test across devices, lighting and paper.</li>
          <li>Calibrate the outputs and report uncertainty before any claim of usefulness.</li>
        </ul>
      </Rail>
      <section className="wrap rule-top py-10">
        <details className="disclosure border-y border-rule">
          <summary>Datasets and credits</summary>
          <ul className="prose measure pb-5 pl-9">
            <li>Little MA, McSharry PE, Roberts SJ, Costello DAE, Moroz IM. Exploiting nonlinear recurrence and fractal scaling properties for voice disorder detection. BioMedical Engineering OnLine 2007. Data via the UCI Machine Learning Repository.</li>
            <li>Parkinson YOLO dataset by cornelioac on Kaggle (wave drawings).</li>
            <li>Praat by Paul Boersma and David Weenink, accessed through Parselmouth by Yannick Jadoul.</li>
          </ul>
        </details>
      </section>
    </>
  )
}
