import puppeteer from 'puppeteer-core'
const [, , out = 'shots', ...hashes] = process.argv
const base = process.env.URL ?? 'http://127.0.0.1:47180/'
const b = await puppeteer.launch({
  executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  headless: 'new',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
})
const p = await b.newPage()
await p.setViewport({ width: Number(process.env.W ?? 1280), height: Number(process.env.H ?? 860) })
p.on('console', (m) => ['error', 'warn'].includes(m.type()) && console.log(`[${m.type()}]`, m.text().slice(0, 300)))
p.on('pageerror', (e) => console.log('[pageerror]', e.message))
for (const h of hashes.length ? hashes : ['']) {
  await p.goto(base + (h ? '#' + h : ''), { waitUntil: 'networkidle0' })
  await new Promise((r) => setTimeout(r, Number(process.env.WAIT ?? 4000)))
  const name = `${out}/${(h || 'home').replace(/[^a-z0-9]+/gi, '-')}.png`
  await p.screenshot({ path: name })
  console.log('shot', name)
}
await b.close()
