import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import Lenis from 'lenis'
import { useEffect, useState, type ReactNode } from 'react'
import { NavLink, Link, Outlet, useLocation } from 'react-router-dom'
import { useLang } from '../lib/i18n'
import { useTheme } from '../lib/theme'
import Disclaimer from './Disclaimer'

const navItems = [
  { to: '/', en: 'Home', hi: 'होम', end: true },
  { to: '/explorer', en: 'Brain Explorer', hi: 'ब्रेन एक्सप्लोरर' },
  { to: '/analyze', en: 'Analyze', hi: 'जाँच करें' },
  { to: '/catalog', en: 'Findings', hi: 'निष्कर्ष सूची' },
  { to: '/how-it-works', en: 'How it works', hi: 'कैसे काम करता है' },
  { to: '/team', en: 'About', hi: 'अबाउट' },
  { to: '/healthy-brain', en: 'Healthy brain', hi: 'स्वस्थ मस्तिष्क' },
]

export default function SiteLayout() {
  const { lang, setLang } = useLang()
  const { theme, toggle } = useTheme()
  const [open, setOpen] = useState(false)
  const location = useLocation()
  const reduced = useReducedMotion()

  useEffect(() => {
    const lenis = new Lenis({ autoRaf: false })
    let frame = 0
    const raf = (time: number) => { lenis.raf(time); frame = requestAnimationFrame(raf) }
    if (!reduced) frame = requestAnimationFrame(raf)
    return () => { cancelAnimationFrame(frame); lenis.destroy() }
  }, [reduced])

  useEffect(() => { setOpen(false); window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' }) }, [location.pathname, reduced])

  return (
    <div className="site-shell min-h-screen overflow-x-hidden">
      <header className="site-nav-wrap">
        <nav className="site-nav wrap" aria-label="Primary navigation">
          <Link to="/" className="brand-mark" aria-label="CT-Triage home">
            <span className="brand-orbit" aria-hidden="true"><span>CT</span></span>
            <span className="brand-copy"><strong>CT-Triage</strong><small>Research interface</small></span>
          </Link>
          <button className="mobile-menu-button" type="button" aria-expanded={open} aria-controls="primary-links" onClick={() => setOpen((value) => !value)}>
            <span className="sr-only">{open ? 'Close menu' : 'Open menu'}</span>
            <span aria-hidden="true" className={`menu-icon ${open ? 'is-open' : ''}`}><i /><i /><i /></span>
          </button>
          <div id="primary-links" className={`nav-links ${open ? 'is-open' : ''}`}>
            <div className="nav-items">
              {navItems.map((item) => (
                <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => `nav-link ${isActive ? 'is-active' : ''}`}>
                  {lang === 'hi' ? item.hi : item.en}
                </NavLink>
              ))}
            </div>
            <div className="nav-actions">
              <Link className="nav-auth-link" to="/login">{lang === 'hi' ? 'लॉग इन' : 'Log in'}</Link>
              <button type="button" className="theme-toggle" onClick={toggle} aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}>{theme === 'dark' ? '☼' : '◐'}</button>
              <button type="button" className="language-toggle" onClick={() => setLang(lang === 'en' ? 'hi' : 'en')} aria-label="Switch language">
                <span className={lang === 'en' ? 'active' : ''}>EN</span><span className="language-divider">/</span><span className={lang === 'hi' ? 'active' : ''}>हिं</span>
              </button>
            </div>
          </div>
        </nav>
      </header>

      <AnimatePresence mode="wait" initial={false}>
        <motion.main key={location.pathname} id="main-content" initial={reduced ? false : { opacity: 0 }} animate={{ opacity: 1 }} exit={reduced ? undefined : { opacity: 0 }} transition={{ duration: reduced ? 0 : 0.28 }}>
          <Outlet />
        </motion.main>
      </AnimatePresence>

      <footer className="site-footer">
        <div className="wrap footer-grid">
          <div>
            <Link to="/" className="brand-mark footer-brand"><span className="brand-orbit" aria-hidden="true"><span>CT</span></span><span className="brand-copy"><strong>CT-Triage</strong><small>Research interface</small></span></Link>
            <p className="footer-note">A second look, not a final word. Built for careful human review.</p>
          </div>
          <div className="footer-links">
            <Link to="/explorer">Brain Explorer</Link><Link to="/catalog">Findings</Link><Link to="/how-it-works">How it works</Link><Link to="/team">Team</Link>
          </div>
        </div>
        <div className="wrap footer-disclaimer"><Disclaimer /></div>
        <div className="wrap footer-bottom"><span>© {new Date().getFullYear()} CT-Triage</span><span>Offline-first research interface</span></div>
      </footer>
    </div>
  )
}

export function PageLoader({ label = 'Loading page' }: { label?: string }) {
  return <div className="page-loader" role="status" aria-live="polite"><span className="loader-dot" />{label}</div>
}

export function ShellSection({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`section-pad ${className}`}>{children}</section>
}
