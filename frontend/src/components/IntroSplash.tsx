import { useEffect, useState } from 'react'

// Timeline, in ms: the logo writes itself (0.2s to 1.1s), holds, then the cover opens like an eye.
const OPEN_AT = 1450
const DONE_AT = OPEN_AT + 1100

interface IntroSplashProps {
  /** Called when the eye starts opening: the page behind starts its own entrance then. */
  onOpen: () => void
  /** Called when the cover is fully gone, to remove it. */
  onDone: () => void
}

/**
 * Loading intro: the Atrean logo writes itself in the middle of a blank page, then the page
 * opens from the middle like an eye (an oval hole in the cover that grows until it fills the screen).
 */
export function IntroSplash({ onOpen, onDone }: IntroSplashProps) {
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const openTimer = setTimeout(() => {
      setOpen(true)
      onOpen()
    }, OPEN_AT)
    const doneTimer = setTimeout(onDone, DONE_AT)
    return () => {
      clearTimeout(openTimer)
      clearTimeout(doneTimer)
    }
  }, [onOpen, onDone])

  return (
    <div className="pointer-events-none fixed inset-0 z-50" aria-hidden>
      <div className="intro-lids absolute inset-0 bg-canvas" data-open={open} />

      <div
        className={`absolute inset-0 grid place-items-center transition-[opacity,filter,transform] duration-500 ease-out-soft ${
          open ? 'scale-105 opacity-0 blur-sm' : ''
        }`}
      >
        <div className="relative">
          <img src="/atrean-logo-white.png" alt="" className="intro-write h-10 w-auto brightness-0 sm:h-12" />
          <span className="intro-caret absolute top-[8%] h-[84%] w-[2px] rounded-full bg-ink" />
        </div>
      </div>
    </div>
  )
}
