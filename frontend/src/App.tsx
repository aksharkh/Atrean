import { useCallback, useEffect, useState } from 'react'
import { askQuestionStream, getHealth } from './api'
import { Header } from './components/Header'
import { IntroSplash } from './components/IntroSplash'
import { QuestionForm } from './components/QuestionForm'
import { ScrollRail } from './components/ScrollRail'
import { SuggestionChips } from './components/SuggestionChips'
import { Turn, type TurnData } from './components/Turn'
import { TypeText } from './components/TypeText'
import { formatDate } from './lib/format'
import type { BackendState, Health, Power, PromptVersion } from './types'

export default function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [backend, setBackend] = useState<BackendState>('checking')
  const [promptVersion, setPromptVersion] = useState<PromptVersion>('v2')
  const [power, setPower] = useState<Power>('deep')
  const [turns, setTurns] = useState<TurnData[]>([])
  // The intro plays once per page load. `revealed` turns true when it starts opening, which is when
  // the start page's own entrance (typed heading, rising chips) begins.
  const [intro, setIntro] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  const [revealed, setRevealed] = useState(!intro)
  const reveal = useCallback(() => setRevealed(true), [])
  const endIntro = useCallback(() => setIntro(false), [])

  // On first load: check the backend, and learn the data range and default power.
  // The free Render server sleeps when idle and takes up to a minute to wake, failing requests
  // meanwhile, so keep retrying for a while before calling it offline.
  useEffect(() => {
    let cancelled = false
    const giveUpAt = Date.now() + 90_000

    async function check() {
      try {
        const result = await getHealth()
        if (cancelled) return
        setHealth(result)
        setPower(result.default_power)
        setBackend('ready')
      } catch {
        if (cancelled) return
        if (Date.now() > giveUpAt) {
          setBackend('offline')
        } else {
          setBackend('waking')
          setTimeout(check, 4000)
        }
      }
    }
    check()
    return () => {
      cancelled = true
    }
  }, [])

  const busy = turns.some((turn) => turn.state === 'loading')

  /** Changes one turn in the list, by id. */
  function updateTurn(id: number, change: (turn: TurnData) => TurnData) {
    setTurns((previous) => previous.map((turn) => (turn.id === id ? change(turn) : turn)))
  }

  async function ask(text: string) {
    const question = text.trim()
    if (!question || busy) return

    const id = Date.now()
    setTurns((previous) => [
      ...previous,
      { id, question, promptVersion, power, startedAt: id, events: [], state: 'loading' },
    ])

    try {
      const response = await askQuestionStream(question, promptVersion, power, (event) =>
        updateTurn(id, (turn) => ({ ...turn, events: [...turn.events, { ...event, at: Date.now() }] })),
      )
      updateTurn(id, (turn) => ({ ...turn, state: 'done', response, finishedAt: Date.now() }))
      // An answer arrived, so the backend is up even if the first check gave up.
      if (backend !== 'ready') getHealth().then((result) => (setHealth(result), setBackend('ready')), () => {})
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      updateTurn(id, (turn) => ({ ...turn, state: 'failed', error: message, finishedAt: Date.now() }))
    }
  }

  const form = (
    <QuestionForm
      onAsk={ask}
      busy={busy}
      promptVersion={promptVersion}
      onPromptVersionChange={setPromptVersion}
      power={power}
      onPowerChange={setPower}
      autoFocus
    />
  )

  // Before the first question: the photo across the top fading into the page, question in the middle.
  if (turns.length === 0) {
    return (
      <div className="relative flex min-h-svh flex-col overflow-hidden">
        {intro && <IntroSplash onOpen={reveal} onDone={endIntro} />}
        <HeroPhoto className="h-[78vh]" fadeTo="bottom" />
        <Header health={health} backend={backend} />

        {revealed && (
          <main className="relative z-10 mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center px-5 pt-24 pb-24">
            <p className="animate-rise text-sm text-ink-soft">{greeting()}</p>
            <h1 className="mt-2 text-[32px] leading-[1.1] font-semibold tracking-[-0.035em] text-balance sm:text-[42px]">
              <TypeText text="What would you like to know about the portfolio?" delay={250} speed={22} />
            </h1>
            <p className="mt-4 max-w-md animate-rise leading-relaxed text-ink-soft/80 [animation-delay:900ms]">
              Four accounts
              {health ? `, ${formatDate(health.data_from)} to ${formatDate(health.data_to)}` : ''}. Every answer comes
              with the SQL and the rows behind it.
            </p>

            <div className="mt-8">
              <SuggestionChips onPick={ask} disabled={busy} delay={1000} />
            </div>

            <div className="mt-4 animate-rise [animation-delay:1150ms]">{form}</div>
          </main>
        )}

        <Footer />
      </div>
    )
  }

  // After the first question: the thread, with the question box pinned to the bottom over a strip of the photo.
  return (
    <div className="min-h-svh">
      <Header health={health} backend={backend} onReset={busy ? undefined : () => setTurns([])} solid />
      <ScrollRail />
      <main className="mx-auto max-w-3xl px-5 pt-10 pb-64">
        <div className="space-y-20">
          {turns.map((turn) => (
            <Turn key={turn.id} turn={turn} />
          ))}
        </div>
      </main>

      <div className="pointer-events-none fixed inset-x-0 bottom-0 z-10 h-52 bg-linear-to-t from-canvas via-canvas/90 to-transparent">
        <HeroPhoto className="h-full" fadeTo="top" />
      </div>
      <div className="fixed inset-x-0 bottom-0 z-20 px-5 pb-6">
        <div className="mx-auto max-w-3xl">{form}</div>
      </div>
    </div>
  )
}

/** "Good morning", "Good afternoon" or "Good evening", from the visitor's clock. */
function greeting(): string {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
}

/**
 * The background photo (public/hero-gradient.jpg, "Abstract blend of blue, yellow, and white colors"
 * by Universtock on Unsplash, free under the Unsplash License). A CSS mask fades it into the page.
 */
function HeroPhoto({ className, fadeTo }: { className: string; fadeTo: 'top' | 'bottom' }) {
  const mask =
    fadeTo === 'bottom'
      ? '[mask-image:linear-gradient(to_bottom,black_0%,black_25%,transparent_100%)]'
      : '[mask-image:linear-gradient(to_top,black_0%,transparent_100%)]'
  return (
    <img
      src="/hero-gradient.jpg"
      alt=""
      aria-hidden
      className={`pointer-events-none absolute inset-x-0 ${fadeTo === 'bottom' ? 'top-0' : 'bottom-0'} w-full object-cover ${mask} ${className}`}
    />
  )
}

/** Small print along the bottom, including the photo credit. */
function Footer() {
  return (
    <footer className="relative z-10 flex items-center justify-between px-5 pb-5 text-xs text-faint sm:px-8">
      <span>Numbers come from SQL, never from the model</span>
      <a
        href="https://unsplash.com/photos/abstract-blend-of-blue-yellow-and-white-colors-wyG8S7UQZww"
        target="_blank"
        rel="noreferrer"
        className="hidden transition-colors hover:text-ink sm:inline"
      >
        Photo by Universtock on Unsplash
      </a>
    </footer>
  )
}
