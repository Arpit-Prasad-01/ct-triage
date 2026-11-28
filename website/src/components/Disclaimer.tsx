import { disclaimer } from '../lib/registry'
export default function Disclaimer({ className = '' }: { className?: string }) {
  return (
    <aside className={`panel border-l-4 border-l-accent p-4 text-sm ${className}`} aria-label="Disclaimer">
      <p>{disclaimer.en}</p>
      <p lang="hi" className="mt-2 text-muted">{disclaimer.hi}</p>
    </aside>
  )
}
