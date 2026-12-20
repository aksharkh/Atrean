import type { BackendState, Health } from '../types'
import { DataRangeBadge } from './DataRangeBadge'
import { PlusIcon, Spinner } from './Icons'

interface HeaderProps {
  health: Health | null
  backend: BackendState
  /** Shown once a question has been asked: clears the page for a fresh start. */
  onReset?: () => void
  /** Solid bar for the scrolling thread; transparent over the start page. */
  solid?: boolean
}

/** Brand in the top-left corner, data range and actions in the top-right corner. */
export function Header({ health, backend, onReset, solid = false }: HeaderProps) {
  return (
    <header
      className={`top-0 z-20 w-full ${solid ? 'sticky border-b border-black/[0.06] bg-canvas/80 backdrop-blur-md' : 'absolute'}`}
    >
      <div className="flex h-16 items-center justify-between gap-4 px-5 sm:px-8">
        <button
          type="button"
          onClick={onReset}
          disabled={!onReset}
          className="flex items-center gap-3"
          aria-label="Atrean, ask my portfolio"
        >
          <Wordmark />
          <span className="hidden h-4 w-px bg-black/15 sm:block" aria-hidden />
          <span className="hidden text-sm text-ink-soft sm:inline">Ask my portfolio</span>
        </button>

        <div className="flex items-center gap-3 text-sm">
          {backend === 'waking' && (
            <span className="flex items-center gap-2 rounded-full border border-black/[0.08] bg-white/60 px-3 py-1.5 text-[13px] text-ink-soft backdrop-blur-md">
              <Spinner className="size-3.5" />
              Waking up the server…
            </span>
          )}
          {backend === 'offline' && <span className="text-ink">Backend offline</span>}
          {health && (
            <span className="hidden sm:block">
              <DataRangeBadge health={health} />
            </span>
          )}
          {onReset && <NewQuestionButton onClick={onReset} />}
        </div>
      </div>
    </header>
  )
}

/** Black pill: on hover the plus turns, the pill widens a little and a light sweeps across it. */
function NewQuestionButton({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="group relative flex items-center gap-2 overflow-hidden rounded-full bg-ink py-2 pr-4 pl-3.5 text-[13px] font-medium text-paper shadow-[0_6px_16px_-8px_rgba(0,0,0,0.6)] transition-[padding,box-shadow,transform] duration-300 ease-out-soft hover:pr-5 hover:shadow-[0_10px_24px_-10px_rgba(0,0,0,0.7)] active:scale-[0.97]"
    >
      <span
        aria-hidden
        className="absolute inset-y-0 -left-1/2 w-1/3 -skew-x-12 bg-linear-to-r from-transparent via-white/25 to-transparent transition-transform duration-700 ease-out-soft group-hover:translate-x-[420%]"
      />
      <PlusIcon className="size-3.5 transition-transform duration-500 ease-out-soft group-hover:rotate-90" />
      New question
    </button>
  )
}

/**
 * Atrean's own logo (public/atrean-logo-white.png, from atrean.com). The file is white for dark
 * backgrounds; `brightness-0` turns every pixel black so it shows on our light page.
 */
export function Wordmark() {
  return <img src="/atrean-logo-white.png" alt="atrean" className="h-[22px] w-auto brightness-0" />
}
