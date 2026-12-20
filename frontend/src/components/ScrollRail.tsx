import { useEffect, useRef, useState, type PointerEvent } from 'react'

const TICKS = 44

/**
 * A scrollbar made of short horizontal ticks on the right edge. The ticks near the current
 * scroll position grow longer, so the rail looks like a sound wave following you down the page.
 * Click or drag along it to scroll. Hidden when the page doesn't scroll.
 */
export function ScrollRail() {
  const [progress, setProgress] = useState(0) // 0 at the top, 1 at the bottom
  const [scrollable, setScrollable] = useState(false)
  const [active, setActive] = useState(false) // true while scrolling or dragging, for a brief highlight
  const railRef = useRef<HTMLDivElement>(null)
  const dragging = useRef(false)

  useEffect(() => {
    let frame = 0
    let idleTimer = 0

    function measure() {
      const max = document.documentElement.scrollHeight - window.innerHeight
      setScrollable(max > 8)
      setProgress(max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0)
    }
    function onScroll() {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(measure)
      setActive(true)
      clearTimeout(idleTimer)
      idleTimer = window.setTimeout(() => setActive(false), 700)
    }

    measure()
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', measure)
    // The page grows as answers arrive, so re-measure whenever the content changes size.
    const observer = new ResizeObserver(measure)
    observer.observe(document.body)
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', measure)
      observer.disconnect()
      cancelAnimationFrame(frame)
      clearTimeout(idleTimer)
    }
  }, [])

  function scrollToPointer(event: PointerEvent<HTMLDivElement>) {
    const rail = railRef.current
    if (!rail) return
    const box = rail.getBoundingClientRect()
    const fraction = Math.min(1, Math.max(0, (event.clientY - box.top) / box.height))
    const max = document.documentElement.scrollHeight - window.innerHeight
    window.scrollTo({ top: fraction * max, behavior: dragging.current ? 'auto' : 'smooth' })
  }

  if (!scrollable) return null

  return (
    <div
      ref={railRef}
      role="scrollbar"
      aria-orientation="vertical"
      aria-valuenow={Math.round(progress * 100)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label="Page position"
      onPointerDown={(event) => {
        dragging.current = true
        event.currentTarget.setPointerCapture(event.pointerId)
        scrollToPointer(event)
      }}
      onPointerMove={(event) => dragging.current && scrollToPointer(event)}
      onPointerUp={() => (dragging.current = false)}
      className="group fixed top-1/2 right-3 z-30 flex h-[52vh] max-h-[460px] -translate-y-1/2 cursor-pointer touch-none flex-col items-end justify-between py-1 pl-6 sm:right-5"
    >
      {Array.from({ length: TICKS }, (_, index) => {
        // Distance (in ticks) from the current position; nearer ticks are longer and darker.
        const distance = Math.abs(index / (TICKS - 1) - progress) * (TICKS - 1)
        const strength = Math.exp(-(distance * distance) / 14)
        const width = 4 + strength * (active ? 30 : 24)
        return (
          <span
            key={index}
            style={{ width, opacity: 0.22 + strength * 0.78 }}
            className="h-[2px] rounded-full bg-ink transition-[width,opacity] duration-200 ease-out group-hover:opacity-100"
          />
        )
      })}
    </div>
  )
}
