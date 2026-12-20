import { useEffect, useState } from 'react'

/** The current time in ms, refreshed 10 times a second while `ticking` is true (for live timers). */
export function useNow(ticking: boolean): number {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!ticking) return
    const timer = setInterval(() => setNow(Date.now()), 100)
    return () => clearInterval(timer)
  }, [ticking])
  return now
}
