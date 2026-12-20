import { useState, type FormEvent, type KeyboardEvent } from 'react'
import type { Power, PromptVersion } from '../types'
import { ArrowUp, Spinner } from './Icons'
import { PowerPicker } from './PowerPicker'
import { PromptToggle } from './PromptToggle'

interface QuestionFormProps {
  onAsk: (question: string) => void
  busy: boolean
  promptVersion: PromptVersion
  onPromptVersionChange: (value: PromptVersion) => void
  power: Power
  onPowerChange: (value: Power) => void
  autoFocus?: boolean
}

/** The question box: grows with the text, Enter to send, prompt switch in the corner. */
export function QuestionForm({
  onAsk,
  busy,
  promptVersion,
  onPromptVersionChange,
  power,
  onPowerChange,
  autoFocus,
}: QuestionFormProps) {
  const [text, setText] = useState('')
  const canSend = text.trim().length > 0 && !busy

  function submit(event?: FormEvent) {
    event?.preventDefault()
    if (!canSend) return
    onAsk(text)
    setText('')
  }

  // Enter asks; Shift+Enter adds a new line.
  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <form
      onSubmit={submit}
      className="relative rounded-[22px] border border-black/[0.08] bg-paper p-2 shadow-[0_1px_2px_rgba(0,0,0,0.04),0_12px_32px_-14px_rgba(0,0,0,0.18)] transition-[border-color,box-shadow] duration-300 focus-within:border-black/25 focus-within:shadow-[0_1px_2px_rgba(0,0,0,0.06),0_20px_44px_-18px_rgba(0,0,0,0.3)]"
    >
      <label htmlFor="question" className="sr-only">
        Your question
      </label>
      <textarea
        id="question"
        rows={1}
        maxLength={500}
        autoFocus={autoFocus}
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Ask about values, returns, fees, gains…"
        className="field-sizing-content block max-h-48 min-h-14 w-full resize-none bg-transparent px-3.5 pt-3 text-[16px] leading-relaxed outline-none placeholder:text-faint"
      />
      <div className="flex items-center justify-between pt-1 pr-0.5 pl-3">
        <div className="flex items-center gap-3">
          <PowerPicker value={power} onChange={onPowerChange} disabled={busy} />
          <PromptToggle value={promptVersion} onChange={onPromptVersionChange} disabled={busy} />
        </div>
        <button
          type="submit"
          disabled={!canSend}
          aria-label={busy ? 'Working on the answer' : 'Ask'}
          className="group grid size-9 place-items-center overflow-hidden rounded-full bg-ink text-paper shadow-[0_4px_12px_-4px_rgba(0,0,0,0.5)] transition-[transform,opacity,box-shadow] duration-300 ease-out-soft hover:scale-110 hover:shadow-[0_8px_20px_-6px_rgba(0,0,0,0.6)] active:scale-95 disabled:cursor-not-allowed disabled:opacity-25 disabled:shadow-none disabled:hover:scale-100"
        >
          {busy ? (
            <Spinner />
          ) : (
            <ArrowUp className="size-4 transition-transform duration-300 ease-out-soft group-enabled:group-hover:-translate-y-0.5" />
          )}
        </button>
      </div>
    </form>
  )
}

