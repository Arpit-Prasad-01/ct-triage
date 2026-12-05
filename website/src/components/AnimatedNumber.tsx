import { useEffect, useRef, useState } from 'react'
import { useInView } from 'framer-motion'

export default function AnimatedNumber({ value, suffix = '' }: { value: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true })
  const [shown, setShown] = useState(0)
  const [started, setStarted] = useState(false)
  useEffect(() => {
    if (inView) setStarted(true)
    if (typeof IntersectionObserver === 'undefined') setStarted(true)
    const fallback = window.setTimeout(() => setStarted(true), 1400)
    return () => window.clearTimeout(fallback)
  }, [inView])
  useEffect(() => {
    if (!started) return
    const animationStart = performance.now()
    const duration = 650
    let frame = 0
    const tick = (now: number) => {
      const progress = Math.min((now - animationStart) / duration, 1)
      setShown(Math.round(value * (1 - Math.pow(1 - progress, 3))))
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [started, value])
  return <span ref={ref} className="tabular-nums">{shown}{suffix}</span>
}
