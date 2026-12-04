import { lazy, Suspense, type ComponentProps } from 'react'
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
