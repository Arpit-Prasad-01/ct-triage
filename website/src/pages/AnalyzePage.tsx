import { useState } from 'react'
import { DEMO_CASES, MOCK, analyzeFiles, runDemo } from '../lib/api'
import type { AnalysisResult } from '../lib/types'
import FindingCard from '../components/FindingCard'
import MetricsGrid from '../components/MetricsGrid'
import NoteTabs from '../components/NoteTabs'
import UploadDropzone from '../components/UploadDropzone'
import UrgencyBanner from '../components/UrgencyBanner'
import Disclaimer from '../components/Disclaimer'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'
import { useLang } from '../lib/i18n'

export default function AnalyzePage() {
  const { lang } = useLang()
  const hi = lang === 'hi'
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run(job: () => Promise<AnalysisResult>) {
    setBusy(true)
    setError(null)
    try { setResult(await job()) } catch (e) { setResult(null); setError(e instanceof Error ? e.message : String(e)) } finally { setBusy(false) }
  }

  return (
    <>
      <ShellSection className="page-hero analyze-hero"><div className="wrap"><Reveal><p className="eyebrow"><span className="eyebrow-dot" />02 / ANALYZE</p><h1>{hi ? <>एक case चुनें,<br /><em>फिर scan को पढ़ें।</em></> : <>Choose a case.<br /><em>Read the signal.</em></>}</h1><p className="page-lede">{hi ? 'Demo data से flow देखें या anonymised DICOM series upload करें। हर output doctor-confirmed draft है।' : 'Run a demo case or upload an anonymised DICOM series. Every output is a draft for a doctor to confirm.'}</p></Reveal></div></ShellSection>
      <ShellSection className="analyze-workspace"><div className="wrap analyze-wrap">
        {MOCK && <div className="demo-label"><span className="status-pip" />Demo data <span>VITE_MOCK active · illustrative output only</span></div>}
        <Reveal><section className="analyze-block"><div className="block-heading"><div><p className="eyebrow"><span>01</span> DEMO CASES</p><h2>{hi ? 'एक starting point चुनें' : 'Choose a starting point'}</h2></div><span className="block-meta">{DEMO_CASES.length} examples</span></div><div className="demo-grid">{DEMO_CASES.map((c) => <button key={c.key} type="button" disabled={busy} onClick={() => run(() => runDemo(c.key))} className="demo-card"><span className="demo-card-index">{String(DEMO_CASES.indexOf(c) + 1).padStart(2, '0')}</span><strong>{c.label}</strong><small>{c.sub}</small><span aria-hidden="true" className="demo-card-arrow">↗</span></button>)}</div></section></Reveal>
        <Reveal delay={0.08}><section className="analyze-block upload-block"><div className="block-heading"><div><p className="eyebrow"><span>02</span> LOCAL INPUT</p><h2>{hi ? 'DICOM series upload करें' : 'Upload a DICOM series'}</h2></div><span className="block-meta">offline-ready</span></div><UploadDropzone disabled={busy} onFiles={(files) => run(() => analyzeFiles(files))} /></section></Reveal>
        {busy && <div className="analysis-status" role="status"><span className="loader-dot" />{hi ? 'Analysing...' : 'Analysing...'}</div>}
        {error && <div className="analysis-error" role="alert">{error}</div>}
        {result && <Reveal><section className="results-area"><div className="results-heading"><div><p className="eyebrow"><span className="eyebrow-dot" />03 / RESULT</p><h2>{hi ? 'इस output को जाँचें' : 'Inspect this output'}</h2></div><span className="block-meta">{result.modality} · {result.case_id}</span></div>{result.demo_mode && <p className="demo-note">Demo mode output: some findings have no trained model and are illustrative only.</p>}<UrgencyBanner urgency={result.urgency} /><MetricsGrid r={result} /><div className="results-grid">{result.findings.map((f) => <div key={f.id}><FindingCard f={f} />{f.status === 'demo-only' && <p className="demo-only-note">Demo-only · no trained model / illustrative only</p>}</div>)}</div><NoteTabs note={result.note} /></section></Reveal>}
        <Disclaimer className="analyze-disclaimer" />
      </div></ShellSection>
    </>
  )
}
