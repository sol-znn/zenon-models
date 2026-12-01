import fs from 'node:fs'
import path from 'node:path'
import puppeteer from 'puppeteer-core'
const [, , a, bimg, out] = process.argv
const url = (f) => 'file:///' + path.resolve(f).split(path.sep).join('/')
const html = path.resolve(path.dirname(out), '_cmp.html')
fs.writeFileSync(html, `<body style="margin:0;background:#000;display:flex"><img src="${url(a)}" style="width:660px;height:660px;object-fit:cover"><img src="${url(bimg)}" style="width:660px;height:660px;object-fit:contain"></body>`)
const b = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--allow-file-access-from-files'] })
const p = await b.newPage()
await p.setViewport({ width: 1320, height: 660 })
await p.goto(url(html))
await new Promise((r) => setTimeout(r, 600))
await p.screenshot({ path: out })
await b.close()
