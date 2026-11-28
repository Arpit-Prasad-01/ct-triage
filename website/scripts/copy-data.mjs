// Copies shared data into src/data so the site always uses the shared registry + mock fixtures.
// If ../shared is absent (e.g. deploying only website/), the committed copies in src/data are used.
import { cpSync, existsSync, mkdirSync, readdirSync, copyFileSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const shared = resolve(here, '../../shared')
const out = resolve(here, '../src/data')
if (!existsSync(shared)) {
  console.log('[copy-data] ../shared not found, using committed src/data copies')
  process.exit(0)
}
mkdirSync(resolve(out, 'mock'), { recursive: true })
for (const f of ['findings_registry.json', 'disclaimer.json']) copyFileSync(resolve(shared, f), resolve(out, f))
const mockDir = resolve(shared, 'mock')
if (existsSync(mockDir)) {
  for (const f of readdirSync(mockDir)) if (f.endsWith('.json')) copyFileSync(resolve(mockDir, f), resolve(out, 'mock', f))
}
console.log('[copy-data] copied registry, disclaimer and mock fixtures into src/data')
