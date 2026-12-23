// One same-origin worker and signed Parquet reader serve both the dashboard and Data Trust.
export async function startDuckDB() {
  const duckdb = await import('@duckdb/duckdb-wasm')
  const assets = new URL(`./runtime/${duckdb.PACKAGE_VERSION}/`, document.baseURI)
  const response = await fetch(new URL('module.gz.bin', assets), { signal: AbortSignal.timeout(60000) })
  if (!response.ok || !response.body) throw new Error('Local analytical engine is unavailable')
  const bytes = response.body.pipeThrough(new DecompressionStream('gzip'))
  const wasm = URL.createObjectURL(new Blob([await new Response(bytes).arrayBuffer()], { type: 'application/wasm' }))
  let worker: Worker | undefined
  let db: import('@duckdb/duckdb-wasm').AsyncDuckDB | undefined
  let timer: ReturnType<typeof setTimeout> | undefined
  let unavailable: (() => void) | undefined
  try {
    worker = new Worker(new URL('worker.js', assets))
    db = new duckdb.AsyncDuckDB(new duckdb.VoidLogger(), worker)
    // A classic worker may fail before it can reply to the first DuckDB message.
    const failure = new Promise<never>((_, reject) => {
      unavailable = () => reject(new Error('Local analytical worker is unavailable'))
      worker!.addEventListener('error', unavailable, { once: true })
      worker!.addEventListener('messageerror', unavailable, { once: true })
      timer = setTimeout(unavailable, 60000)
    })
    const initialize = async (engine: import('@duckdb/duckdb-wasm').AsyncDuckDB) => {
      await engine.instantiate(wasm)
      await engine.open({ allowUnsignedExtensions: false })
      const con = await engine.connect()
      const extensions = new URL('extensions', assets).href.replaceAll("'", "''")
      await con.query(`SET custom_extension_repository = '${extensions}'`)
      await con.query('LOAD parquet')
      for (const [local, file] of [['growth.parquet', 'mart_growth_sessions.parquet'], ['products.parquet', 'mart_growth_products.parquet']]) {
        await engine.registerFileURL(local, new URL(`./data/${file}`, document.baseURI).href, duckdb.DuckDBDataProtocol.HTTP, false)
      }
      return con
    }
    return await Promise.race([initialize(db), failure])
  } catch (error) {
    if (db) await db.terminate()
    else worker?.terminate()
    throw error
  } finally {
    if (unavailable) {
      worker?.removeEventListener('error', unavailable)
      worker?.removeEventListener('messageerror', unavailable)
    }
    clearTimeout(timer)
    URL.revokeObjectURL(wasm)
  }
}
