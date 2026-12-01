import fs from 'node:fs'
import path from 'node:path'
import puppeteer from 'puppeteer-core'
const [, , dir, out = path.join(dir, '_sheet.png'), cols = '4'] = process.argv
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.png') && !f.startsWith('_'))
const abs = path.resolve(dir).split(path.sep).join('/')
const html = `<style>body{margin:0;background:#222;display:grid;grid-template-columns:repeat(${cols},1fr);gap:4px;font:13px sans-serif;color:#ddd}
div{position:relative}img{width:100%;display:block;aspect-ratio:1.4;object-fit:cover;object-position:50% 40%}span{position:absolute;left:6px;top:4px;background:#000a;padding:2px 6px}</style>
${files.map((f) => `<div><img src="file:///${abs}/${f}"><span>${f}</span></div>`).join('')}`
fs.writeFileSync(path.join(dir, '_sheet.html'), html)
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--allow-file-access-from-files'] })
const p = await b.newPage()
await p.setViewport({ width: 1600, height: 400 })
await p.goto('file:///' + path.resolve(dir, '_sheet.html').split(path.sep).join('/'))
await new Promise((r) => setTimeout(r, 800))
await p.screenshot({ path: out, fullPage: true })
await b.close()
console.log(out)
