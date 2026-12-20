import type { Health } from '../types'
import { formatDate } from '../lib/format'

const MONTHS = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']
// Bar heights in px: a fixed wave shape, purely decorative.
const HEIGHTS = [6, 9, 12, 8, 11, 14, 10, 13, 9, 12, 7, 10]

/**
 * The data range as a tiny 12-month bar chart: months with data are dark, the rest faint.
 * On hover the bars bounce like an equaliser and the exact dates appear.
 */
export function DataRangeBadge({ health }: { health: Health }) {
  const from = new Date(`${health.data_from}T00:00:00Z`)
  const to = new Date(`${health.data_to}T00:00:00Z`)
  const covered = (month: number) => month >= from.getUTCMonth() && month <= to.getUTCMonth()

  return (
    <div className="group relative">
      <div className="flex cursor-default items-center gap-3 rounded-full border border-black/[0.08] bg-white/60 py-1.5 pr-3.5 pl-3 backdrop-blur-md transition-colors duration-300 group-hover:bg-white">
        <span className="flex h-3.5 items-end gap-[2px]" aria-hidden>
          {MONTHS.map((_, month) => (
            <span
              key={month}
              style={{ height: HEIGHTS[month], animationDelay: `${month * 70}ms` }}
              className={`w-[2.5px] origin-bottom rounded-full group-hover:animate-wave ${
                covered(month) ? 'bg-ink' : 'bg-black/15'
              }`}
            />
          ))}
        </span>
        <span className="text-[13px] font-medium tabular-nums">
          {from.toLocaleDateString('en-GB', { month: 'short', timeZone: 'UTC' })} –{' '}
          {to.toLocaleDateString('en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' })}
        </span>
      </div>

      {/* Exact dates, shown on hover. */}
      <div className="pointer-events-none absolute top-full right-0 mt-2 w-56 translate-y-1 rounded-xl border border-black/[0.08] bg-paper p-3 text-xs opacity-0 shadow-[0_12px_32px_-12px_rgba(0,0,0,0.25)] transition duration-200 group-hover:translate-y-0 group-hover:opacity-100">
        <p className="font-medium">Portfolio data</p>
        <p className="mt-1 text-muted">
          {formatDate(health.data_from)} to {formatDate(health.data_to)}. Questions outside these dates can't be
          answered.
        </p>
      </div>
    </div>
  )
}
