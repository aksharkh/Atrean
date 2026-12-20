import { useEffect, useRef } from 'react'
import { buildSteps, type TimedStepEvent } from '../lib/progress'
import type { AskResponse, Power, PromptVersion } from '../types'
import { AnswerView } from './AnswerView'
import { useNow } from '../lib/useNow'
import { ProgressSteps } from './ProgressSteps'

/** One question and everything that came back for it. */
export interface TurnData {
  id: number
  question: string
  promptVersion: PromptVersion
  power: Power
  startedAt: number
  events: TimedStepEvent[]
  state: 'loading' | 'done' | 'failed'
  response?: AskResponse
  finishedAt?: number
  error?: string
}

export function Turn({ turn }: { turn: TurnData }) {
  const ref = useRef<HTMLElement>(null)

  // Bring a new question into view as soon as it is asked.
  useEffect(() => {
    ref.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [])

  const steps = buildSteps(turn.events, turn.finishedAt)

  return (
    <article ref={ref} className="scroll-mt-20 animate-rise">
      <h2 className="text-xl font-medium tracking-[-0.015em] text-balance">{turn.question}</h2>

      <div className="mt-6">
        {turn.state === 'loading' && <Working steps={steps} startedAt={turn.startedAt} />}
        {turn.state === 'done' && turn.response && <AnswerView response={turn.response} steps={steps} power={turn.power} />}
        {turn.state === 'failed' && (
          <div className="animate-rise rounded-2xl border border-ink/80 px-6 py-5">
            <p className="font-medium">The request didn't go through</p>
            <p className="mt-1.5 text-muted">{turn.error}</p>
          </div>
        )}
      </div>
    </article>
  )
}

/** Shown while the agent works: the live steps and a running clock. */
function Working({ steps, startedAt }: { steps: ReturnType<typeof buildSteps>; startedAt: number }) {
  const now = useNow(true)
  return (
    <div className="rounded-2xl border border-line p-5">
      <div className="mb-4 flex items-center justify-between text-xs text-faint">
        <span>Working on it</span>
        <span className="font-mono tabular-nums">{((now - startedAt) / 1000).toFixed(1)}s</span>
      </div>
      <ProgressSteps steps={steps} live />
    </div>
  )
}
