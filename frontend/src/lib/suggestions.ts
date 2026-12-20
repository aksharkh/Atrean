// The six questions from the brief, with a short label for the clickable chips.
// Clicking a chip asks the full question.

export type SuggestionIcon = 'wallet' | 'trend' | 'receipt' | 'coins' | 'pie' | 'question'

export interface Suggestion {
  label: string
  question: string
  icon: SuggestionIcon
}

export const SUGGESTIONS: Suggestion[] = [
  {
    label: 'Total value on 30 Sep',
    question: 'What was the total market value of all accounts in USD on 2026-09-30?',
    icon: 'wallet',
  },
  {
    label: 'Best account in Q3',
    question: 'Which account had the highest return in Q3 2026, excluding deposits and withdrawals?',
    icon: 'trend',
  },
  { label: 'Fees by account', question: 'How much was paid in fees in 2026, by account?', icon: 'receipt' },
  { label: 'Realized gains', question: 'What is the realized gain on all sales in 2026?', icon: 'coins' },
  {
    label: 'Equity share on 30 Jun',
    question: 'What share of the total portfolio was in equities on 2026-06-30?',
    icon: 'pie',
  },
  { label: 'Bond fund yield 2025', question: "What was the bond fund's dividend yield in 2025?", icon: 'question' },
]
