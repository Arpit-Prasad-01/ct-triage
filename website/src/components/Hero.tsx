import { Link } from 'react-router-dom'
import LazyBrainCanvas from './LazyBrainCanvas'
import { useLang } from '../lib/i18n'

export default function Hero() {
  const { t } = useLang()
  return <section className="hero-section orbital-hero" aria-labelledby="hero-title">
    <div className="orbital-backdrop" aria-hidden="true" />
    <div className="wrap orbital-grid">
      <div className="orbital-copy">
        <p className="eyebrow"><span className="eyebrow-dot" />CT-TRIAGE / RESEARCH PROTOTYPE</p>
        <h1 id="hero-title">{t('home.hero.titleFirst')}<br /><em>{t('home.hero.titleSecond')}</em></h1>
        <p className="hero-lede">{t('home.hero.sub')}</p>
        <div className="hero-actions"><Link to="/analyze" className="btn btn-primary">{t('home.hero.cta1')} <span>↗</span></Link><Link to="/explorer" className="btn">{t('home.hero.cta2')} <span>→</span></Link></div>
        <div className="orbital-half-card"><div className="half-brain-art" aria-hidden="true"><i /><i /><i /></div><div><span className="eyebrow">CALL A PROTOTYPE</span><p>{t('home.hero.disclaimer')}</p></div></div>
      </div>
      <div className="orbital-figure-main"><LazyBrainCanvas /></div>
      <div className="orbital-side-note"><div className="quiet-brain-overlay"><LazyBrainCanvas pointCloud={false} /></div><span className="mini-split-brain" aria-hidden="true" /><strong>A quiet interface</strong><small>for serious imaging</small></div>
    </div>
    <div className="orbital-surface"><div className="orbital-surface-copy"><span className="eyebrow">SEE WHAT IT CAN SURFACE FOR YOU</span><h2>Open Analyze</h2><Link to="/analyze" className="text-link">Open the radiology workspace ↗</Link></div><div className="surface-report-visual" aria-label="Illustrative nerves and report visual"><svg viewBox="0 0 260 120" role="img"><path d="M10 78C42 20 59 105 89 47s45 45 71-8 43 35 90-19"/><path d="M20 96h64M116 96h48M184 96h54"/><circle cx="49" cy="48" r="5"/><circle cx="89" cy="47" r="5"/><circle cx="160" cy="39" r="5"/><circle cx="250" cy="20" r="5"/></svg><span>illustrative nerves / report map</span></div></div>
  </section>
}
