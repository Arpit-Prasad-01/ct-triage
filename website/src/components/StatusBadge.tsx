import type { Status } from '../lib/types'
import { STATUS_LABEL } from '../lib/registry'

const cls: Record<Status, string> = {
  validated: 'border-st-validated/50 bg-st-validated/15 text-st-validated',
  screening: 'border-st-screening/50 bg-st-screening/15 text-st-screening',
  'demo-only': 'border-st-demo/50 bg-st-demo/15 text-st-demo',
  experimental: 'border-st-experimental/50 bg-st-experimental/15 text-st-experimental',
  not_covered: 'border-dashed border-muted bg-transparent text-muted',
}
const glyph: Record<Status, string> = { validated: '✓', screening: '◐', 'demo-only': '▷', experimental: '≈', not_covered: '○' }

export default function StatusBadge({ status, label }: { status: Status; label?: string }) {
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2 py-0.5 text-xs font-semibold ${cls[status]}`}>
      <span aria-hidden="true">{glyph[status]}</span>
      {label ?? STATUS_LABEL[status]}
    </span>
  )
}
