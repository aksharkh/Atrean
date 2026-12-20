// The three thinking-power levels shown to the user. The backend decides which Claude model each uses.

import type { Power } from '../types'

export interface PowerLevel {
  value: Power
  label: string
  description: string
  bars: number // how many of the 3 bars light up in the icon
}

export const POWER_LEVELS: PowerLevel[] = [
  { value: 'light', label: 'Light', description: 'Quick answers for simple lookups', bars: 1 },
  { value: 'balanced', label: 'Balanced', description: 'Good for most questions', bars: 2 },
  { value: 'deep', label: 'Deep', description: 'Thinks hardest, best for returns and gains', bars: 3 },
]

export function powerLevel(value: Power): PowerLevel {
  return POWER_LEVELS.find((level) => level.value === value) ?? POWER_LEVELS[2]
}
