import { useState } from 'react'
export function useTheme() {
  const [theme, setT] = useState<'light' | 'dark'>(() => (document.documentElement.dataset.theme as 'light' | 'dark') || 'light')
  const toggle = () => {
    const n = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = n
    try { localStorage.setItem('theme', n) } catch {}
    setT(n)
  }
  return { theme, toggle }
}
