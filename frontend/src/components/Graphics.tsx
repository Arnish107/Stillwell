/** Original line drawings. They illustrate the tasks; they are not patient data. */

/** The whole ten-second recording is kept; a bracket marks the short stretch the software measures. */
export function VoiceDiagram() {
  const bars = Array.from({ length: 80 }, (_, i) => {
    const h = 18 + 30 * Math.abs(Math.sin(i * 0.53)) * (i < 4 ? i / 4 : i > 75 ? (79 - i) / 4 : 1) + (i % 3) * 4
    return { x: 12 + i * 6.7, h }
  })
  return (
    <svg viewBox="0 0 560 230" role="img" aria-label="Diagram: a ten second recording is kept whole, and the software measures its steadiest 0.2 second stretch" className="h-auto w-full">
      {bars.map((b, i) => <rect key={i} x={b.x} y={95 - b.h / 2} width="3" height={b.h} fill={i >= 46 && i < 49 ? 'var(--accent)' : 'var(--accent-muted)'} />)}
      <g fill="none" stroke="var(--ink)" strokeWidth="1.4">
        <path d="M320 34 V24 H340 V34 M320 156 V166 H340 V156" />
        <path d="M12 190 H548 M12 184 V196 M548 184 V196 M280 186 V194" />
      </g>
      <g fill="var(--ink)" fontSize="15" fontFamily="var(--font-mono)">
        <text x="350" y="30">0.2 s measured</text>
        <text x="12" y="218">0 s</text><text x="548" y="218" textAnchor="end">10 s</text>
      </g>
    </svg>
  )
}

/**
 * Reference for the hand-movement task: one continuous BLUE line on white, sweeping back and forth across the page in five
 * passes with rounded turns. The shape matches the wave task in the training data (checked against its sample images);
 * the blue-on-white presentation is the capture protocol this project requires. It is an original, evenly drawn
 * illustration: not a patient's drawing and not a target to copy exactly.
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

/** A line of loops that grows smaller: the handwriting change called micrographia. */
export function ShrinkingScript({ className = '' }: { className?: string }) {
  let x = 14
  let d = `M${x} 92`
  for (let i = 0; i < 13; i++) {
    const s = 1 - i * 0.063
    const w = 46 * s, h = 70 * s
    d += ` C${x + w * 0.9} ${92 - h * 0.2} ${x + w * 0.75} ${92 - h} ${x + w * 0.45} ${92 - h} C${x + w * 0.1} ${92 - h} ${x + w * 0.2} 92 ${x + w} 92`
    x += w
  }
  return (
    <svg viewBox="0 0 420 118" role="img" aria-label="Illustration: a row of handwritten loops becoming smaller from left to right" className={`h-auto w-full ${className}`}>
      <path d="M10 94 H410" stroke="var(--rule)" strokeWidth="1" />
      <path d={d} fill="none" stroke="var(--accent)" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  )
}
