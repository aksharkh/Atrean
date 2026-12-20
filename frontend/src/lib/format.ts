// Display helpers. They only change how values look; they never calculate new numbers.

import type { Cell } from '../types'

export function isNumber(value: Cell): value is number {
  return typeof value === 'number'
}

/** 1011411.53 -> "1,011,411.53". Text and dates pass through unchanged. */
export function formatCell(value: Cell): string {
  if (value === null) return '–'
  if (isNumber(value)) return value.toLocaleString('en-US', { maximumFractionDigits: 6 })
  return String(value)
}

/** "net_flow_usd" -> "Net flow USD", "return_pct" -> "Return %". */
export function prettyColumn(column: string): string {
  const words = column
    .split('_')
    .map((word) => {
      if (word === 'usd') return 'USD'
      if (word === 'pct') return '%'
      if (word === 'id') return 'ID'
      return word
    })
    .join(' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}

/** "2026-01-02" -> "2 Jan 2026" */
export function formatDate(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00Z`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  })
}

export function formatSeconds(milliseconds: number): string {
  return `${(milliseconds / 1000).toFixed(1)}s`
}

export function formatCost(usd: number): string {
  return `$${usd.toFixed(4)}`
}
