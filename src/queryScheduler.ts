/** One DuckDB connection serves requests serially; discarded UI scopes never start SQL. */
export class QueryScheduler<T> {
  private tail: Promise<void> = Promise.resolve()
  private cache = new Map<string, T>()

  constructor(private readonly capacity: number) {}

  run(key: string, read: () => Promise<T>, signal?: AbortSignal): Promise<T> {
    const getCached = () => {
      const value = this.cache.get(key)!
      this.cache.delete(key)
      this.cache.set(key, value)
      return value
    }
    if (signal?.aborted) return Promise.reject(signal.reason)
    if (this.cache.has(key)) return Promise.resolve(getCached())
    const result = this.tail.then(async () => {
      signal?.throwIfAborted()
      if (this.cache.has(key)) return getCached()
      const value = await read()
      this.cache.set(key, value)
      if (this.cache.size > this.capacity) this.cache.delete(this.cache.keys().next().value!)
      signal?.throwIfAborted()
      return value
    })
    this.tail = result.then(() => undefined, () => undefined)
    return result
  }
}
