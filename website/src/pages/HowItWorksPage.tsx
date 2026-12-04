import { useState } from 'react'
import { useLang } from '../lib/i18n'
import Pipeline from '../components/Pipeline'
import Disclaimer from '../components/Disclaimer'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'

function CtGantryVisual({ slice, onSliceChange }: { slice: number; onSliceChange: (value: number) => void }) {
  return <div className="ct-story-visual">
    <div className="ct-story-label">Illustrative, not patient data</div>
    <svg className="ct-gantry-svg" viewBox="0 0 520 300" role="img" aria-label="Illustrative CT gantry and slice viewer">
      <defs>
        <linearGradient id="gantryShell" x1="0" x2="1"><stop offset="0" stopColor="currentColor" stopOpacity=".18" /><stop offset=".5" stopColor="currentColor" stopOpacity=".7" /><stop offset="1" stopColor="currentColor" stopOpacity=".18" /></linearGradient>
        <radialGradient id="gantryBore"><stop offset="0" stopColor="currentColor" stopOpacity=".05" /><stop offset=".68" stopColor="currentColor" stopOpacity=".14" /><stop offset="1" stopColor="currentColor" stopOpacity=".7" /></radialGradient>
      </defs>
      <path d="M64 244V93c0-39 31-70 70-70h252c39 0 70 31 70 70v151" fill="none" stroke="currentColor" strokeWidth="14" strokeLinecap="round" opacity=".85" />
      <path d="M81 240V98c0-30 24-54 54-54h250c30 0 54 24 54 54v142" fill="url(#gantryShell)" stroke="currentColor" strokeWidth="2" opacity=".7" />
      <ellipse cx="260" cy="139" rx="111" ry="103" fill="url(#gantryBore)" stroke="currentColor" strokeWidth="4" />
      <ellipse cx="260" cy="139" rx="70" ry="65" fill="none" stroke="currentColor" strokeWidth="2" strokeDasharray="5 9" opacity=".8" />
      <rect x="124" y="228" width="272" height="18" rx="9" fill="currentColor" opacity=".25" />
      <path d="M118 246h284" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
      <circle cx="260" cy="139" r="24" fill="none" stroke="currentColor" strokeWidth="2" opacity=".8" />
      <path d="M260 105v68M226 139h68" stroke="currentColor" strokeWidth="1" opacity=".45" />
      <text x="260" y="287" textAnchor="middle" fill="currentColor" fontSize="12" letterSpacing="3">SLICE {slice}</text>
    </svg>
    <div className="slice-control">
      <label htmlFor="slice-range">Slice {slice}</label>
      <input id="slice-range" type="range" min="1" max="30" value={slice} onChange={(event) => onSliceChange(Number(event.target.value))} aria-label="CT slice number" />
    </div>
  </div>
}

export default function HowItWorksPage() {
  const { lang } = useLang()
  const hi = lang === 'hi'
  const [slice, setSlice] = useState(15)
  return (
    <>
      <ShellSection className="page-hero how-hero"><div className="wrap"><Reveal><p className="eyebrow"><span className="eyebrow-dot" />05 / HOW IT WORKS</p><h1>{hi ? <>एक flow जो<br /><em>छिपता नहीं है।</em></> : <>A flow that<br /><em>doesn’t hide.</em></>}</h1><p className="page-lede">{hi ? 'हर step offline pipeline में inspectable है—input guard से urgency rules और draft note तक।' : 'Every step stays inspectable in the offline pipeline—from input guard to urgency rules and draft note.'}</p></Reveal></div></ShellSection>
      <ShellSection className="how-section"><div className="wrap"><Reveal><div className="section-kicker"><span>01</span><span>PIPELINE</span></div><div className="split-heading"><h2>{hi ? <>Upload से<br /><em>doctor review तक।</em></> : <>From upload to<br /><em>doctor review.</em></>}</h2><p>{hi ? 'कोई black-box promise नहीं—repository में जो steps हैं, वही यहाँ दिखते हैं।' : 'No black-box promise—the steps shown here are the ones in the repository pipeline.'}</p></div></Reveal><Reveal className="pipeline-reveal" delay={0.08}><Pipeline /></Reveal><Reveal delay={0.12}><CtGantryVisual slice={slice} onSliceChange={setSlice} /></Reveal></div></ShellSection>
      <ShellSection className="privacy-section"><div className="wrap"><div className="privacy-grid"><Reveal><article className="info-card"><span className="info-card-number">01</span><h2>{hi ? 'Offline by intent' : 'Offline by intent'}</h2><p>{hi ? 'Research pipeline hospital के अपने computer पर चलने के लिए है। DICOM को read करने से पहले patient name, ID और birth date strip किए जाते हैं।' : 'The research pipeline is designed to run on the hospital’s own computer. Patient name, ID and birth date are stripped on read.'}</p></article></Reveal><Reveal delay={0.08}><article className="info-card"><span className="info-card-number">02</span><h2>{hi ? 'Limitations visible' : 'Limitations stay visible'}</h2><p>{hi ? 'ICH classifier का external CQ500 AUC 0.882 है, 0.90 target से नीचे। Segmentation demo-only है: Dice 0.493, 0.70 target से नीचे।' : 'The ICH classifier reached AUC 0.882 on external CQ500, below the 0.90 target. Segmentation is demo-only: Dice 0.493, below the 0.70 target.'}</p></article></Reveal><Reveal delay={0.16}><article className="info-card"><span className="info-card-number">03</span><h2>{hi ? 'Doctor remains in the loop' : 'Doctor remains in the loop'}</h2><p>{hi ? 'Urgency, measurements और note सिर्फ decision support हैं। Treating physician को scan पर हर finding confirm करनी है।' : 'Urgency, measurements and the note are decision support only. The treating physician must confirm every finding on the scan.'}</p></article></Reveal></div><Disclaimer className="how-disclaimer" /></div></ShellSection>
    </>
  )
}
