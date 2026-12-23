// Local read-only operator gate; this command never contacts Cloudflare.
import { execFileSync } from 'node:child_process'
const git = (...args) => execFileSync('git', args, { encoding: 'utf8' }).trim()
if (git('branch', '--show-current') !== 'main' || git('status', '--porcelain')) {
  throw new Error('Publish requires a clean main checkout; review, integrate and test the exact commit first.')
}
console.log('Clean local main at ' + git('rev-parse', 'HEAD'))
