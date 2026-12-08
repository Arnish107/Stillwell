/** Original line drawings. They illustrate the two tasks; they are not patient data. */

export function Logo() {
  return (
    <span className="inline-flex items-center gap-3">
      <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden>
        <rect width="32" height="32" rx="3" fill="var(--accent)" />
        <path d="M3 17c3-9 6-9 8 0s5 9 8 0 5-9 10-2" fill="none" stroke="#f8f7f3" strokeWidth="2.4" strokeLinecap="round" />
      </svg>
      <span className="font-serif text-2xl font-medium tracking-tight">Stillwell</span>
    </span>
  )
}

/** Hero line: a steady sound-wave envelope drawn over a hand-drawn, slightly unsteady wave. Draws once. */
export function HeroWave() {
  return (
    <svg viewBox="0 0 640 360" role="img" aria-label="Line drawing: a sound waveform above a hand-drawn wave" className="w-full h-auto">
      <title>A sound waveform above a hand-drawn wave</title>
      <g fill="none" strokeLinecap="round" strokeLinejoin="round">
        <line x1="10" y1="100" x2="630" y2="100" stroke="var(--rule)" strokeWidth="1.5" />
        <path className="wave-draw" stroke="var(--accent)" strokeWidth="3"
          d="M10 100 l10 -8 l8 20 l10 -34 l8 52 l10 -64 l8 70 l10 -60 l8 66 l10 -78 l8 84 l10 -70 l8 62 l10 -48 l8 56 l10 -64 l8 70 l10 -54 l8 46 l10 -34 l8 40 l10 -48 l8 36 l10 -22 l8 24 l10 -30 l8 22 l10 -14 l8 14 l10 -10 l8 8 l10 -12 l8 14 l10 -8 l8 6 l10 -4 l8 3 l12 -2 l10 2" />
        <path className="wave-draw" stroke="var(--ink)" strokeWidth="2.6" style={{ animationDelay: '1.1s' }}
          d="M10 262 C 50 168, 90 168, 130 262 S 210 356, 250 262 S 332 166, 372 264 S 452 358, 490 260 S 572 168, 630 258" />
      </g>
    </svg>
  )
}

/** Voice diagram: the whole ten-second recording is kept; a small box marks the short stretch the software picks. */
export function VoiceDiagram() {
  return (
    <svg viewBox="0 0 420 150" role="img" aria-label="Diagram: a ten second recording is kept whole, and the software picks its steadiest 0.2 second stretch to measure" className="w-full h-auto">
      <title>Ten seconds recorded; the software picks the steadiest 0.2 second stretch</title>
      <g fill="none" stroke="var(--ink)" strokeWidth="1.6" strokeLinecap="round">
        <path d="M10 60 q9 -34 18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0 t18 0" opacity=".85" />
        <line x1="10" y1="104" x2="410" y2="104" stroke="var(--accent)" strokeWidth="5" />
        <rect x="150" y="94" width="14" height="20" stroke="var(--ink)" strokeWidth="2" />
        <line x1="157" y1="114" x2="157" y2="122" stroke="var(--ink)" strokeWidth="2" />
      </g>
      <g fontSize="12" fill="var(--ink-soft)" fontFamily="var(--font-sans)">
        <text x="10" y="144">0 s</text><text x="394" y="144">10 s</text>
        <text x="100" y="140" fill="var(--ink)">steadiest 0.2 s, picked by the software</text>
      </g>
    </svg>
  )
}

/**
 * Reference for the hand-movement task: one continuous BLUE line on white, sweeping back and forth across the page in five
 * passes with rounded turns. The shape matches the wave task in the training data (checked against its sample images:
 * reports/wave_dataset_samples.png); the blue-on-white presentation is the capture protocol this project requires. It is an
 * original, evenly drawn illustration: not a patient's drawing and not a target to copy exactly.
 */
export function ReferenceWave({ className = '' }: { className?: string }) {
  return (
    <svg viewBox="0 0 520 300" role="img" aria-label="Example of the wave to draw: one continuous blue line on white paper sweeping back and forth across the page in five passes with rounded turns" className={`border border-rule ${className}`} style={{ background: '#ffffff' }}>
      <title>Example wave pattern</title>
      <path fill="none" stroke="#1f4fd1" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"
        d="M50 30 L470 50 C500 52 500 86 470 88 L60 108 C30 110 30 144 60 146 L470 166 C500 168 500 202 470 204 L60 224 C30 226 30 260 60 262 L450 278" />
    </svg>
  )
}
