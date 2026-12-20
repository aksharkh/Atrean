import { useEffect, useRef, useState } from 'react'
import { POWER_LEVELS, powerLevel } from '../lib/power'
import type { Power } from '../types'

interface PowerPickerProps {
  value: Power
  onChange: (value: Power) => void
  disabled: boolean
}

/** "Thinking power" menu: Light, Balanced or Deep. Opens upward from the question box. */
export function PowerPicker({ value, onChange, disabled }: PowerPickerProps) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const current = powerLevel(value)

  // Close on a click outside or on Escape.
  useEffect(() => {
    if (!open) return
    function onPointer(event: PointerEvent) {
      if (!ref.current?.contains(event.target as Node)) setOpen(false)
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="group flex items-center gap-2 rounded-full border border-line py-1 pr-2.5 pl-2 text-xs text-ink-soft transition-colors hover:border-ink/30 hover:text-ink disabled:cursor-not-allowed disabled:opacity-50"
      >
        <PowerBars lit={current.bars} />
        <span>
          <span className="text-faint">Power</span> {current.label}
        </span>
      </button>

      {open && (
        <ul
          role="listbox"
          aria-label="Thinking power"
          className="absolute bottom-full left-0 z-30 mb-2 w-64 origin-bottom-left animate-pop rounded-2xl border border-black/[0.08] bg-paper p-1.5 shadow-[0_16px_40px_-12px_rgba(0,0,0,0.25)]"
        >
          {POWER_LEVELS.map((level) => (
            <li key={level.value}>
              <button
                type="button"
                role="option"
                aria-selected={level.value === value}
                onClick={() => {
                  onChange(level.value)
                  setOpen(false)
                }}
                className={`flex w-full items-start gap-3 rounded-xl px-3 py-2.5 text-left transition-colors ${
                  level.value === value ? 'bg-subtle' : 'hover:bg-subtle/70'
                }`}
              >
                <span className="mt-0.5">
                  <PowerBars lit={level.bars} />
                </span>
                <span className="flex-1">
                  <span className="block text-sm font-medium">{level.label}</span>
                  <span className="block text-xs text-muted">{level.description}</span>
                </span>
                {level.value === value && <span className="mt-1 text-xs text-ink">✓</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** Three rising bars, like a signal meter; `lit` of them are dark. */
export function PowerBars({ lit }: { lit: number }) {
  return (
    <span className="flex h-3 items-end gap-[2px]" aria-hidden>
      {[5, 8, 12].map((height, index) => (
        <span
          key={height}
          style={{ height }}
          className={`w-[3px] rounded-full transition-colors ${index < lit ? 'bg-ink' : 'bg-black/15'}`}
        />
      ))}
    </span>
  )
}
