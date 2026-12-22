// Verify the resulting artifact, never attempt a live publish.
import { createHash } from 'node:crypto'
import { lstatSync, readFileSync, readdirSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { gunzipSync } from 'node:zlib'

const root = fileURLToPath(new URL('../', import.meta.url))
const dist = join(root, 'dist')
const vendor = join(root, 'vendor/duckdb')
const wasm = join(root, 'node_modules/@duckdb/duckdb-wasm/dist')
const abi = 'runtime/1.32.0/'
const marts = ['dashboard.json', 'mart-manifest.json', 'mart_growth_sessions.parquet', 'mart_growth_products.parquet']
const exact = new Map([
  ...marts.map(name => ['data/' + name, join(root, 'public/data', name)]),
  [abi + 'worker.js', join(wasm, 'duckdb-browser-mvp.worker.js')],
  [abi + 'extensions/v1.4.3/wasm_mvp/parquet.duckdb_extension.wasm', join(vendor, 'parquet.duckdb_extension.wasm')],
  ...['NOTICE.md','LICENSE-ENGINE','LICENSE-WASM'].map(f => [abi + f, join(vendor, f)]),
])
const moduleName = abi + 'module.gz.bin'
const required = new Set(['index.html', moduleName, ...exact.keys()])
const files = []
function visit(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name), s = lstatSync(path)
    if (s.isSymbolicLink()) throw Error('Link in release: ' + name)
    if (s.isDirectory()) { visit(path); continue }
    const label = relative(dist, path).replaceAll('\\', '/')
    if (!s.isFile() || !s.size || s.size > 25 * 1024 ** 2) throw Error('Invalid or oversized Pages asset: ' + label)
    if (!required.delete(label) && !/^assets\/[A-Za-z0-9_-]+-[A-Za-z0-9_-]+\.(css|js)$/.test(label)) {
      throw Error('Unexpected file in release: ' + label)
    }
    files.push({label, size:s.size})
  }
}
visit(dist)
if (required.size) throw Error('Missing approved release files: ' + [...required].join(', '))
const digest = buf => createHash('sha256').update(buf).digest('hex')
for (const [name, source] of exact) {
  if (digest(readFileSync(join(dist, name))) !== digest(readFileSync(source))) throw Error('Release differs from approved source: ' + name)
}
if (digest(gunzipSync(readFileSync(join(dist, moduleName)))) !== digest(readFileSync(join(wasm, 'duckdb-mvp.wasm')))) {
  throw Error('Decompressed engine differs from locked npm package')
}
const largest = files.reduce((a, b) => a.size>b.size?a:b)
console.log(`Static release verified: ${files.length} files; largest ${largest.label} (${largest.size} bytes); local engine and approved data match.`)
