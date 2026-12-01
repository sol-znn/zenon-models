import '@fontsource-variable/space-grotesk'
import '@fontsource-variable/jetbrains-mono'
import './style.css'
import * as THREE from 'three'
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js'
import { createElement, X, Download, Image as ImageIcon, ChevronLeft, ChevronRight, Play, RotateCw, Focus, Film, Eye, EyeOff, Construction } from 'lucide'
import { FAMILIES, GLBS, MODELS } from './models'
import { preload } from './lib/glb'
import { STYLES, type Style } from './lib/styles'
import { Gallery, Viewer, type Mode } from './stage'
import type { ModelDef } from './models/types'

const icon = (i: Parameters<typeof createElement>[0]) => createElement(i, { width: 18, height: 18 })
const $ = <T extends HTMLElement>(sel: string) => document.querySelector(sel) as T

const app = $('#app')
app.innerHTML = `
  <header class="top">
    <div class="brand"><span class="mark"></span>Zenon models</div>
    <span class="count mono"></span>
    <button class="pill toggle unfin" aria-pressed="false"><span class="ico"></span>Unfinished</button>
  </header>
  <p class="intro">Models of the Network of Momentum, built in Blender from Syrius and drawn new.</p>
  <nav class="styles" aria-label="Style"></nav>
  <main class="grid"></main>
  <div class="viewer" hidden>
    <div class="vstage"></div>
    <div class="vbar">
      <button class="ibtn prev" aria-label="Previous"></button>
      <div class="vtitle"><h2></h2><p></p></div>
      <button class="ibtn next" aria-label="Next"></button>
      <span class="spacer"></span>
      <div class="modes" role="group" aria-label="Playback">
        <button class="mode" data-mode="play" aria-label="Play" title="Play"></button>
        <button class="mode" data-mode="turn" aria-label="Turn" title="Turn"></button>
        <button class="mode" data-mode="still" aria-label="Still" title="Still"></button>
      </div>
      <button class="ibtn ref" aria-label="Reference"></button>
      <button class="ibtn gif" aria-label="Export GIF" title="Export GIF"></button>
      <button class="ibtn dl" aria-label="Download glTF" title="Download glTF"></button>
      <button class="ibtn close" aria-label="Close"></button>
    </div>
    <nav class="vstyles" aria-label="Style"></nav>
    <figure class="refimg" hidden><img alt="" /><figcaption>Syrius</figcaption></figure>
  </div>
`
$('.prev').append(icon(ChevronLeft))
$('.next').append(icon(ChevronRight))
$('.ref').append(icon(ImageIcon))
$('.dl').append(icon(Download))
$('.gif').append(icon(Film))
const MODE_ICONS = { play: Play, turn: RotateCw, still: Focus }
document.querySelectorAll<HTMLButtonElement>('.mode').forEach((b) => b.append(icon(MODE_ICONS[b.dataset.mode as Mode])))
$('.close').append(icon(X))

const gallery = new Gallery()
const viewer = new Viewer($('.vstage'))
let filter: string = 'original'

let showUnfinished = false
try {
  showUnfinished = localStorage.getItem('show-unfinished') === '1'
} catch {}
const visible = () => MODELS.filter((m) => showUnfinished || !m.unfinished)
function paintToggle() {
  const b = $('.unfin')
  b.setAttribute('aria-pressed', String(showUnfinished))
  b.classList.toggle('on', showUnfinished)
  b.querySelector('.ico')!.replaceChildren(icon(showUnfinished ? Eye : EyeOff))
}
paintToggle()
$('.unfin').onclick = () => {
  showUnfinished = !showUnfinished
  try {
    localStorage.setItem('show-unfinished', showUnfinished ? '1' : '0')
  } catch {}
  paintToggle()
  renderGrid()
}

function styleById(id: string) {
  return STYLES.find((s) => s.id === id) ?? STYLES[0]
}

function pills(host: HTMLElement, active: string, withAll: boolean, go: (id: string) => void) {
  host.innerHTML = ''
  const opts = [...(withAll ? [{ id: 'all', name: 'All' }] : []), ...STYLES]
  for (const s of opts) {
    const b = document.createElement('button')
    b.className = 'pill' + (s.id === active ? ' on' : '')
    b.textContent = s.name
    b.onclick = () => go(s.id)
    host.append(b)
  }
}

const fromLabel = (d: ModelDef) => (d.from === 'Zenon' ? 'zenon.network' : d.from)

function card(def: ModelDef, style: Style, showStyle: boolean) {
  const a = document.createElement('a')
  a.className = 'card'
  a.href = `#/${def.id}/${style.id}`
  a.innerHTML = `<div class="well"></div><div class="meta"><span class="name"></span><span class="tag mono"></span></div>`
  a.querySelector<HTMLElement>('.well')!.style.background = style.well
  a.querySelector('.name')!.textContent = showStyle ? style.name : def.name
  const tag = a.querySelector('.tag')!
  tag.textContent = showStyle ? '' : def.unfinished ? 'Unfinished' : def.faithful ? 'Faithful' : fromLabel(def)
  if (def.faithful && !showStyle && !def.unfinished) a.classList.add('faithful')
  if (def.unfinished) {
    a.classList.add('unfinished')
    tag.prepend(icon(Construction))
    if (showStyle) tag.append('Unfinished')
  }
  gallery.add(a.querySelector('.well')!, def, style)
  return a
}

