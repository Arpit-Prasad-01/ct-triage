export type Status = 'validated' | 'screening' | 'demo-only' | 'experimental' | 'not_covered'
export type Modality = 'CT' | 'MRI'
export interface RegFinding {
  id: string; name_en: string; name_hi: string; modality: Modality; compartment: string; status: Status
  task: string; model_group: string | null; datasets: string[]; tier: string; owner: string | null; notes?: string
  parent?: string; classes?: string[]; class_compartments?: Record<string, string | null>
}
export interface Compartment { id: string; name_en: string; name_hi: string; description_en: string }
export interface Dataset { name: string; size: string; access: string; licence: string; redistribution_ok: boolean; notes?: string }
export interface Registry {
  version: string; project: string; status_legend: Record<string, string>
  compartments: Compartment[]; datasets: Record<string, Dataset>; findings: RegFinding[]
}
export interface Finding {
  id: string; name_en: string; name_hi: string; modality: Modality; compartment: string
  probability: number | null; positive: boolean; status: Status; demo: boolean
  details: { slice_range: [number, number] | null; class: string | null; extra: Record<string, unknown> }
  has_overlay: boolean
}
export type UrgencyLevel = 'CRITICAL' | 'URGENT' | 'REVIEW' | 'NORMAL'
export interface AnalysisResult {
  case_id: string; modality: Modality
  series: { num_slices: number; spacing_mm: (number | null)[]; source: string }
  findings: Finding[]
  metrics: {
    hemorrhage_detected: boolean | null; subtypes: string[]; subtype_probabilities: Record<string, number>
    estimated_volume_cm3: number | null; slice_range: [number, number] | null
    midline_shift_flag: boolean | null; midline_shift_mm_estimate: number | null
    aspects_estimate: { score: number | null; label: string }; mri_tumor_class?: string
  }
  urgency: { level: UrgencyLevel; label_en: string; label_hi: string }
  note: { en: string; hi: string; whatsapp: string; generator: string; schema_valid: boolean }
  model_versions: Record<string, string>
  latency_ms: Record<string, number>
  demo?: boolean; demo_mode: boolean
  disclaimer: { en: string; hi: string }
  created_at: string
}
