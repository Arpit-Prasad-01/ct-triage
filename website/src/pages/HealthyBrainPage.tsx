import { useState } from 'react'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'

const zones = [
  ['Cerebrum', 'Thinking, senses and movement'],
  ['Cerebellum', 'Balance and coordinated movement'],
  ['Brainstem', 'Connection to the spinal cord'],
] as const

const habits = [
  ['Move regularly', 'Choose movement that feels sustainable: walking, stretching, sport or another activity you enjoy.'],
  ['Protect sleep', 'Keep a steady wind-down routine and make rest part of your everyday plan.'],
  ['Keep learning', 'Reading, conversation, music and new skills can keep the mind engaged.'],
  ['Eat and hydrate thoughtfully', 'Follow balanced everyday habits and seek qualified advice for personal needs.'],
  ['Notice changes', 'If something feels concerning or sudden, speak with a qualified clinician rather than relying on this page.'],
]

export default function HealthyBrainPage() {
  const [active, setActive] = useState(0)
  return <>
    <ShellSection className="healthy-hero"><div className="wrap"><Reveal><p className="eyebrow"><span className="eyebrow-dot" />ILLUSTRATIVE, NOT MEDICAL ADVICE</p><h1>Give your brain<br /><em>daily care.</em></h1><p className="page-lede">A calm, practical guide to everyday habits that support brain-friendly living. This is educational content, not a diagnosis or treatment plan.</p></Reveal><Reveal delay={0.08}><div className="healthy-diagram" aria-label="Illustrative brain diagram with selectable parts"><div className="diagram-orbit orbit-one" /><div className="diagram-orbit orbit-two" /><svg viewBox="0 0 620 430" role="img" aria-label="Illustrative blue brain anatomy diagram"><path className="diagram-brain" d="M130 252C74 226 70 151 116 111c22-19 45-27 69-27 16-36 61-55 101-37 26-24 83-19 103 16 40-3 75 26 77 66 38 24 38 83 3 107-3 50-48 80-91 68-27 34-91 31-116 1-46 16-104-4-132-53Z" /><path className="diagram-fold" d="M140 155c38-30 57 17 91-16s51 20 78-13 63 14 88-5M121 206c31-22 55 22 88-6s56 25 88-3 58 17 92-8M175 277c24-21 50 20 76-8s54 22 82-5 45 10 69-7" /><path className="diagram-stem" d="M332 278c-7 39-2 57 27 76" /></svg>{zones.map((zone, index) => <button type="button" key={zone[0]} className={`diagram-pin pin-${index + 1} ${active === index ? 'is-active' : ''}`} onClick={() => setActive(index)}><span className="pin-dot" /><span><strong>{zone[0]}</strong><small>{zone[1]}</small></span><span className="pin-cursor" aria-hidden="true">⌁</span></button>)}</div></Reveal></div></ShellSection>
    <ShellSection className="healthy-routine"><div className="wrap"><Reveal><div className="healthy-section-heading"><p className="eyebrow"><span className="eyebrow-dot" />EVERYDAY ROUTINE</p><h2>Small signals of<br /><em>good care.</em></h2><p>There is no single perfect routine. Start with one habit, make it realistic, and ask a qualified professional about individual health questions.</p></div></Reveal><div className="habit-grid">{habits.map(([title, copy], index) => <Reveal key={title} delay={index * 0.04}><article className="habit-card"><span className="habit-mark">{String.fromCharCode(65 + index)}</span><h3>{title}</h3><p>{copy}</p></article></Reveal>)}</div></div></ShellSection>
    <ShellSection className="healthy-note"><div className="wrap"><div className="healthy-note-card"><span className="eyebrow">WHEN TO ASK FOR HELP</span><h2>Personal health questions belong with a qualified clinician.</h2><p>This page is a general educational guide. It does not assess symptoms, interpret scans or replace medical advice.</p></div></div></ShellSection>
  </>
}
