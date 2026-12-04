import { Link } from 'react-router-dom'
import { useLang } from '../lib/i18n'
import { ShellSection } from '../components/SiteLayout'

export default function NotFoundPage() {
  const { lang } = useLang()
  const hi = lang === 'hi'
  return <ShellSection className="not-found-page"><div className="wrap"><p className="eyebrow"><span className="eyebrow-dot" />404 / NOT IN REGISTRY</p><h1>{hi ? <>यह page<br /><em>नहीं मिला।</em></> : <>That page is<br /><em>not in the registry.</em></>}</h1><p className="page-lede">{hi ? 'चलो वापस उस जगह जाएँ जहाँ prototype सच में कुछ दिखाता है।' : 'Let’s return to the places where the prototype actually surfaces something.'}</p><div className="hero-actions"><Link to="/" className="btn btn-primary hero-primary">Home ↗</Link><Link to="/explorer" className="btn hero-secondary">Brain Explorer →</Link></div></div></ShellSection>
}
