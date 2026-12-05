import type { AnalysisResult } from './types'

const mocks = import.meta.glob('../data/mock/*.json', { eager: true, import: 'default' }) as Record<string, unknown>
const byName: Record<string, AnalysisResult> = {}
for (const [p, v] of Object.entries(mocks)) {
  const n = p.split('/').pop()!.replace('.json', '')
  if (n !== 'worklist') byName[n] = v as AnalysisResult
}
export const API_BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? ''
export const MOCK: boolean = (import.meta.env.VITE_MOCK as string | undefined) !== '0' || !API_BASE

export const DEMO_CASES = [
  { key: 'ct_subdural', label: 'Subdural bleed with midline shift', sub: 'CT, critical' },
  { key: 'ct_multi', label: 'Bleed, fracture and hydrocephalus', sub: 'CT, urgent' },
  { key: 'ct_normal', label: 'No positive finding', sub: 'CT, normal' },
  { key: 'mri_tumor', label: 'Meningioma example', sub: 'MRI, review' },
]

export async function runDemo(key: string): Promise<AnalysisResult> {
  if (MOCK) { await new Promise((r) => setTimeout(r, 450)); return byName[key] }
  const r = await fetch(`${API_BASE}/api/v1/demo/${key}`, { method: 'POST', credentials: 'include' })
  return handle(r)
}
export async function analyzeFiles(files: File[]): Promise<AnalysisResult> {
  if (MOCK) throw new Error('Upload needs the local backend. Use a demo case here.')
  const fd = new FormData()
  files.forEach((f) => fd.append('files', f))
  const r = await fetch(`${API_BASE}/api/v1/analyze?modality=auto`, { method: 'POST', body: fd, credentials: 'include' })
  return handle(r)
}
async function handle(r: Response): Promise<AnalysisResult> {
  if (!r.ok) {
    let msg = `Request failed (${r.status})`
    try { const j = await r.json(); msg = j.error?.message ?? msg } catch {}
    throw new Error(msg)
  }
  return r.json()
}
export const pdfUrl = (id: string) => (MOCK ? null : `${API_BASE}/api/v1/cases/${id}/report.pdf`)
