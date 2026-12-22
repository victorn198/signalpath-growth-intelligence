import { describe, expect, it } from 'vitest'
import { exportRows } from './components'

describe('detail CSV', () => {
  it('encodes quotes, commas, newlines and non-ASCII text without changing numbers', () => {
    expect(exportRows([
      { product: 'Café, "Green"\nPack', value: -12.5 },
      { product: 'Basic', value: 0 },
    ])).toBe('"product","value"\r\n"Café, ""Green""\nPack",-12.5\r\n"Basic",0')
  })

  it('keeps text beginning with spreadsheet operators literal', () => {
    expect(exportRows([{ code: '+001234' }])).toBe('"code"\r\n"\'+001234"')
  })
})
