import { copyFile, mkdir, mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { withPreview } from './browser-runner.mjs'

const stages = [
  ['Executive Growth', 'executive-growth'], ['Journey Evidence', 'journey-evidence'],
  ['Acquisition Quality', 'acquisition-quality'], ['Product Performance', 'product-performance'],
  ['Repeat Behavior', 'repeat-behavior'], ['Data Trust', 'data-trust'],
]
const output = process.env.CAPTURE_DIR || 'docs/images'
const stage = await mkdtemp(join(tmpdir(), 'signalpath-captures-'))
const done = []
try {
  await withPreview(async (browser, url) => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 })
    const capture = async (title, target) => {
      await page.getByRole('heading', { name: title, exact: true, level: 1 }).waitFor()
      await page.locator('.metric-card strong').first().waitFor()
      await page.locator('.decision-strip:not(.is-loading)').first().waitFor()
      await page.locator('.chart-viewport canvas, .chart-viewport svg').first().waitFor()
      if (await page.locator('.query-error').count()) throw new Error('No analytical result: ' + title)
      await page.evaluate(() => document.fonts.ready.then(() => undefined))
      if (target === 'en/executive-growth.png' || target === 'pt/overview.png' || target === 'mobile.png') {
        // Compare the actual published figure across locales before replacing a recruiter-facing image.
        const values = await page.locator('.metric-card strong').allTextContents()
        const number = text => Number(text.replace(/[^0-9]/g, ''))
        if (number(values[0] ?? '') !== 92825 || number(values[1] ?? '') !== 116075 ||
            number(values.at(-2) ?? '') !== 1103 || number(values.at(-1) ?? '') !== 56324) {
          throw new Error('Executive preview does not match the published 30-day scope: ' + target)
        }
      }
      const dest = join(stage, target)
      await mkdir(dirname(dest), { recursive: true })
      await page.screenshot({ path: dest, fullPage: true, animations: 'disabled' })
      done.push(target)
    }
    await page.goto(url)
    for (const [title, slug] of stages) {
      await page.getByRole('navigation').getByRole('button', { name: title, exact: true }).click()
      await capture(title, 'en/' + slug + '.png')
    }
    // Reset navigation before switching locale; the final English page was Data Trust.
    await page.getByRole('navigation').getByRole('button', { name: 'Executive Growth' }).click()
    await page.getByRole('button', { name: 'PT', exact: true }).click()
    await capture('Crescimento Executivo', 'pt/overview.png')
    await page.setViewportSize({ width: 390, height: 844 })
    await capture('Crescimento Executivo', 'mobile.png')
  })
  // Do not replace any existing portfolio preview if a capture failed.
  for (const relative of done) {
    const dest = join(output, relative)
    await mkdir(dirname(dest), { recursive: true })
    await copyFile(join(stage, relative), dest)
  }
  console.log(`Validated and wrote ${done.length} previews to ${output}`)
} finally { await rm(stage, { force: true, recursive: true }) }
