import type { ProgressStep } from '../lib/progress'
import { useNow } from '../lib/useNow'
import { CheckCircle, CrossCircle, Spinner } from './Icons'
import { SqlBlock } from './SqlBlock'

interface ProgressStepsProps {
  steps: ProgressStep[]
  /** true while the answer is still coming: timers tick and new SQL is shown. */
  live: boolean
}

/** The vertical list of steps: what the agent has done, and what it is doing right now. */
export function ProgressSteps({ steps, live }: ProgressStepsProps) {
  const now = useNow(live)

  // Before the first step arrives (a few milliseconds), show a placeholder step.
  const shown: ProgressStep[] =
    steps.length > 0 ? steps : [{ key: 'start', label: 'Sending your question', state: 'active', startedAt: now }]

  return (
    <ol className="space-y-0">
      {shown.map((step, index) => (
        <li key={step.key} className="relative animate-rise pb-5 pl-8 last:pb-0">
          {index < shown.length - 1 && <span className="absolute top-6 bottom-1 left-[7.5px] w-px bg-line" aria-hidden />}

          <span className="absolute top-0.5 left-0 text-ink">
            {step.state === 'active' && <Spinner />}
            {step.state === 'done' && <CheckCircle />}
            {step.state === 'failed' && <CrossCircle className="size-4 text-muted" />}
          </span>

          <div className="flex items-baseline justify-between gap-4">
            <span className={step.state === 'active' && live ? 'shimmer-text' : step.state === 'failed' ? 'text-muted' : ''}>
              {step.label}
            </span>
            <span className="shrink-0 font-mono text-xs text-faint tabular-nums">
              {seconds((step.endedAt ?? now) - step.startedAt)}
            </span>
          </div>

          {step.detail && (
            <p className={`mt-1 text-sm ${step.state === 'failed' ? 'font-mono text-xs text-muted' : 'text-muted'}`}>
              {step.state === 'failed' ? `Failed: ${step.detail}` : step.detail}
            </p>
          )}

          {live && step.sql && (
            <div className="mt-3 animate-rise">
              <SqlBlock sql={step.sql} compact />
            </div>
          )}
        </li>
      ))}
    </ol>
  )
}

function seconds(milliseconds: number): string {
  return `${(Math.max(0, milliseconds) / 1000).toFixed(1)}s`
}

