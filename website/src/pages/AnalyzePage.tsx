import { ImagingVisual } from '../components/LazyBrainCanvas'
import { useState } from 'react'
import { DEMO_CASES, MOCK, analyzeFiles, runDemo, API_BASE, pdfUrl } from '../lib/api'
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
  const hi = false
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [slice, setSlice] = useState(0)
  const [scanWindow, setScanWindow] = useState('raw')
  const [zoom, setZoom] = useState(1)
  const [showMask, setShowMask] = useState(false)
  const [maskError, setMaskError] = useState(false)
  const [imageError, setImageError] = useState(false)
  const [saved, setSaved] = useState(false)
  const [history, setHistory] = useState<any[]>([])
  const [historyError, setHistoryError] = useState('')

  async function loadHistory() {
    try {
      setHistoryError('')
      const r = await fetch(`${API_BASE}/api/v1/cases`, {credentials: 'include'})
      if (!r.ok) throw new Error('History unavailable')
      const data = await r.json()
      setHistory(data.cases || [])
    } catch {
      setHistoryError('Could not load case history')
    }
  }

  async function openCase(id: string) {
    await run(async () => {
      const r = await fetch(`${API_BASE}/api/v1/cases/${id}`, {credentials: 'include'})
      if (!r.ok) throw new Error('Case unavailable')
      return r.json()
    }, true)
  }

  async function run(job: () => Promise<AnalysisResult>, stored = false) {
    setBusy(true)
    setError(null)
    try { setResult(await job()); setShowMask(false); setMaskError(false); setSlice(0); setScanWindow('raw'); setZoom(1); setImageError(false); setSaved(stored) } catch (e) { setResult(null); setError(e instanceof Error ? e.message : String(e)) } finally { setBusy(false) }
  }

  return (
    <>
      <ShellSection className="page-hero analyze-hero redesign-page-hero"><div className="wrap redesign-hero-grid"><Reveal><p className="eyebrow"><span className="eyebrow-dot"/>02 / ANALYZE</p><h1>Choose a case.<br/><em>Review CT / MRI.</em></h1><p className="page-lede">Explore a simulated demo or upload a de-identified DICOM series locally. Results are research drafts, not diagnoses.</p><a href="#analysis-workspace" className="btn btn-primary">Continue to analysis ↓</a></Reveal><ImagingVisual initial="network"/></div></ShellSection>
      <ShellSection className="analyze-workspace"><div id="analysis-workspace" className="wrap analyze-wrap">
        {MOCK && <div className="demo-label"><span className="status-pip" />Demo data <span>VITE_MOCK active · illustrative output only</span></div>}
        <Reveal><section className="analyze-block"><div className="block-heading"><div><p className="eyebrow"><span>01</span> DEMO CASES</p><h2>{hi ? 'एक starting point चुनें' : 'Choose a demo case'}</h2></div><span className="block-meta">{DEMO_CASES.length} examples</span></div><div className="demo-grid">{DEMO_CASES.map((c) => <button key={c.key} type="button" disabled={busy} onClick={() => run(() => runDemo(c.key))} className="demo-card"><span className="demo-card-index">{String(DEMO_CASES.indexOf(c) + 1).padStart(2, '0')}</span><strong>{c.label}</strong><small>{c.sub}</small><span aria-hidden="true" className="demo-card-arrow">↗</span></button>)}</div></section></Reveal>
        <Reveal delay={0.08}><section className="analyze-block upload-block"><div className="block-heading"><div><p className="eyebrow"><span>02</span> LOCAL INPUT</p><h2>{hi ? 'DICOM series upload करें' : 'Upload CT / MRI DICOM series'}</h2></div><span className="block-meta">offline-ready</span></div><UploadDropzone disabled={busy || MOCK} onFiles={(files) => run(() => analyzeFiles(files), true)} /></section></Reveal>
        {busy && <div className="analysis-status" role="status"><span className="loader-dot" />{hi ? 'Analysing...' : 'Analysing...'}</div>}
        {error && <div className="analysis-error" role="alert">{error}</div>}
        {result && <Reveal><section className="results-area"><div className="results-heading"><div><p className="eyebrow"><span className="eyebrow-dot" />03 / RESULT</p><h2>{hi ? 'इस output को जाँचें' : 'Inspect this output'}</h2></div><span className="block-meta">{result.modality} · {result.case_id}</span></div>{result.demo_mode && <p className="demo-note">Demo mode output: some findings have no trained model and are illustrative only.</p>}<UrgencyBanner urgency={result.urgency} /><MetricsGrid r={result} /><div className="results-grid">{result.findings.map((f) => <div key={f.id}><FindingCard f={f} />{f.status === 'demo-only' && <p className="demo-only-note">Demo-only · no trained model / illustrative only</p>}</div>)}</div><NoteTabs note={result.note} />
        {!MOCK && saved && (
          <section style={{
            padding: 24, marginTop: 24,
            border: '1px solid #64748b',
            borderRadius: 16
          }}>
            <h2>Interactive Scan Viewer</h2>
            {result.modality === 'CT' &&
              Object.keys(result.model_versions || {}).includes('ct_ich_seg') && (
              <div style={{marginTop:12, padding:12, border:'1px solid #d97706', borderRadius:10}}>
                <button type="button" className="btn"
                  onClick={()=>{setShowMask(v=>!v);setMaskError(false)}}>
                  {showMask ? 'Hide AI Mask' : 'Show Experimental AI Mask'}
                </button>
                <p>Red: experimental predicted hemorrhage region.</p>
                <p>Test Dice: 0.4928. Not validated for diagnosis or volume measurement.</p>
                {maskError && <p>Mask unavailable for this slice.</p>}
              </div>
            )}
            <div style={{display:'flex',flexWrap:'wrap',gap:8,marginTop:12}}>
              {(result.modality === 'CT' ? ['raw','brain','subdural','bone'] : ['raw']).map(w => <button type="button" className="btn" key={w} aria-pressed={scanWindow===w} onClick={()=>{setScanWindow(w);setImageError(false)}}>{w==='raw'?'Original preview':w}</button>)}
              <button type="button" className="btn" onClick={()=>setZoom(z=>Math.min(3,z+0.25))}>Zoom +</button>
              <button type="button" className="btn" onClick={()=>setZoom(z=>Math.max(1,z-0.25))}>Zoom -</button>
              <button type="button" className="btn" onClick={()=>{setZoom(1);setSlice(0);setScanWindow('raw');setImageError(false)}}>Reset</button>
            </div>
            {imageError && <p role="alert">Slice or window unavailable. Select Original preview or upload the DICOM series again.</p>}
            <div style={{overflow:'auto',maxHeight:600}}>
            <div style={{position:'relative',width:`${zoom*100}%`,maxWidth:480*zoom,margin:'20px auto'}}>
            <img
              key={`${result.case_id}-${slice}-${scanWindow}`}
              onError={()=>setImageError(true)}
              onLoad={()=>setImageError(false)}
              src={`${API_BASE}/api/v1/cases/${result.case_id}/slices/${slice}?window=${scanWindow}`}
              alt="Stored scan slice"
              style={{
                display: 'block',
                width: '100%',
                margin: 0,
                background: '#000',
                borderRadius: 12
              }}
            />
            {showMask && !imageError && (
              <img
                key={`mask-${result.case_id}-${slice}`}
                src={`${API_BASE}/api/v1/cases/${result.case_id}/experimental-mask/${slice}`}
                alt="Experimental segmentation mask"
                onError={()=>setMaskError(true)}
                onLoad={()=>setMaskError(false)}
                style={{
                  position:'absolute',
                  inset:0,
                  width:'100%',
                  height:'100%',
                  pointerEvents:'none',
                  display:maskError?'none':'block'
                }}
              />
            )}
            </div>
            </div>
            <p>Slice {slice + 1} / {result.series.num_slices}</p>
            <input
              type="range"
              min={0}
              max={Math.max(0, result.series.num_slices - 1)}
              value={slice}
              onChange={e => setSlice(Number(e.target.value))}
              style={{width: '100%'}}
            />
            <p>Research preview - not a diagnostic viewer.</p>
            <a
              href={pdfUrl(result.case_id) || undefined}
              target="_blank"
              rel="noreferrer"
              style={{
                display: 'inline-block',
                padding: '14px 22px',
                background: '#2563eb',
                color: '#fff',
                borderRadius: 10,
                marginTop: 16,
                textDecoration: 'none'
              }}
            >
              Download Radiology Report (PDF)
            </a>
          </section>
        )}
</section></Reveal>}
        
        {!MOCK && (
          <section style={{
            padding: 24, marginTop: 24,
            border: '1px solid #64748b',
            borderRadius: 16
          }}>
            <h2>Case History</h2>
            <button
              onClick={loadHistory}
              disabled={busy}
              style={{
                padding: '10px 18px',
                background: '#2563eb',
                color: '#fff',
                borderRadius: 8,
                cursor: 'pointer'
              }}
            >
              Load Saved Cases
            </button>
            {historyError && <p>{historyError}</p>}
            {history.map(c => (
              <div key={c.case_id} style={{
                padding: 12, marginTop: 10,
                borderBottom: '1px solid #64748b'
              }}>
                <button
                  disabled={busy}
                  onClick={() => openCase(c.case_id)}
                >
                  Open {c.case_id}
                </button>
                <span> | {c.modality}</span>
              </div>
            ))}
          </section>
        )}
<Disclaimer className="analyze-disclaimer" />
      </div></ShellSection>
    </>
  )
}
