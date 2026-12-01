import puppeteer from 'puppeteer-core'
import { mkdirSync, readdirSync, statSync } from 'node:fs'
import { resolve } from 'node:path'
const [, , out = '.shots/modes', hash = '/pillar/original', gifMode = 'still'] = process.argv
mkdirSync(out, { recursive: true })
const base = process.env.URL ?? 'http://127.0.0.1:47180/'
const b = await puppeteer.launch({
  executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  headless: 'new',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
})
const p = await b.newPage()
await p.setViewport({ width: Number(process.env.W ?? 900), height: Number(process.env.H ?? 900) })
p.on('console', (m) => ['error', 'warn'].includes(m.type()) && console.log(`[${m.type()}]`, m.text().slice(0, 300)))
p.on('pageerror', (e) => console.log('[pageerror]', e.message))
const cdp = await p.createCDPSession()
await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: resolve(out) })
await p.goto(base + '#' + hash, { waitUntil: 'networkidle0' })
await p.waitForSelector('.mode[data-mode="still"]', { visible: true, timeout: 60000 })
await new Promise((r) => setTimeout(r, 1500))
const slug = hash.replace(/[^a-z0-9]+/gi, '-')
for (const m of ['still', 'turn']) {
  await p.click(`.mode[data-mode="${m}"]`)
  await new Promise((r) => setTimeout(r, 2500))
  await p.screenshot({ path: `${out}/${slug}-${m}.png` })
}
await p.click(`.mode[data-mode="${gifMode}"]`)
const t0 = Date.now()
await p.click('.gif')
await p.waitForFunction(() => document.querySelector('.gif.busy'), { timeout: 30000, polling: 100 })
await p.waitForFunction(() => !document.querySelector('.gif.busy'), { timeout: 600000, polling: 500 })
for (let i = 0; i < 60 && !readdirSync(out).some((f) => f.endsWith('.gif')); i++) await new Promise((r) => setTimeout(r, 500))
for (const f of readdirSync(out).filter((f) => f.endsWith('.gif'))) console.log(f, statSync(`${out}/${f}`).size, 'bytes', ((Date.now() - t0) / 1000).toFixed(1), 's')
await b.close()
