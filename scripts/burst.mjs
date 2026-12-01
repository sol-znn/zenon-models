import puppeteer from 'puppeteer-core'
const [, , out = 'shots', hash = '', count = '12', every = '400'] = process.argv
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
await p.goto(base + (hash ? '#' + hash : ''), { waitUntil: 'networkidle0' })
for (let i = 0; i < Number(count); i++) {
  await new Promise((r) => setTimeout(r, Number(every)))
  await p.screenshot({ path: `${out}/b${String(i).padStart(2, '0')}.png` })
}
await b.close()
