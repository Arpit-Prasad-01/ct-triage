import reg from '../data/findings_registry.json'
import disclaimerJson from '../data/disclaimer.json'
import type { Registry, Status, Modality, RegFinding } from './types'

export const registry = reg as unknown as Registry
export const disclaimer = disclaimerJson as { en: string; hi: string }

export const STATUS_ORDER: Status[] = ['validated', 'screening', 'experimental', 'demo-only', 'not_covered']
export const STATUS_LABEL: Record<Status, string> = {
  validated: 'Validated', screening: 'Screening-level', 'demo-only': 'Demo-only', experimental: 'Experimental estimate', not_covered: 'Not covered yet',
}
export const STATUS_SHORT: Record<Status, string> = {
  validated: 'Validated', screening: 'Screening', 'demo-only': 'Demo-only', experimental: 'Estimate', not_covered: 'Not covered',
}

/** Findings of a registry that belong to a compartment for a modality (MRI tumour classes expand to their compartment). */
export function findingsFor(compartment: string, modality: Modality): RegFinding[] {
  return registry.findings.filter((f) => {
    if (f.modality !== modality) return false
    if (f.class_compartments) return Object.values(f.class_compartments).includes(compartment)
    return f.compartment === compartment
  })
}
export function compartmentStatus(compartment: string, modality: Modality): Status {
  const fs = findingsFor(compartment, modality).filter((f) => f.status !== 'not_covered')
  for (const s of STATUS_ORDER) if (fs.some((f) => f.status === s)) return s
  return 'not_covered'
}
export function statusCounts() {
  const c: Record<string, number> = {}
  for (const f of registry.findings) c[f.status] = (c[f.status] ?? 0) + 1
  return c
}
