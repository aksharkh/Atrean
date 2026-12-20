import type { PromptVersion } from '../types'

const OPTIONS: { value: PromptVersion; hint: string }[] = [
  { value: 'v2', hint: 'Prompt v2: cleaned views, return macros and data notes' },
  { value: 'v1', hint: 'Prompt v1: raw tables only (the baseline in the evals)' },
]

interface PromptToggleProps {
  value: PromptVersion
  onChange: (value: PromptVersion) => void
  disabled: boolean
}

/** Switch between the two prompt versions compared in the evals. */
export function PromptToggle({ value, onChange, disabled }: PromptToggleProps) {
  return (
    <div role="radiogroup" aria-label="Prompt version" className="flex items-center gap-2 text-xs">
      <span className="text-faint">Prompt</span>
      <div className="relative flex rounded-full bg-subtle p-0.5">
        {/* The black pill slides to the chosen option. */}
        <span
          aria-hidden
          className={`absolute top-0.5 bottom-0.5 w-9 rounded-full bg-ink transition-transform duration-300 ease-out-soft ${
            value === 'v1' ? 'translate-x-9' : ''
          }`}
        />
        {OPTIONS.map((option) => (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={value === option.value}
            aria-label={option.hint}
            title={option.hint}
            disabled={disabled}
            onClick={() => onChange(option.value)}
            className={`relative w-9 rounded-full py-1 font-medium transition-colors duration-300 disabled:cursor-not-allowed ${
              value === option.value ? 'text-paper' : 'text-muted hover:text-ink'
            }`}
          >
            {option.value}
          </button>
        ))}
      </div>
    </div>
  )
}
