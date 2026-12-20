import { Fragment, useState } from 'react'
import type { ProgressStep } from '../lib/progress'
import { formatCost, formatSeconds } from '../lib/format'
import { powerLevel } from '../lib/power'
import type { AskResponse, Power } from '../types'
import { Chevron } from './Icons'
import { ProgressSteps } from './ProgressSteps'
import { RowsTable } from './RowsTable'
import { SqlBlock } from './SqlBlock'

interface AnswerViewProps {
  response: AskResponse
  steps: ProgressStep[]
  power: Power
}

export function AnswerView({ response, steps, power }: AnswerViewProps) {
  return (
    <div>
      <StepsSummary steps={steps} latencyMs={response.latency_ms} />

      {response.status === 'answered' ? (
        <div className="mt-6">
          <p className="text-[26px] leading-[1.35] font-medium tracking-[-0.02em] text-balance sm:text-[30px]">
            <RevealWords text={response.answer} />
          </p>
          {response.explanation && (
            <p className="mt-4 max-w-2xl animate-rise leading-relaxed text-muted [animation-delay:400ms]">
              {response.explanation}
            </p>
          )}
        </div>
      ) : (
        <div className="mt-6 animate-rise rounded-2xl border border-ink/80 px-6 py-5">
          <p className="font-medium">
            {response.status === 'cannot_answer' ? "The data can't answer this" : 'Something went wrong'}
          </p>
          <p className="mt-1.5 leading-relaxed text-muted">{response.answer}</p>
        </div>
      )}

      {response.sql && (
        <section className="mt-10 animate-rise [animation-delay:250ms]">
          <SectionTitle>Query</SectionTitle>
          <SqlBlock sql={response.sql} />
        </section>
      )}

      {response.columns.length > 0 && (
        <section className="mt-8 animate-rise [animation-delay:350ms]">
          <SectionTitle>
            Rows used <span className="font-normal text-faint">{response.rows.length}</span>
          </SectionTitle>
          <RowsTable columns={response.columns} rows={response.rows} />
        </section>
      )}

      <Stats response={response} power={power} />
    </div>
  )
}

/** "Worked through 3 steps in 8.6s", which opens to show the steps again. */
function StepsSummary({ steps, latencyMs }: { steps: ProgressStep[]; latencyMs: number }) {
  const [open, setOpen] = useState(false)
  if (steps.length === 0) return null

  return (
    <div>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex items-center gap-1.5 text-sm text-muted transition-colors hover:text-ink"
      >
        Worked through {steps.length} {steps.length === 1 ? 'step' : 'steps'} in {formatSeconds(latencyMs)}
        <Chevron className={`size-3.5 transition-transform duration-300 ${open ? 'rotate-90' : ''}`} />
      </button>
      {open && (
        <div className="mt-4 border-l border-line pl-5">
          <ProgressSteps steps={steps} live={false} />
        </div>
      )}
    </div>
  )
}

/** Shows the answer one word after another, each coming into focus. */
function RevealWords({ text }: { text: string }) {
  return text.split(' ').map((word, index) => (
    <Fragment key={index}>
      <span className="inline-block animate-word" style={{ animationDelay: `${Math.min(index * 30, 1400)}ms` }}>
        {word}
      </span>{' '}
    </Fragment>
  ))
}

function SectionTitle({ children }: { children: React.ReactNode }) {
  return <h3 className="mb-3 flex items-baseline gap-2 text-sm font-medium">{children}</h3>
}

function Stats({ response, power }: { response: AskResponse; power: Power }) {
  const items = [
    ['Time', formatSeconds(response.latency_ms)],
    ['Cost', formatCost(response.cost_usd)],
    ['Tokens', `${response.input_tokens.toLocaleString()} in, ${response.output_tokens.toLocaleString()} out`],
    ['SQL attempts', String(response.sql_attempts)],
    ['Thinking power', powerLevel(power).label],
    ['Prompt', response.prompt_version],
  ]
  return (
    <dl className="mt-10 grid grid-cols-2 gap-x-8 gap-y-3 border-t border-line pt-5 text-xs sm:grid-cols-3 lg:grid-cols-6">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-faint">{label}</dt>
          <dd className="mt-0.5 font-mono text-ink-soft tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  )
}
