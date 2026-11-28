import { registry, statusCounts, STATUS_ORDER, STATUS_LABEL, compartmentStatus } from '../lib/registry'
import StatusBadge from './StatusBadge'

export default function CoverageCounters() {
  const c = statusCounts()
  const total = registry.findings.length
  const covered = registry.compartments.filter((x) => compartmentStatus(x.id, 'CT') !== 'not_covered' || compartmentStatus(x.id, 'MRI') !== 'not_covered').length
  return (
    <div>
      <p className="max-w-prose text-lg">
        The registry lists <strong>{total}</strong> findings across <strong>{registry.compartments.length}</strong> brain compartments.
        {' '}<strong>{covered}</strong> of those compartments have at least one module on CT or MRI. The rest is marked not covered yet.
      </p>
      <ul className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {STATUS_ORDER.map((s) => (
          <li key={s} className="panel p-3">
            <div className="font-display text-3xl font-semibold tabular-nums">{c[s] ?? 0}</div>
            <div className="mt-1"><StatusBadge status={s} /></div>
            <p className="sr-only">{STATUS_LABEL[s]}</p>
          </li>
        ))}
      </ul>
      <p className="mt-3 max-w-prose text-sm text-muted">
        Status comes straight from the shared registry. Validated means measured on held-out and external data; until a model card with numbers exists, treat every badge as a plan, not a result.
      </p>
    </div>
  )
}
