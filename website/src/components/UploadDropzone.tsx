import { useRef, useState } from 'react'
export default function UploadDropzone({ disabled, onFiles, note }: { disabled?: boolean; onFiles: (f: File[]) => void; note?: string }) {
  const ref = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)
  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); onFiles(Array.from(e.dataTransfer.files)) }}
      className={`rounded-lg border-2 border-dashed p-6 text-center ${over ? 'border-accent bg-accent/10' : 'border-line bg-surface'}`}
    >
      <p className="font-medium">Drop a DICOM series, a .zip, or PNG/JPG images here</p>
      <p className="mt-1 text-sm text-muted">Anonymise scans first. Only head CT or brain MRI is accepted.</p>
      <input ref={ref} type="file" multiple hidden accept=".dcm,.zip,.png,.jpg,.jpeg,.nii,.gz" onChange={(e) => onFiles(Array.from(e.target.files ?? []))} aria-label="Choose scan files" />
      <button className="btn btn-primary mt-4" onClick={() => ref.current?.click()} disabled={disabled}>Choose files</button>
      {note && <p className="mt-3 text-sm text-muted" role="note">{note}</p>}
    </div>
  )
}
