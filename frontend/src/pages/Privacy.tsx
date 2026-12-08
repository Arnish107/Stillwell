import { PageHeader, Rail } from '../components/Page'

export default function Privacy() {
  return (
    <>
      <PageHeader
        eyebrow="Privacy"
        title="What happens to your voice and your drawing"
        lede="This describes what the software actually does today. If that changes, this page will change with it."
      />
      <Rail title="What we collect">
        <p>
          No name, email address, date of birth or account. We do not use cookies, advertising, analytics or tracking tools, and
          the website stores nothing in your browser&apos;s local storage. Refreshing the page clears your assessment.
        </p>
        <p>The only personal data involved is what you choose to submit: a voice recording and a scanned drawing. Both can reveal health information, so please treat them as sensitive.</p>
      </Rail>
      <Rail title="When the microphone is on">
        <p>
          Your browser asks for permission only after you press &ldquo;Prepare microphone&rdquo;. From that moment until the recording ends or you
          cancel, the microphone is open and your browser will show its recording indicator. During preparation the sound is used
          only to draw the level meter on your screen; it is not saved. Audio is recorded for the 10 seconds after the countdown. When
          that finishes, the microphone is switched off.
        </p>
      </Rail>
      <Rail title="Where your files go">
        <p>
          <strong>They leave your device.</strong> Analysis happens on our server, not in your browser. The recording and drawing are
          sent over an encrypted (HTTPS) connection when you choose to analyze them, and at the &ldquo;preview&rdquo; step for drawings.
        </p>
        <ul>
          <li>The server writes your files to a temporary folder used only for that single request. Your recording is converted to MP3 and your drawing to a PNG picture inside that folder, without filters, and both are deleted with it.</li>
          <li>If a photo is too large for the 4 MB upload limit, your own browser makes it smaller before sending it. The colours are kept.</li>
          <li>The folder is deleted as soon as the request finishes, whether it succeeded or failed. Any leftovers are also cleared when the server starts.</li>
          <li>Nothing is kept in a database. Results are returned to your browser and exist only on your screen.</li>
          <li>The server&apos;s own log records the type of request and whether it succeeded, not your files or your results.</li>
        </ul>
      </Rail>
      <Rail title="Hosting provider">
        <p>
          Stillwell runs on a hosting platform. Like any host, it may keep ordinary connection records such as your IP address,
          the time and the address requested, under its own privacy policy, which we do not control. We do not send your files or results to any other company or service.
        </p>
      </Rail>
      <Rail title="Is anything used for training?">
        <p>No. Submissions are never added to training data, and the models are not changed by anything you submit.</p>
      </Rail>
      <Rail title="Your summary">
        <p>The downloadable or printable summary is created in your own browser. We never receive it. Keep it somewhere private, since it contains health-related results.</p>
      </Rail>
      <Rail title="What this page does not claim">
        <p>
          This is a research prototype. It has not been assessed against health privacy regulations such as HIPAA or GDPR&apos;s special-category rules, and
          it makes no claim to comply with them. Please use it only for the approved testing or demonstration it is offered for.
        </p>
      </Rail>
    </>
  )
}