function renderGrid() {
  const grid = $('.grid')
  gallery.clear()
  grid.innerHTML = ''
  pills($('.styles'), filter, true, (id) => {
    filter = id
    renderGrid()
  })
  if (filter === 'all') {
    grid.className = 'grid all'
    for (const def of visible()) {
      const sec = document.createElement('section')
      sec.innerHTML = `<h3></h3><div class="strip"></div>`
      sec.querySelector('h3')!.textContent = def.name
      const strip = sec.querySelector('.strip')!
      for (const s of STYLES) strip.append(card(def, s, true))
      grid.append(sec)
    }
  } else {
    grid.className = 'grid fams'
    for (const f of FAMILIES) {
      const defs = visible().filter((m) => m.family === f.id)
      if (!defs.length) continue
      const sec = document.createElement('section')
      sec.innerHTML = `<h3></h3><div class="row"></div>`
      sec.querySelector('h3')!.textContent = f.name
      const row = sec.querySelector('.row')!
      for (const def of defs) row.append(card(def, styleById(filter), false))
      grid.append(sec)
    }
  }
  $('.count').textContent = `${visible().length} × ${STYLES.length}`
}

let current: { def: ModelDef; style: Style } | null = null
// Where the grid was scrolled when the viewer opened over it. Clearing the
// hash on close jumps the page to the top, so close puts it back.
let gridScroll = 0

function open(def: ModelDef, style: Style) {
  if (!current) gridScroll = scrollY
  current = { def, style }
  const v = $('.viewer')
  v.hidden = false
  document.body.classList.add('locked')
  gallery.paused = true
  $('.vtitle h2').textContent = def.name
  $('.vtitle p').textContent = def.line
  const ref = $('.ref')
  ref.hidden = !def.ref
  const fig = $('.refimg')
  if (def.ref) {
    $<HTMLImageElement>('.refimg img').src = def.ref
    $('.refimg figcaption').textContent = fromLabel(def)
  }
  else fig.hidden = true
  pills($('.vstyles'), style.id, false, (id) => (location.hash = `#/${def.id}/${id}`))
  requestAnimationFrame(() => viewer.show(def, style))
}

function close() {
  current = null
  $('.viewer').hidden = true
  document.body.classList.remove('locked')
  viewer.stop()
  gallery.paused = false
  scrollTo(0, gridScroll)
  requestAnimationFrame(() => scrollTo(0, gridScroll))
}

function route() {
  const [, id, sid] = location.hash.split('/')
  const def = MODELS.find((m) => m.id === id)
  if (def) open(def, styleById(sid ?? 'original'))
  else if (current) close()
}

function step(d: number) {
  if (!current) return
  const list = visible().includes(current.def) ? visible() : MODELS
  const i = list.indexOf(current.def)
  const next = list[(i + d + list.length) % list.length]
  location.hash = `#/${next.id}/${current.style.id}`
}

function setMode(m: Mode) {
  viewer.setMode(m)
  document.querySelectorAll<HTMLButtonElement>('.mode').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === m)))
}
setMode('play')
document.querySelectorAll<HTMLButtonElement>('.mode').forEach((b) => (b.onclick = () => setMode(b.dataset.mode as Mode)))

let exporting = false
$('.gif').onclick = async () => {
  if (!current || exporting) return
  exporting = true
  const btn = $('.gif')
  const { def, style } = current
  btn.classList.add('busy')
  btn.replaceChildren(Object.assign(document.createElement('span'), { className: 'pct mono', textContent: '0%' }))
  try {
    const blob = await viewer.gif((u) => (btn.querySelector('.pct')!.textContent = `${Math.round(u * 100)}%`))
    if (blob) {
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `zenon-${def.id}-${style.id}-${(viewer.mode === 'turn' ? 'turn' : 'build')}.gif`
      a.click()
      setTimeout(() => URL.revokeObjectURL(url), 2000)
    }
  } finally {
    btn.classList.remove('busy')
    btn.replaceChildren(icon(Film))
    exporting = false
  }
}

$('.close').onclick = () => (location.hash = '')
$('.prev').onclick = () => step(-1)
$('.next').onclick = () => step(1)
$('.ref').onclick = () => ($('.refimg').hidden = !$('.refimg').hidden)
$('.dl').onclick = () => {
  if (!viewer.shot || !current) return
  const name = `zenon-${current.def.id}-${current.style.id}.glb`
  new GLTFExporter().parse(
    viewer.shot.built.root,
    (out) => {
      const url = URL.createObjectURL(new Blob([out as ArrayBuffer], { type: 'model/gltf-binary' }))
      const a = document.createElement('a')
      a.href = url
      a.download = name
      a.click()
      setTimeout(() => URL.revokeObjectURL(url), 2000)
    },
    () => {},
    { binary: true, onlyVisible: true },
  )
}
addEventListener('keydown', (e) => {
  if (!current) return
  if (e.key === 'Escape') location.hash = ''
  if (e.key === 'ArrowLeft') step(-1)
  if (e.key === 'ArrowRight') step(1)
})
addEventListener('resize', () => viewer.resize())
addEventListener('hashchange', route)

void THREE
Promise.all([document.fonts.load('700 100px "Space Grotesk Variable"').catch(() => {}), preload(GLBS)]).finally(() => {
  renderGrid()
  route()
  // scripts/previews.mjs drives these on the dev server to bake the showcase.
  if (import.meta.env.DEV) {
    const w = window as unknown as Record<string, unknown>
    w.__previewList = () => MODELS.flatMap((d) => STYLES.map((s) => [d.id, s.id]))
    w.__preview = (id: string, sid: string, px: number) => {
      const def = MODELS.find((d) => d.id === id)!
      gallery.paused = true
      return gallery.snapshot(def, styleById(sid), px).toDataURL('image/webp', 0.86)
    }
    w.__ready = true
  }
})
