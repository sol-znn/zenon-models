// Bakes the showcase pictures: every model in every style, assembled and
// square on, to public/previews/<id>/<style>.webp. Needs the dev server.
//   node scripts/previews.mjs                 all models
//   node scripts/previews.mjs zts,nightsky    only these ids
// A hot reload from an edit elsewhere wipes the page; the bake waits for it to
// come back and retries the picture it was on.
import puppeteer from 'puppeteer-core'
import { mkdirSync, writeFileSync } from 'node:fs'
const only = process.argv[2] ? new Set(process.argv[2].split(',')) : null
const px = Number(process.env.PX ?? 480)
const base = process.env.URL ?? 'http://127.0.0.1:47180/'
const args = process.env.SWIFTSHADER ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] : ['--ignore-gpu-blocklist', '--enable-gpu']
const b = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args })
const p = await b.newPage()
p.on('pageerror', (e) => console.log('[pageerror]', e.message))
const ready = () => p.waitForFunction(() => window.__ready, { timeout: 120000 })
await p.goto(base, { waitUntil: 'networkidle0' })
await ready()
const list = (await p.evaluate(() => window.__previewList())).filter(([id]) => !only || only.has(id))
const t0 = Date.now()
let n = 0
const failed = []
for (const [id, sid] of list) {
  let url
  for (let tries = 0; tries < 4 && !url; tries++) {
    try {
      url = await p.evaluate((id, sid, px) => window.__preview(id, sid, px), id, sid, px)
    } catch (e) {
      const msg = String(e.message).split(/\r?\n/)[0]
      if (!/context was destroyed|not a function|detached/i.test(msg)) {
        failed.push(`${id}/${sid}: ${msg}`)
        break
      }
      await new Promise((r) => setTimeout(r, 1500))
      await ready().catch(() => {})
    }
  }
  if (!url) continue
  mkdirSync(`public/previews/${id}`, { recursive: true })
  writeFileSync(`public/previews/${id}/${sid}.webp`, Buffer.from(url.split(',')[1], 'base64'))
  if (++n % 25 === 0) console.log(n, '/', list.length, ((Date.now() - t0) / 1000).toFixed(0), 's')
}
console.log('baked', n, 'of', list.length, 'previews in', ((Date.now() - t0) / 1000).toFixed(0), 's')
if (failed.length) console.log(['failed:', ...failed].join(String.fromCharCode(10)))
await b.close()
