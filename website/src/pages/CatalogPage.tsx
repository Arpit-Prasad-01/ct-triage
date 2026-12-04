import { useMemo, useState } from 'react'
import { useLang } from '../lib/i18n'
import { registry, STATUS_LABEL, STATUS_ORDER } from '../lib/registry'
import type { Modality, Status } from '../lib/types'
import StatusBadge from '../components/StatusBadge'
import Reveal from '../components/Reveal'
import { ShellSection } from '../components/SiteLayout'

type ModalityFilter = 'all' | Modality
type StatusFilter = 'all' | Status

export default function CatalogPage() {
  const { lang } = useLang()
  const hi = lang === 'hi'
  const [modality, setModality] = useState<ModalityFilter>('all')
  const [status, setStatus] = useState<StatusFilter>('all')
  const findings = useMemo(() => registry.findings.filter((finding) => (modality === 'all' || finding.modality === modality) && (status === 'all' || finding.status === status)), [modality, status])
  return (
    <>
      <ShellSection className="page-hero catalog-hero"><div className="wrap"><Reveal><p className="eyebrow"><span className="eyebrow-dot" />04 / FINDINGS CATALOG</p><h1>{hi ? <>हर finding,<br /><em>एक साफ़ status के साथ।</em></> : <>Every finding,<br /><em>with a clear status.</em></>}</h1><p className="page-lede">{hi ? 'Registry में मौजूद names, modalities, tasks और honest labels को एक जगह देखें।' : 'See every name, modality, task and honest label in the registry, in one place.'}</p></Reveal></div></ShellSection>
      <ShellSection className="catalog-section"><div className="wrap"><Reveal><div className="catalog-toolbar"><div><p className="eyebrow"><span>FILTERS</span><span className="block-meta">{findings.length} / {registry.findings.length}</span></p><div className="filter-row" aria-label="Filter by modality">{(['all', 'CT', 'MRI'] as ModalityFilter[]).map((value) => <button key={value} type="button" className="filter-chip" aria-pressed={modality === value} onClick={() => setModality(value)}>{value === 'all' ? 'All modalities' : value}</button>)}</div></div><div className="filter-row status-filter" aria-label="Filter by status">{(['all', ...STATUS_ORDER] as StatusFilter[]).map((value) => <button key={value} type="button" className="filter-chip" aria-pressed={status === value} onClick={() => setStatus(value)}>{value === 'all' ? 'All statuses' : STATUS_LABEL[value]}</button>)}</div></div></Reveal><div className="catalog-grid">{findings.map((finding, index) => <Reveal key={finding.id} delay={(index % 4) * 0.035}><article className="catalog-card"><div className="catalog-card-top"><span className="catalog-modality">{finding.modality} / {finding.task}</span><StatusBadge status={finding.status} /></div><h2>{hi ? finding.name_hi : finding.name_en}</h2><p className="catalog-compartment">{finding.compartment.replace('_', ' ')} · {finding.model_group ?? 'No model group'}</p><p className="catalog-note">{finding.notes ?? 'No additional note in the registry.'}</p>{finding.status === 'demo-only' && <p className="demo-only-note">Demo-only · no trained model / illustrative only</p>}<div className="catalog-card-bottom"><span>{finding.datasets.length} dataset{finding.datasets.length === 1 ? '' : 's'}</span><span>{finding.tier} tier</span></div></article></Reveal>)}</div>{findings.length === 0 && <div className="empty-state large-empty">No registry findings match these filters.</div>}</div></ShellSection>
    </>
  )
}
