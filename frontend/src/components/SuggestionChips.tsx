import type { ReactNode } from 'react'
import { SUGGESTIONS, type SuggestionIcon } from '../lib/suggestions'
import { CoinsIcon, PieIcon, QuestionIcon, ReceiptIcon, TrendIcon, WalletIcon } from './Icons'

const ICONS: Record<SuggestionIcon, ReactNode> = {
  wallet: <WalletIcon />,
  trend: <TrendIcon />,
  receipt: <ReceiptIcon />,
  coins: <CoinsIcon />,
  pie: <PieIcon />,
  question: <QuestionIcon />,
}

interface SuggestionChipsProps {
  onPick: (question: string) => void
  disabled: boolean
  /** ms before the first chip rises in. */
  delay?: number
}

/** Clickable shortcuts for the brief's questions; the full question shows on hover. */
export function SuggestionChips({ onPick, disabled, delay = 200 }: SuggestionChipsProps) {
  return (
    <div className="flex flex-wrap gap-2">
      {SUGGESTIONS.map((suggestion, index) => (
        <button
          key={suggestion.label}
          type="button"
          title={suggestion.question}
          disabled={disabled}
          onClick={() => onPick(suggestion.question)}
          style={{ animationDelay: `${delay + index * 45}ms` }}
          className="group relative flex animate-rise items-center gap-2 overflow-hidden rounded-full border border-black/[0.07] bg-white/75 px-3.5 py-1.5 text-[13px] text-ink-soft shadow-[0_1px_2px_rgba(0,0,0,0.04)] backdrop-blur-md transition-[transform,box-shadow,border-color,color] duration-300 ease-out-soft hover:-translate-y-0.5 hover:border-ink hover:text-paper hover:shadow-[0_10px_22px_-10px_rgba(0,0,0,0.55)] active:translate-y-0 active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:translate-y-0"
        >
          {/* Black fill that grows out from the icon on hover. */}
          <span
            aria-hidden
            className="absolute top-1/2 left-5 size-[220%] -translate-x-1/2 -translate-y-1/2 scale-0 rounded-full bg-ink transition-transform duration-500 ease-out-soft group-hover:scale-100 group-disabled:hidden"
          />
          <span className="relative text-muted transition-[color,transform] duration-300 ease-out-soft group-hover:-rotate-6 group-hover:scale-110 group-hover:text-paper">
            {ICONS[suggestion.icon]}
          </span>
          <span className="relative">{suggestion.label}</span>
        </button>
      ))}
    </div>
  )
}
