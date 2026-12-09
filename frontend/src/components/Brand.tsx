/**
 * The Stillwell mark: a disturbance that settles. A wave enters a square frame, loses height and comes to rest at a point.
 */
export const MARK_PATH = 'M4 20 C6 6 10 6 12 20 S17 32 19.5 20 S23 12 25 20 S28 23.5 30 20 L33 20'

export function Mark({ size = 36, className = '' }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden className={className}>
      <rect x=".75" y=".75" width="38.5" height="38.5" fill="none" stroke="var(--ink)" strokeWidth="1.5" />
      <path d={MARK_PATH} fill="none" stroke="var(--accent)" strokeWidth="2.6" strokeLinecap="round" />
      <circle cx="35" cy="20" r="2.1" fill="var(--ink)" />
    </svg>
  )
}

export function Logo() {
  return (
    <span className="inline-flex items-center gap-2.5 text-ink">
      <Mark size={32} />
      <span className="text-[1.6rem] font-medium leading-none tracking-[-0.035em]">Stillwell</span>
    </span>
  )
}
