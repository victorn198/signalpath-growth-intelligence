import { describe, expect, it, vi } from 'vitest'
import { QueryScheduler } from './queryScheduler'

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>(r => { resolve = r })
  return {promise, resolve}
}

describe('dashboard query scheduling', () => {
  it('runs only the current filter after a rapid sequence of abandoned clicks', async () => {
    const scheduler = new QueryScheduler<string>(2)
    const entered = deferred<void>(), release = deferred<string>()
    const first = scheduler.run('initial', () => { entered.resolve(); return release.promise })
    await entered.promise
    const compute = vi.fn(async () => 'abandoned')
    const abandoned = Array.from({length: 10}, (_, i) => {
      const controller = new AbortController()
      const result = scheduler.run(String(i), compute, controller.signal)
      controller.abort()
      return expect(result).rejects.toMatchObject({name: 'AbortError'})
    })
    const final = scheduler.run('final', async () => 'wanted')
    release.resolve('initial')
    await Promise.all([first, ...abandoned])
    await expect(final).resolves.toBe('wanted')
    expect(compute).not.toHaveBeenCalled()
  })
  it('keeps the recently reused filter, bounds memory and retries errors', async () => {
    const scheduler = new QueryScheduler<string>(2)
    const read = vi.fn(async (k: string) => k)
    const run = (k: string) => scheduler.run(k, () => read(k))
    for (const k of ['a','b','a','c','a','b']) await run(k)
    expect(read.mock.calls.flat()).toEqual(['a','b','c','b'])
    await expect(scheduler.run('d', async () => {throw Error('unreadable')})).rejects.toThrow('unreadable')
    await expect(run('d')).resolves.toBe('d')
  })
})
