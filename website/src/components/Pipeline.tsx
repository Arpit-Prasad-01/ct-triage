export const steps = [
  { t: 'Upload and anonymise', d: 'DICOM, zip or images. Patient name, ID and birth date are stripped on read.' },
  { t: 'Input guard', d: 'Rejects chest, abdomen, corrupt or oversized files before any model runs.' },
  { t: 'Windowing', d: 'Hounsfield units turned into brain, subdural and bone windows.' },
  { t: 'INT8 ONNX models', d: 'Classification and segmentation on CPU. Missing weights fall back to labelled demo output.' },
  { t: 'Measurements from code', d: 'Volume, slice range, subtype probabilities and midline estimate are computed, never typed by a language model.' },
  { t: 'Urgency rules', d: 'A reviewable policy file turns findings into CRITICAL, URGENT, REVIEW or NORMAL.' },
  { t: 'Note in English and Hindi', d: 'A template or a small local model writes the numbers into words. Invalid output falls back to the template.' },
  { t: 'Viewer, PDF and alert', d: 'Overlays, a referral PDF and a short WhatsApp-style text for the doctor to confirm.' },
]
export default function Pipeline({ compact = false }: { compact?: boolean }) {
  return (
    <ol className={`grid gap-3 ${compact ? 'sm:grid-cols-2 lg:grid-cols-4' : 'md:grid-cols-2'}`}>
      {steps.map((s, i) => (
        <li key={s.t} className="panel relative p-4 pl-14">
          <span aria-hidden="true" className="absolute left-4 top-4 grid h-8 w-8 place-items-center rounded-full bg-accent font-display font-semibold text-accent-ink">{i + 1}</span>
          <h3 className="font-semibold">{s.t}</h3>
          <p className="text-sm text-muted">{s.d}</p>
        </li>
      ))}
    </ol>
  )
}
