import { access } from 'node:fs/promises'
import { chromium } from '@playwright/test'
import { preview } from 'vite'

// Both consumers inspect the built site, not Vite's development server.
export async function withPreview(run) {
  try { await access('dist/index.html') }
  catch { throw new Error('Build the static site first: npm run build') }
  const server = await preview({ preview: { host: '127.0.0.1', port: 0, strictPort: true } })
  try {
    const browser = await chromium.launch({
      executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined,
    })
    try { return await run(browser, `http://127.0.0.1:${server.httpServer.address().port}/`) }
    finally { await browser.close() }
  } finally { await server.close() }
}
