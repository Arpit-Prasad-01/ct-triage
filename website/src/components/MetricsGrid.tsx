import type { AnalysisResult } from '../lib/types'

function Tile({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="panel p-3">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="font-display text-2xl font-semibold tabular-nums">{value}</dd>
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </div>
  )
}
export default function MetricsGrid({ r }: { r: AnalysisResult }) {
  const m = r.metrics
  const n = r.series.num_slices
  const probs = Object.entries(m.subtype_probabilities ?? {})
  return (
    <section aria-labelledby="metrics-h" className="space-y-4">
      <h2 id="metrics-h" className="text-xl font-semibold">Measurements</h2>
      <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tile label="Slices in series" value={String(n)} />
        {r.modality === 'CT' && <>
          <Tile label="Estimated volume" value={m.estimated_volume_cm3 ? `${m.estimated_volume_cm3} cm³` : 'None'} hint="From mask pixels and spacing" />
          <Tile label="Midline shift flag" value={m.midline_shift_flag ? 'Flagged' : 'Not flagged'} hint={m.midline_shift_mm_estimate != null ? `Estimate: ${m.midline_shift_mm_estimate} mm` : undefined} />
          <Tile label="ASPECTS" value={m.aspects_estimate.score == null ? 'No score' : String(m.aspects_estimate.score)} hint={m.aspects_estimate.label} />
        </>}
        {r.modality === 'MRI' && <Tile label="Predicted class" value={(m.mri_tumor_class ?? 'n/a').replace('_', ' ')} hint="Screening-level, non-emergency" />}
      </dl>
      {m.slice_range && (
        <div className="panel p-4">
          <p className="mb-2 text-sm text-muted">Where the bleed sits in the series (slices {m.slice_range[0]} to {m.slice_range[1]} of {n})</p>
          <div className="flex h-8 gap-px" role="img" aria-label={`Slices ${m.slice_range[0]} to ${m.slice_range[1]} flagged out of ${n}`}>
            {Array.from({ length: n }, (_, i) => i + 1).map((i) => (
              <div key={i} className={`flex-1 rounded-sm ${i >= m.slice_range![0] && i <= m.slice_range![1] ? 'bg-urg-critical' : 'bg-sunken'}`} />
            ))}
          </div>
        </div>
      )}
      {probs.length > 0 && (
        <div className="panel p-4">
          <p className="mb-3 text-sm text-muted">Hemorrhage subtype probabilities</p>
          <ul className="space-y-2">
            {probs.map(([k, v]) => (
              <li key={k} className="grid grid-cols-[8.5rem_1fr_3rem] items-center gap-3 text-sm">
                <span className="capitalize">{k}</span>
                <span className="h-2 overflow-hidden rounded-full bg-sunken"><span className={`block h-full ${v >= 0.5 ? 'bg-ink' : 'bg-muted/60'}`} style={{ width: `${v * 100}%` }} /></span>
                <span className="text-right tabular-nums">{(v * 100).toFixed(0)}%</span>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="text-xs text-muted">Model versions: {Object.entries(r.model_versions).map(([k, v]) => `${k} ${v}`).join(', ')}. Total latency {r.latency_ms.total} ms (demo values).</p>
    </section>
  )
}
