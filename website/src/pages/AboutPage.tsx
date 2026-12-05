import { useLang } from '../lib/i18n'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'

export default function AboutPage() {
  const { lang } = useLang()
  const hi = lang === 'hi'
  return (
    <>
      <ShellSection className="page-hero team-hero"><div className="wrap"><Reveal><p className="eyebrow"><span className="eyebrow-dot" />06 / ABOUT / TEAM</p><h1>{hi ? <>एक student project,<br /><em>साफ़ research language में।</em></> : <>A student project,<br /><em>in clear research language.</em></>}</h1><p className="page-lede">{hi ? 'Team Tensor, GLA University का CT-Triage public-facing research prototype है।' : 'CT-Triage is Team Tensor at GLA University’s public-facing research prototype.'}</p></Reveal></div></ShellSection>
      <ShellSection className="team-section"><div className="wrap"><div className="team-intro"><Reveal><div className="section-kicker"><span>01</span><span>WHY IT EXISTS</span></div><h2>{hi ? 'सवाल बड़ा है।<br /><em>भाषा साफ़ रखनी है।</em>' : <>The question is large.<br /><em>Keep the language clear.</em></>}</h2></Reveal><Reveal delay={0.08}><div className="team-copy"><p>{hi ? 'CT-Triage head CT और brain MRI को screening-level decision support की तरह पढ़ने का research prototype है। इसका public website panel review के लिए बना है: capability और सीमा, दोनों एक ही surface पर।' : 'CT-Triage is a research prototype for screening-level decision support across head CT and brain MRI. This public website is built for panel review: capability and limitation on the same surface.'}</p><p>GLA University<br />Team Tensor</p></div></Reveal></div><Reveal delay={0.12}><div className="placeholder-panel"><div><p className="eyebrow"><span className="eyebrow-dot" />TEAM DIRECTORY</p><h2>{hi ? 'नाम बाद में भरे जाएँगे।' : 'Meet Team Tensor-125'}</h2><p>{hi ? 'Real list आने तक placeholders जानबूझकर visible रखे गए हैं।' : 'B.Tech CSE (AI & ML) | GLA University | Mini Project PS20'}</p></div>
<div className="placeholder-rows">
  <div><strong>Arpit Prasad Sharma</strong><span>Team Member</span></div>
  <div><strong>Eklavya Singh</strong><span>Team Member</span></div>
  <div><strong>Ashwin Sharma</strong><span>Team Member</span></div>
  <div><strong>Daksh Gautam</strong><span>Team Member</span></div>
</div></div></Reveal></div></ShellSection>
    </>
  )
}
