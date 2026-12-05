import LazyBrainCanvas from '../components/LazyBrainCanvas'
import { useState } from 'react'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'

const zones = [
  ['Cerebrum', 'Thinking, senses and movement'],
  ['Cerebellum', 'Balance and coordinated movement'],
  ['Brainstem', 'Connection to the spinal cord'],
  ['Medulla', 'Automatic functions such as breathing'],
  ['Vessels', 'Blood supply and drainage'],
  ['Frontal lobe', 'Planning and movement'],
  ['Parietal lobe', 'Touch and spatial sense'],
  ['Temporal lobe', 'Hearing and memory'],
  ['Occipital lobe', 'Vision'],
  ['Ventricles', 'Cerebrospinal fluid spaces'],
  ['Corpus callosum', 'Connects the hemispheres'],
  ['Thalamus', 'Sensory relay'],
  ['Hippocampus', 'Memory formation'],
  ['Pituitary', 'Hormone regulation'],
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
    <ShellSection className="healthy-hero"><div className="wrap"><Reveal><p className="eyebrow"><span className="eyebrow-dot" />ILLUSTRATIVE, NOT MEDICAL ADVICE</p><h1>Give your brain<br /><em>daily care.</em></h1><p className="page-lede">A calm, practical guide to everyday habits that support brain-friendly living. This is educational content, not a diagnosis or treatment plan.</p></Reveal><Reveal delay={0.08}><div className="healthy-3d"><div className="imaging-stage"><LazyBrainCanvas interactive pointCloud={false} selectedRegion={['parenchyma','cerebellum','brainstem','medulla','vessels','frontal','parietal','temporal','occipital','ventricles','midline','thalamus','hippocampus','pituitary_sellar'][active]}/></div><p className="imaging-caption">360° educational model · Approximate region markers · Drag to rotate</p><div className="imaging-tabs">{zones.map((zone,index)=><button key={zone[0]} className="chip" type="button" aria-pressed={active===index} onClick={()=>setActive(index)}>{zone[0]}</button>)}</div><p className="imaging-caption"><strong>{zones[active][0]}</strong> — {zones[active][1]}</p></div></Reveal></div></ShellSection>
    <ShellSection className="healthy-routine"><div className="wrap"><Reveal><div className="healthy-section-heading"><p className="eyebrow"><span className="eyebrow-dot" />EVERYDAY ROUTINE</p><h2>Small signals of<br /><em>good care.</em></h2><p>There is no single perfect routine. Start with one habit, make it realistic, and ask a qualified professional about individual health questions.</p></div></Reveal><div className="habit-grid">{habits.map(([title, copy], index) => <Reveal key={title} delay={index * 0.04}><article className="habit-card"><span className="habit-mark">{String.fromCharCode(65 + index)}</span><h3>{title}</h3><p>{copy}</p></article></Reveal>)}</div></div></ShellSection>
    <ShellSection className="healthy-note"><div className="wrap"><div className="healthy-note-card"><span className="eyebrow">WHEN TO ASK FOR HELP</span><h2>Personal health questions belong with a qualified clinician.</h2><p>This page is a general educational guide. It does not assess symptoms, interpret scans or replace medical advice.</p></div></div></ShellSection>
  </>
}
