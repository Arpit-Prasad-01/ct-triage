import { Link } from 'react-router-dom'
import LazyBrainCanvas from './LazyBrainCanvas'
export default function Hero(){
  return <section className="redesign-home-hero" aria-labelledby="hero-title">
    <div className="wrap redesign-hero-grid"><div className="redesign-copy">
      <p className="eyebrow"><span className="eyebrow-dot"/>CT-TRIAGE / RESEARCH PROTOTYPE</p>
      <h1 id="hero-title">See the brain.<br/><em>Read the signal.</em></h1>
      <p className="page-lede">AI-assisted CT and MRI screening research, interactive brain anatomy and a clear report for specialist review.</p>
      <div className="hero-actions"><Link to="/analyze" className="btn btn-primary">Try the demo ↗</Link><Link to="/explorer" className="btn">Explore the brain →</Link></div>
      <p className="redesign-disclosure">Research prototype · Not a medical device · Independent review required</p>
    </div><div className="redesign-brain"><LazyBrainCanvas interactive pointCloud={false}/><p className="imaging-caption">Illustrative 3D brain · Drag to rotate</p></div></div>
    <a className="redesign-scroll" href="#home-capabilities">Discover more ↓</a>
  </section>
}
