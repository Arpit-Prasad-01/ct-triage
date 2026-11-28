import type { Finding } from '../lib/types'
import StatusBadge from './StatusBadge'
import { useLang } from '../lib/i18n'

export default function FindingCard({ f }: { f: Finding }) {
  const { lang } = useLang()
  const p = f.probability
  const extra = f.details.extra as Record<string, unknown>
  const isEstimate = f.status === 'experimental'
  return (
    <li className={`panel p-4 ${f.positive ? 'border-ink/40' : 'opacity-80'}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold">{lang === 'hi' ? f.name_hi : f.name_en}</h3>
          <p lang={lang === 'hi' ? 'en' : 'hi'} className="text-sm text-muted">{lang === 'hi' ? f.name_en : f.name_hi}</p>
        </div>
        <div className="flex flex-wrap gap-1">
          <StatusBadge status={f.status} />
          {f.demo && <StatusBadge status="demo-only" label="Demo output" />}
        </div>
      </div>
      <div className="mt-3 flex items-center gap-3">
        {p !== null ? (
          <>
            <div className="h-2 flex-1 overflow-hidden rounded-full bg-sunken" role="img" aria-label={`Probability ${(p * 100).toFixed(0)} percent`}>
              <div className={`h-full ${f.positive ? 'bg-ink' : 'bg-muted'}`} style={{ width: `${p * 100}%` }} />
            </div>
            <span className="w-12 text-right text-sm font-semibold tabular-nums">{(p * 100).toFixed(0)}%</span>
          </>
        ) : (
          <span className="text-sm text-muted">{isEstimate ? 'Estimate only - not validated, no score given' : 'No score'}</span>
        )}
        <span className={`rounded px-2 py-0.5 text-xs font-semibold ${f.positive ? 'bg-ink text-bg' : 'bg-sunken text-muted'}`}>
          {f.positive ? 'Flagged' : 'Not flagged'}
        </span>
      </div>
      <dl className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted">
        {f.details.slice_range && <div><dt className="inline">Slices </dt><dd className="inline font-medium text-ink">{f.details.slice_range[0]} to {f.details.slice_range[1]}</dd></div>}
        {f.details.class && <div><dt className="inline">Class </dt><dd className="inline font-medium text-ink capitalize">{f.details.class}</dd></div>}
        {typeof extra?.volume_cm3 === 'number' && <div><dt className="inline">Volume </dt><dd className="inline font-medium text-ink">{extra.volume_cm3 as number} cm³</dd></div>}
        {typeof extra?.shift_mm_estimate === 'number' && <div><dt className="inline">Shift </dt><dd className="inline font-medium text-ink">about {extra.shift_mm_estimate as number} mm (estimate)</dd></div>}
        {f.has_overlay && <div><dd className="inline">Overlay available in the viewer</dd></div>}
      </dl>
    </li>
  )
}
