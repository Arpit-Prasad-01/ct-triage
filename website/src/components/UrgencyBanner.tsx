import type { AnalysisResult } from '../lib/types'
const styles = {
  CRITICAL: 'bg-urg-critical/15 border-urg-critical text-urg-critical',
  URGENT: 'bg-urg-urgent/15 border-urg-urgent text-urg-urgent',
  REVIEW: 'bg-urg-review/15 border-urg-review text-urg-review',
  NORMAL: 'bg-urg-normal/15 border-urg-normal text-urg-normal',
}
const icon = { CRITICAL: '▲', URGENT: '▲', REVIEW: '◆', NORMAL: '●' }
export default function UrgencyBanner({ urgency }: { urgency: AnalysisResult['urgency'] }) {
  return (
    <div role="status" className={`rounded-lg border-2 p-4 ${styles[urgency.level]}`}>
      <div className="flex items-start gap-3">
        <span aria-hidden="true" className="mt-1 text-xl">{icon[urgency.level]}</span>
        <div>
          <p className="font-display text-xl font-semibold text-ink">{urgency.label_en}</p>
          <p lang="hi" className="text-ink/80">{urgency.label_hi}</p>
          <p className="mt-1 text-xs text-muted">Placeholder urgency rules, not reviewed by a clinician.</p>
        </div>
      </div>
    </div>
  )
}
