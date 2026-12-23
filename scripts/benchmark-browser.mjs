/* Run after npm run build. Measures a local, single-user journey, not a production SLA. */
import { performance } from 'node:perf_hooks'
import { withPreview } from './browser-runner.mjs'
const rounds = Number(process.env.BENCH_ROUNDS || 7)
if (!Number.isInteger(rounds) || rounds < 5 || rounds > 21) throw new Error('BENCH_ROUNDS must be 5–21')
const samples = { firstKpi: [], first7dayFilter: [], revisited30dayFilter: [] }
const summary = values => {
  const s = values.slice().sort((a,b) => a-b)
  return { median: Math.round((s[(s.length-1)>>1] + s[s.length>>1]) / 2),
    min: Math.round(s[0]), max: Math.round(s.at(-1)) }
}
await withPreview(async (browser, base) => {
  for (let i=0; i<=rounds; i++) {
    const client = await browser.newContext({ viewport: { width: 1440, height: 900 } })
    try {
      const page = await client.newPage()
      const errors = []
      page.on('pageerror', e => errors.push(e.message))
      await client.route('**/*', route => {
        const url = new URL(route.request().url())
        if (/^https?:$/.test(url.protocol) && url.origin !== new URL(base).origin) {
          errors.push('Off-origin: ' + url.hostname)
          return route.abort()
        }
        return route.continue()
      })
      // Independent native-DuckDB references for this historical snapshot, not metadata.
      const verify = (sessions, revenue) => page.waitForFunction(expected => {
        const cards = [...document.querySelectorAll('.metric-card strong')].map(el => el.textContent)
        return cards[1] === expected[0] && cards.at(-1) === expected[1]
      }, [sessions, revenue], { timeout: 45000 })
      let t = performance.now()
      await page.goto(base); await verify('116,075', '$56,324')
      const first = performance.now()-t
      t=performance.now()
      await page.getByRole('button', { name: '7 days', exact: true }).click()
      await verify('26,355', '$5,542')
      const seven = performance.now()-t
      t=performance.now()
      await page.getByRole('button', { name: '30 days', exact: true }).click()
      await verify('116,075', '$56,324')
      const revisit = performance.now()-t
      if (errors.length) throw new Error(errors.join('; '))
      if (i) {
        samples.firstKpi.push(first)
        samples.first7dayFilter.push(seven)
        samples.revisited30dayFilter.push(revisit)
      }
    } finally { await client.close() }
  }
  console.log(JSON.stringify({ browser: browser.version(), rounds, freshContextPerRound: true,
    network: 'loopback, other origins blocked', unit: 'ms', timings: Object.fromEntries(
      Object.entries(samples).map(([key,values])=>[key,summary(values)])) }, null, 2))
})
