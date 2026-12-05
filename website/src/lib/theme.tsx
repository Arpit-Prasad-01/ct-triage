import { useState } from 'react'
export function useTheme() {
  const [theme, setT] = useState<'light' | 'dark'>(() => {
    const current = document.documentElement.dataset.theme as 'light' | 'dark' | undefined
    if (current) return current
    try { const saved = localStorage.getItem('theme') as 'light' | 'dark' | null; if (saved) return saved } catch {}
    return 'dark'
  })
  const toggle = () => {
    const n = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = n
    try { localStorage.setItem('theme', n) } catch {}
    setT(n)
  }
  return { theme, toggle }
}
