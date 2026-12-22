// Build a public directory from explicitly approved artifacts. Never publish the source tree.
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { resolve, join } from 'node:path'
import { gzipSync } from 'node:zlib'
import { fileURLToPath } from 'node:url'

const ROOT = fileURLToPath(new URL('../', import.meta.url))
export function prepareStatic(root = ROOT) {
  const npm = join(root, 'node_modules/@duckdb/duckdb-wasm')
  const version = JSON.parse(readFileSync(join(npm, 'package.json'), 'utf8')).version
  if (version !== '1.32.0') throw new Error('Review the signed Parquet extension and runtime together before upgrading DuckDB')
  const cache = resolve(root, 'node_modules/.cache')
  mkdirSync(cache, { recursive: true })
  const directory = mkdtempSync(join(cache, 'signalpath-static-'))
  const data = join(directory, 'data')
  mkdirSync(data)
  for (const name of ['dashboard.json', 'mart-manifest.json', 'mart_growth_sessions.parquet', 'mart_growth_products.parquet']) {
    copyFileSync(join(root, 'public/data', name), join(data, name))
  }
  const runtime = join(directory, 'runtime', version)
  const ext = join(runtime, 'extensions/v1.4.3/wasm_mvp')
  mkdirSync(ext, { recursive: true })
  const parquet = readFileSync(join(root, 'vendor/duckdb/parquet.duckdb_extension.wasm'))
  if (createHash('sha256').update(parquet).digest('hex') !== '0785c6c95d003eff4faa7b3b4b660f02c9c92f6d68d135ddf330d42e3a650600') {
    throw new Error('Signed upstream Parquet distribution does not match the reviewed release')
  }
  writeFileSync(join(ext, 'parquet.duckdb_extension.wasm'), parquet)
  copyFileSync(join(npm, 'dist/duckdb-browser-mvp.worker.js'), join(runtime, 'worker.js'))
  writeFileSync(join(runtime, 'module.gz.bin'), gzipSync(readFileSync(join(npm, 'dist/duckdb-mvp.wasm')), { level: 6 }))
  for (const name of ['NOTICE.md', 'LICENSE-ENGINE', 'LICENSE-WASM']) {
    copyFileSync(join(root, 'vendor/duckdb', name), join(runtime, name))
  }
  return directory
}
