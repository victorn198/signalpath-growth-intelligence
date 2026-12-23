import { buildMartQueries, type DrillItem, type FilterState } from './martQueries'
export type { DrillItem, FilterState } from './martQueries'
import { QueryScheduler } from './queryScheduler'
import { startDuckDB } from './duckdbRuntime'
import type { BreakdownRow, SeriesPoint } from './types'

export type MartResult = {
  current: Record<string, number>; previous: Record<string, number>; trend: SeriesPoint[]
  breakdown: BreakdownRow[]; detail: Record<string, string | number>[]
  context: {
    topDriver: string; topShare: number; rows: number; dimension: string; canDrill: boolean
    comparisonAvailable: boolean; currentStart: string; currentEnd: string; previousStart: string; previousEnd: string
    breakdownTotal: number; previousBreakdownTotal: number
  }
}

let connectionPromise: Promise<import('@duckdb/duckdb-wasm').AsyncDuckDBConnection> | undefined

function connection() {
  return connectionPromise ??= startDuckDB().catch(error => { connectionPromise = undefined; throw error })
}

// Fixed-file query; never accept a filename or SQL fragment from UI input.
export async function verifySessionRows(): Promise<number> {
  const con = await connection()
  const result = await con.query("select count(*) as rows from read_parquet('growth.parquet')")
  return Number(result.get(0)?.rows)
}

const records = (table: { toArray: () => Record<string, unknown>[] }) => table.toArray().map(row => Object.fromEntries(Object.entries(row).map(([key, value]) => [key, typeof value === 'bigint' ? Number(value) : value]))) as Record<string, string | number>[]

// Six workspaces across four recent scopes. A long-running tab stays bounded.
const scheduler = new QueryScheduler<MartResult>(24)
export function queryMart(filters: FilterState, pageId: string, drillPath: DrillItem[] = [], signal?: AbortSignal): Promise<MartResult> {
  const key = JSON.stringify([filters, pageId, drillPath])
  return scheduler.run(key, () => runQuery(filters, pageId, drillPath), signal)
}
async function runQuery(filters: FilterState, pageId: string, drillPath: DrillItem[]): Promise<MartResult> {
  const con = await connection()
  const q = buildMartQueries(filters, pageId, drillPath)
  const bounds = (await con.query(q.bounds)).get(0) as Record<string, unknown>
  const comparisonAvailable = Boolean(bounds.comparison_available)
  const readMetrics = async (sql: string) => {
    const row = (await con.query(sql)).get(0) as Record<string, unknown>
    return Object.fromEntries(Object.entries(row).map(([key, value]) => [key, Number(value ?? 0)]))
  }
  const current = await readMetrics(q.current), previous = await readMetrics(q.previous)
  for (const metrics of [current, previous]) {
    metrics.conversion = metrics.users ? metrics.purchasers / metrics.users : 0
    metrics.return = metrics.users ? metrics.returningUsers / metrics.users : 0
  }
  Object.assign(current, await readMetrics(q.productCurrent))
  Object.assign(previous, await readMetrics(q.productPrevious))
  for (const metrics of [current, previous]) {
    metrics.sessionRevenue = metrics.revenue
    metrics.revenue = metrics.productRevenue
  }
  const trend = records(await con.query(q.trend)).map(row => ({ label: String(row.label), value: Number(row.value) }))
  const breakdown = records(await con.query(q.breakdown)).map(row => ({ name: String(row.name ?? 'Unknown'), value: Number(row.value), previous: comparisonAvailable ? Number(row.previous) : undefined }))
  const detail = records(await con.query(q.detail))
  const breakdownTotal = breakdown.reduce((sum, row) => sum + row.value, 0)
  const previousBreakdownTotal = breakdown.reduce((sum, row) => sum + (row.previous ?? 0), 0)
  return { current, previous, trend, breakdown, detail, context: { topDriver: breakdown[0]?.name ?? 'N/A', topShare: breakdownTotal ? (breakdown[0]?.value ?? 0) / breakdownTotal : 0, rows: current.rows, dimension: q.dimension, canDrill: q.canDrill, comparisonAvailable, currentStart: String(bounds.current_start ?? ''), currentEnd: String(bounds.current_end ?? ''), previousStart: String(bounds.previous_start ?? ''), previousEnd: String(bounds.previous_end ?? ''), breakdownTotal, previousBreakdownTotal } }
}
