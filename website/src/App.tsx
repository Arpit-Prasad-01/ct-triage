import { useState } from 'react'
import { DEMO_CASES, MOCK, analyzeFiles, runDemo } from './lib/api'
import { useLang } from './lib/i18n'
import { useTheme } from './lib/theme'
import type { AnalysisResult } from './lib/types'
import Hero from './components/Hero'
import Disclaimer from './components/Disclaimer'
import FindingCard from './components/FindingCard'
import MetricsGrid from './components/MetricsGrid'
import NoteTabs from './components/NoteTabs'
import UploadDropzone from './components/UploadDropzone'
import UrgencyBanner from './components/UrgencyBanner'

export default function App() {
  const { lang, setLang } = useLang()
  const { toggle } = useTheme()
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function run(job: () => Promise<AnalysisResult>) {
    setBusy(true)
    setError(null)
    try {
      setResult(await job())
    } catch (e) {
      setResult(null)
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#02050f] text-white">
      <header className="flex items-center justify-between border-b border-blue-500/20 px-6 py-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">CT-Triage</h1>
          <p className="text-sm text-blue-300/80">Head CT / MRI decision-support research prototype</p>
        </div>
        <div className="flex gap-2">
          <button className="rounded-full border border-blue-500/40 px-3 py-1 text-sm" onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}>
            {lang === 'en' ? 'हिन्दी' : 'English'}
          </button>
          <button className="rounded-full border border-blue-500/40 px-3 py-1 text-sm" onClick={toggle}>
            Theme
          </button>
        </div>
      </header>

      <Hero />
      <main id="analyze" className="mx-auto max-w-5xl space-y-6 px-6 py-8">
        {MOCK && (
          <p className="rounded-lg border border-yellow-500/40 bg-yellow-500/10 px-4 py-2 text-sm text-yellow-200">
            Mock data: API connected nahi hai, ye illustrative output hai.
          </p>
        )}

        <section className="space-y-3">
          <h2 className="text-lg font-medium">Demo cases</h2>
          <div className="flex flex-wrap gap-3">
            {DEMO_CASES.map((c) => (
              <button
                key={c.key}
                disabled={busy}
                onClick={() => run(() => runDemo(c.key))}
                className="rounded-xl border border-blue-500/30 bg-blue-500/10 px-4 py-3 text-left hover:bg-blue-500/20 disabled:opacity-50"
              >
                <div className="font-medium">{c.label}</div>
                <div className="text-xs text-blue-300/80">{c.sub}</div>
              </button>
            ))}
          </div>
        </section>

        <section className="space-y-3">
          <h2 className="text-lg font-medium">Upload DICOM series</h2>
          <UploadDropzone disabled={busy} onFiles={(files) => run(() => analyzeFiles(files))} />
        </section>

        {busy && <p className="text-blue-300">Analysing...</p>}
        {error && <p className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-2 text-red-200">{error}</p>}

        {result && (
          <section className="space-y-6">
            {result.demo_mode && (
              <p className="text-sm text-yellow-200">Demo mode output: kuch findings model ke bina illustrative hain.</p>
            )}
            <UrgencyBanner urgency={result.urgency} />
            <MetricsGrid r={result} />
            <div className="grid gap-4 md:grid-cols-2">
              {result.findings.map((f) => (
                <FindingCard key={f.id} f={f} />
              ))}
            </div>
            <NoteTabs note={result.note} />
          </section>
        )}

        <Disclaimer />
      </main>
    </div>
  )
}