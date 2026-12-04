import { Link } from 'react-router-dom'
import { useLang } from '../lib/i18n'
import { registry } from '../lib/registry'
import Hero from '../components/Hero'
import Pipeline from '../components/Pipeline'
import Reveal from '../components/Reveal'
import AnimatedNumber from '../components/AnimatedNumber'
import Disclaimer from '../components/Disclaimer'
import { ShellSection } from '../components/SiteLayout'

const capabilityCards = [
  { index: '01', en: 'Screening-level signals', hi: 'स्क्रीनिंग-स्तर के संकेत', body: 'Flags patterns across head CT and selected brain MRI modules. It shows where to look next, not what to conclude.', bodyHi: 'सिर के CT और चुने हुए ब्रेन MRI मॉड्यूल में पैटर्न दिखाता है। यह अगला स्थान बताता है, निष्कर्ष नहीं।' },
  { index: '02', en: 'Local by design', hi: 'ऑफ़लाइन डिज़ाइन', body: 'The research pipeline is built to run on the hospital’s own computer, with DICOM anonymisation before analysis.', bodyHi: 'रिसर्च पाइपलाइन अस्पताल के अपने कंप्यूटर पर चलने के लिए बनी है और जाँच से पहले DICOM को अनाम करती है।' },
  { index: '03', en: 'A note a doctor can inspect', hi: 'डॉक्टर के लिए जाँचने योग्य नोट', body: 'Measurements, urgency rules and a draft note stay visible together so a doctor can confirm the scan.', bodyHi: 'माप, urgency rules और नोट का मसौदा साथ दिखते हैं ताकि डॉक्टर स्कैन की पुष्टि कर सकें।' },
]

export default function HomePage() {
  const { lang } = useLang()
  const hi = lang === 'hi'
  return (
    <>
      <Hero />
      <ShellSection className="home-intro-section">
        <div className="wrap">
          <Reveal>
            <div className="section-kicker"><span>02</span><span>{hi ? 'क्या दिखता है' : 'WHAT IT SURFACES'}</span></div>
            <div className="split-heading"><h2>{hi ? <>एक शांत interface<br /><em>गंभीर संकेतों के लिए।</em></> : <>A quieter interface<br /><em>for serious signals.</em></>}</h2><p>{hi ? 'CT-Triage को पढ़ने, जाँचने और रोकने योग्य बनाया गया है। हर badge registry से आता है; हर draft को डॉक्टर को confirm करना है।' : 'CT-Triage is designed to be read, inspected and stopped. Every badge comes from the registry; every draft still needs a doctor to confirm it.'}</p></div>
          </Reveal>
          <div className="capability-grid">
            {capabilityCards.map((card, index) => <Reveal key={card.index} delay={index * 0.08}><article className="feature-card"><span className="feature-index">{card.index}</span><h3>{hi ? card.hi : card.en}</h3><p>{hi ? card.bodyHi : card.body}</p><span className="feature-arrow" aria-hidden="true">↗</span></article></Reveal>)}
          </div>
        </div>
      </ShellSection>

      <ShellSection className="signal-section">
        <div className="wrap">
          <Reveal><div className="signal-panel"><div className="signal-panel-copy"><p className="eyebrow"><span className="eyebrow-dot" />Registry / live counts</p><h2>{hi ? 'जो registry में है,<br /><em>वही यहाँ दिखेगा।</em>' : <>What is in the registry<br /><em>stays visible here.</em></>}</h2><p>{hi ? 'Coverage को compartments और statuses से पढ़ें—validated, screening-level, demo-only, estimate और not covered yet.' : 'Read coverage by compartment and status—validated, screening-level, demo-only, estimate and not covered yet.'}</p><Link to="/catalog" className="text-link">{hi ? 'पूरी findings list देखें' : 'Browse the findings list'} <span aria-hidden="true">↗</span></Link></div><div className="signal-stats"><div><strong><AnimatedNumber value={registry.findings.length} /></strong><span>registry findings</span></div><div><strong><AnimatedNumber value={registry.compartments.length} /></strong><span>brain compartments</span></div><div><strong>1.6–4.7<span className="stat-unit">s</span></strong><span>30-slice CT / laptop CPU</span></div></div></div></Reveal>
        </div>
      </ShellSection>

      <ShellSection className="workflow-section">
        <div className="wrap">
          <Reveal><div className="section-kicker"><span>03</span><span>{hi ? 'कैसे चलता है' : 'HOW IT MOVES'}</span></div><div className="split-heading"><h2>{hi ? <>एक pipeline जिसे<br /><em>खोला जा सकता है।</em></> : <>A pipeline you can<br /><em>open up.</em></>}</h2></div></Reveal>
          <Reveal delay={0.08}><Pipeline compact /></Reveal>
        </div>
      </ShellSection>

      <ShellSection className="honesty-section">
        <div className="wrap">
          <Reveal><div className="honesty-layout"><div><div className="section-kicker"><span>04</span><span>{hi ? 'ईमानदार सीमाएँ' : 'HONEST LIMITS'}</span></div><h2>{hi ? <>Prototype को<br /><em>prototype ही कहें।</em></> : <>Call a prototype<br /><em>a prototype.</em></>}</h2></div><div className="honesty-copy"><p>{hi ? 'यह medical device नहीं है। ICH classifier का external CQ500 AUC 0.882 रहा—टीम के 0.90 target से नीचे। Segmentation demo-only है: Dice 0.493, 0.70 target से नीचे।' : 'This is not a medical device. The ICH classifier reached AUC 0.882 on the external CQ500 set—below the team’s 0.90 target. Segmentation is demo-only: Dice 0.493, below the 0.70 target.'}</p><Link to="/how-it-works" className="text-link">{hi ? 'सीमाएँ और privacy पढ़ें' : 'Read limitations and privacy'} <span aria-hidden="true">↗</span></Link></div></div></Reveal>
          <Disclaimer className="home-disclaimer" />
        </div>
      </ShellSection>

      <section className="home-cta"><div className="wrap home-cta-inner"><p className="eyebrow"><span className="eyebrow-dot" />CT-TRIAGE / NEXT VIEW</p><h2>{hi ? <>देखें कि यह<br /><em>क्या पकड़ सकता है।</em></> : <>See what it can<br /><em>surface for you.</em></>}</h2><div className="hero-actions"><Link to="/analyze" className="btn btn-primary hero-primary">{hi ? 'Analyze खोलें' : 'Open Analyze'} <span aria-hidden="true">↗</span></Link><Link to="/explorer" className="btn hero-secondary">{hi ? 'Brain Explorer' : 'Brain Explorer'} <span aria-hidden="true">→</span></Link></div></div></section>
    </>
  )
}
