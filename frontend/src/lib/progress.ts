// Turns the raw step events from the backend into the list of steps the page shows.

import type { StepEvent } from '../types'

/** A step event plus the time (ms) the browser received it, used for durations. */
export interface TimedStepEvent extends StepEvent {
  at: number
}

export interface ProgressStep {
  key: string
  label: string
  state: 'active' | 'done' | 'failed'
  detail?: string
  sql?: string
  startedAt: number
  endedAt?: number
}

/**
 * Example: writing_sql, running_sql, query_done, writing_answer becomes
 * "Writing SQL" (done), "Running the query" (done, 4 rows), "Writing the answer" (active).
 * Pass `finishedAt` once the answer has arrived, to close the last step.
 */
export function buildSteps(events: TimedStepEvent[], finishedAt?: number): ProgressStep[] {
  const steps: ProgressStep[] = []

  function finishLast(at: number, state: 'done' | 'failed' = 'done', detail?: string) {
    const last = steps.at(-1)
    if (last && last.state === 'active') {
      last.state = state
      last.endedAt = at
      if (detail) last.detail = detail
    }
  }

  for (const event of events) {
    switch (event.step) {
      case 'writing_sql':
        finishLast(event.at)
        steps.push({
          key: `write-${event.attempt}`,
          label: (event.attempt ?? 1) > 1 ? 'Rewriting the SQL using the error' : 'Reading the question and writing SQL',
          state: 'active',
          startedAt: event.at,
        })
        break
      case 'running_sql':
        finishLast(event.at)
        steps.push({
          key: `run-${event.attempt}`,
          label: 'Running the query on the portfolio data',
          state: 'active',
          sql: event.sql,
          startedAt: event.at,
        })
        break
      case 'sql_failed':
        finishLast(event.at, 'failed', event.error)
        break
      case 'query_done':
        finishLast(event.at, 'done', `${event.row_count} ${event.row_count === 1 ? 'row' : 'rows'} returned`)
        break
      case 'writing_answer':
        finishLast(event.at)
        steps.push({ key: 'answer', label: 'Writing the answer from the rows', state: 'active', startedAt: event.at })
        break
    }
  }

  if (finishedAt !== undefined) finishLast(finishedAt)
  return steps
}
