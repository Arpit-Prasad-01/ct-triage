import { lazy, Suspense, useState, type ComponentProps } from 'react'
import type BrainCanvas from './BrainCanvas'

type BrainCanvasProps = ComponentProps<typeof BrainCanvas>
const BrainCanvasView = lazy(() => import('./BrainCanvas'))

export default function LazyBrainCanvas(props: BrainCanvasProps) {
  return (
    <Suspense fallback={<div className="brain-fallback" aria-label="Loading interactive brain visual" role="img" />}>
      <BrainCanvasView {...props} />
    </Suspense>
  )
}

export function ImagingVisual({initial='ct'}:{initial?:'ct'|'mri'|'network'|'brain'}) {
  const [mode,setMode]=useState(initial)
  const modes=['ct','mri','network','brain'] as const
  return <div className="imaging-visual">
    <div className="imaging-tabs" aria-label="Illustrative view">{modes.map(m=><button key={m} type="button" aria-pressed={mode===m} className="chip" onClick={()=>setMode(m)}>{m==='ct'?'CT':m==='mri'?'MRI':m==='network'?'Nerves & brainstem':'Brain'}</button>)}</div>
    <div className="imaging-stage"><LazyBrainCanvas interactive pointCloud={false} variant={mode}/></div>
    <p className="imaging-caption">{mode==='network'?'Schematic nerves, vessels and medulla / brainstem':mode==='brain'?'Illustrative brain anatomy':`Schematic ${mode.toUpperCase()} imaging planes`} · Drag to rotate · Not a patient reconstruction</p>
  </div>
}
