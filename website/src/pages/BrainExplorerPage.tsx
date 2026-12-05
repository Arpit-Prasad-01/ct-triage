import { useMemo, useState } from 'react'
import LazyBrainCanvas, { ImagingVisual } from '../components/LazyBrainCanvas'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'

type BrainPart = {
  id: string
  name: string
  what: string
  where: string
}

const parts: BrainPart[] = [
  { id: 'parenchyma', name: 'Cerebrum / left and right hemispheres', what: 'largest part of the brain, handles thinking, senses and movement; the two halves are joined by the corpus callosum.', where: 'The two large upper halves.' },
  { id: 'frontal', name: 'Frontal lobe', what: 'planning, decisions, speech and voluntary movement.', where: 'At the front of each hemisphere.' },
  { id: 'parietal', name: 'Parietal lobe', what: 'touch, body position and spatial sense.', where: 'Behind the frontal lobe.' },
  { id: 'temporal', name: 'Temporal lobe', what: 'hearing, language and memory.', where: 'Along the sides of the brain.' },
  { id: 'occipital', name: 'Occipital lobe', what: 'vision.', where: 'At the back of the brain.' },
  { id: 'cerebellum', name: 'Cerebellum', what: 'balance and smooth, coordinated movement.', where: 'At the lower back of the brain.' },
  { id: 'brainstem', name: 'Brainstem', what: 'connects brain to spinal cord; basic functions such as breathing and alertness.', where: 'At the base of the brain.' },
  { id: 'medulla', name: 'Medulla oblongata', what: 'part of the brainstem involved in automatic functions such as breathing.', where: 'Lower brainstem.' },
  { id: 'vessels', name: 'Brain blood vessels', what: 'carry blood to and from brain tissue.', where: 'Throughout and around the brain.' },
  { id: 'ventricles', name: 'Ventricles', what: 'fluid-filled spaces that hold cerebrospinal fluid (CSF).', where: 'Inside the brain.' },
  { id: 'midline', name: 'Corpus callosum', what: 'a band of fibres connecting the two hemispheres.', where: 'Between the hemispheres.' },
  { id: 'thalamus', name: 'Thalamus', what: 'relay station for sensory signals.', where: 'Deep inside the brain.' },
  { id: 'hippocampus', name: 'Hippocampus', what: 'involved in forming new memories.', where: 'Deep inside each temporal lobe.' },
  { id: 'pituitary_sellar', name: 'Pituitary', what: 'small gland at the base of the brain that releases hormones.', where: 'Below the brain.' },
  { id: 'skull', name: 'Skull', what: 'bony vault that protects the brain.', where: 'Around the brain.' },
]

const letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')

export default function BrainExplorerPage() {
  const [selected, setSelected] = useState(0)
  const part = parts[selected]
  const glossary = useMemo(() => [...parts].sort((a, b) => a.name.localeCompare(b.name)), [])
  const glossaryGroups = useMemo(() => glossary.reduce<Record<string, BrainPart[]>>((groups, item) => {
    const letter = item.name[0].toUpperCase()
    groups[letter] = groups[letter] ?? []
    groups[letter].push(item)
    return groups
  }, {}), [glossary])

  const selectPart = (index: number) => setSelected(index)

  return <>
    <ShellSection className="page-hero explorer-hero redesign-page-hero">
      <div className="wrap redesign-hero-grid">
        <Reveal>
          <p className="eyebrow explorer-education-label"><span className="eyebrow-dot" />Educational, not diagnostic.</p>
          <h1>Explore the<br /><em>living structure.</em></h1>
          <p className="page-lede">An educational view of brain parts. Text is for learning, not clinical interpretation.</p>
        </Reveal><ImagingVisual initial="ct"/>
      </div>
    </ShellSection>

    <ShellSection className="explorer-section explorer-educational">
      <div className="wrap">
        <Reveal>
          <div className="explorer-model-card">
            <div className="explorer-model-label"><span>ILLUSTRATIVE 3D MODEL</span><span>DRAG TO ROTATE</span></div>
            <LazyBrainCanvas interactive pointCloud={false} selectedRegion={part.id} />
            <p className="model-disclosure">Illustrative model, parts are approximate</p>
          </div>
        </Reveal>

        <Reveal delay={0.08}>
          <div className="explorer-table-heading">
            <div><p className="eyebrow"><span className="eyebrow-dot" />BRAIN PARTS</p><h2>Read the structure<br /><em>by place.</em></h2></div>
            <p>Choose a row to highlight an approximate position on the 3D model.</p>
          </div>
          <div id="brain-parts" className="brain-parts-table" role="table" aria-label="Brain parts and educational descriptions">
            <div className="brain-part-row brain-part-header" role="row"><span role="columnheader">Name</span><span role="columnheader">What it does</span><span role="columnheader">Where it is</span></div>
            {parts.map((item, index) => <button
              key={item.id}
              type="button"
              role="row"
              aria-pressed={index === selected}
              className={index === selected ? 'brain-part-row is-selected' : 'brain-part-row'}
              onClick={() => selectPart(index)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault()
                  selectPart(index)
                }
              }}
            >
              <span role="cell" className="brain-part-name">{item.name}</span>
              <span role="cell">{item.what}</span>
              <span role="cell">{item.where}</span>
            </button>)}
          </div>
        </Reveal>

        <Reveal delay={0.12}>
          <div className="explorer-view-grid">
            <article className="explorer-skull-view">
              <div className="explorer-card-kicker"><span>SKULL VIEW</span><span>ILLUSTRATIVE</span></div>
              <div className="skull-mini-canvas"><LazyBrainCanvas pointCloud={false} modelUrl="/models/skull.glb" failureMessage="Skull view unavailable" failureDetail="" /></div>
              <h3>A protective outer view</h3>
              <p>Explore the bony vault as an educational model, not patient data.</p>
            </article>
            <article className="explorer-study-card">
              <div className="explorer-card-kicker"><span>STUDY MODES</span><span>APPROXIMATE</span></div>
              <div className="skull-mini-canvas"><LazyBrainCanvas interactive pointCloud={false} variant="network"/></div>
              <h3>Brainstem and nerve pathways</h3>
              <p>Schematic pathways for education; not a segmented anatomical model.</p>
            </article>
          </div>
        </Reveal>

        <Reveal delay={0.16}>
          <section className="explorer-glossary" aria-labelledby="glossary-title">
            <div className="glossary-heading"><div><p className="eyebrow"><span className="eyebrow-dot" />A TO Z</p><h2 id="glossary-title">A small <em>glossary.</em></h2></div><p>Jump by letter, then scan the terms alphabetically.</p></div>
            <nav className="glossary-letters" aria-label="Glossary letters">
              {letters.map((letter) => glossaryGroups[letter] ? <a key={letter} href={`#glossary-${letter}`}>{letter}</a> : <span key={letter} aria-disabled="true">{letter}</span>)}
            </nav>
            <div className="glossary-grid">
              {Object.entries(glossaryGroups).map(([letter, items]) => <div key={letter} className="glossary-group" id={`glossary-${letter}`}>
                <span className="glossary-letter" aria-hidden="true">{letter}</span>
                <div>{items.map((item) => <a key={item.id} href="#brain-parts" onClick={() => selectPart(parts.findIndex((partItem) => partItem.id === item.id))}>{item.name}</a>)}</div>
              </div>)}
            </div>
          </section>
        </Reveal>
      </div>
    </ShellSection>
  </>
}
