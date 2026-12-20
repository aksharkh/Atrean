// Small line icons drawn in SVG, so they take the text colour and stay sharp at any size.

type IconProps = { className?: string }

export function Spinner({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={`animate-spin ${className}`} aria-hidden>
      <circle cx="8" cy="8" r="6.25" stroke="currentColor" strokeOpacity="0.15" strokeWidth="1.5" />
      <path d="M14.25 8A6.25 6.25 0 0 0 8 1.75" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  )
}

export function CheckCircle({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <circle cx="8" cy="8" r="7" fill="currentColor" />
      <path d="M5 8.2l2 2 4-4.2" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export function CrossCircle({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <circle cx="8" cy="8" r="6.25" stroke="currentColor" strokeWidth="1.5" />
      <path d="M6 6l4 4M10 6l-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  )
}

export function ArrowUp({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M8 13V3M3.5 7.5L8 3l4.5 4.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export function ArrowRight({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M3 8h10M8.5 3.5L13 8l-4.5 4.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export function Chevron({ className = 'size-3.5' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M6 4l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

// Icons for the suggestion chips. Same 16px grid and 1.4 stroke as the others.

const stroke = { stroke: 'currentColor', strokeWidth: 1.4, strokeLinecap: 'round', strokeLinejoin: 'round' } as const

export function WalletIcon({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <rect x="2" y="4" width="12" height="9" rx="2" {...stroke} />
      <path d="M10.5 8.5h1.5M2 6.5h12" {...stroke} />
    </svg>
  )
}

export function TrendIcon({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M2 11.5l4-4 2.5 2.5L14 4.5M10.5 4.5H14V8" {...stroke} />
    </svg>
  )
}

export function ReceiptIcon({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M4 2h8v12l-2-1.2L8 14l-2-1.2L4 14V2z" {...stroke} />
      <path d="M6 5.5h4M6 8h4" {...stroke} />
    </svg>
  )
}

export function CoinsIcon({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <ellipse cx="6.5" cy="5" rx="4" ry="2" {...stroke} />
      <path d="M2.5 5v3c0 1.1 1.8 2 4 2M10.5 7.5c2.2 0 3 .9 3 1.5v2.5c0 1.1-1.8 2-4 2s-4-.9-4-2V10" {...stroke} />
    </svg>
  )
}

export function PieIcon({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M8 2.5A5.5 5.5 0 1 0 13.5 8H8V2.5z" {...stroke} />
      <path d="M10 2.6A5.5 5.5 0 0 1 13.4 6H10V2.6z" {...stroke} />
    </svg>
  )
}

export function QuestionIcon({ className = 'size-4' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <circle cx="8" cy="8" r="6" {...stroke} />
      <path d="M6.5 6.3A1.6 1.6 0 0 1 9.6 6.6c0 1.1-1.6 1.3-1.6 2.4M8 11h.01" {...stroke} />
    </svg>
  )
}

export function PlusIcon({ className = 'size-3.5' }: IconProps) {
  return (
    <svg viewBox="0 0 16 16" fill="none" className={className} aria-hidden>
      <path d="M8 3v10M3 8h10" {...stroke} strokeWidth={1.7} />
    </svg>
  )
}
