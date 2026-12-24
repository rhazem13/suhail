import '@fontsource/aref-ruqaa/arabic-400.css'
import '@fontsource/aref-ruqaa/arabic-700.css'
import '@fontsource/aref-ruqaa/latin-400.css'
import '@fontsource/aref-ruqaa/latin-700.css'
import '@fontsource-variable/alexandria'
import './style.css'
import { GL, cam, type Cam } from './gl'
import { engraving } from './engrave'
import { Beat } from './beat'
import { T, PRICE, type Lang } from './copy'

const $ = <E extends HTMLElement>(s: string) => document.querySelector(s) as E
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = (x: number) => { x = clamp(x); return x * x * (3 - 2 * x) }, mod = (a: number, n: number) => ((a % n) + n) % n
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
const portrait = () => innerWidth / innerHeight < .8
let set: 'land' | 'port' = portrait() ? 'port' : 'land'
let lang: Lang = (localStorage.getItem('suhail-lang') as Lang) || 'ar'
const pick = { dial: 'lapis', metal: 'steel', strap: 'tan' } as { dial: string; metal: 'steel' | 'gold'; strap: string }
let name = '', touchedName = false

// ---------- loading: at most six requests, most urgent first
type Job = { url: string; pr: number; go: (b: Blob) => void }
const jobs: Job[] = []; let busy = 0; const blobs = new Map<string, Promise<Blob>>()
function pump() { while (busy < 6 && jobs.length) { let k = 0; for (let i = 1; i < jobs.length; i++) if (jobs[i].pr < jobs[k].pr) k = i; const j = jobs.splice(k, 1)[0]; busy++; fetch(j.url).then(r => r.ok ? r.blob() : Promise.reject(j.url)).then(j.go).catch(() => {}).finally(() => { busy--; pump() }) } }
function blob(url: string, pr: number) { let p = blobs.get(url); if (!p) { p = new Promise<Blob>(go => { jobs.push({ url, pr, go }); queueMicrotask(pump) }); blobs.set(url, p) } return p }
const image = async (url: string, pr: number, premul = false) => createImageBitmap(await blob(url, pr), { premultiplyAlpha: premul ? 'premultiply' : 'none' })

type Meta = { cam: Cam & { steps: Record<string, number>; plates: number }; crop: Record<string, number[][]>; atlas: Record<string, [number, number]>; back: Cam & { n: number }; film: number; flow: { w: number; h: number; scale: number[] } | null; loupe: number[] | null; loop: { frame: number; n: number; rect: number[] } | null; labels: Record<string, Record<string, [number, number]>>; aspect: { film: number; cfg: number } }
const HANDS = ['hour', 'minute', 'second'] as const, HZ = [2.27, 2.72, 3.13]
// the still picture is painted before the graphics start up
await Promise.race([$<HTMLImageElement>('#first img').decode().catch(() => {}), new Promise(r => setTimeout(r, 1500))]); await new Promise<void>(r => requestAnimationFrame(() => setTimeout(r)))
const gl = new GL($<HTMLCanvasElement>('#stage')), g = gl.g

class Scene {
  meta!: Meta; plates: (ImageBitmap | undefined)[] = []; sprites: Record<string, (ImageBitmap | undefined)[]> = { hour: [], minute: [], second: [] }
  tp = [gl.tex(), gl.tex()]; tk = [-1, -1]; th = Array.from({ length: 6 }, () => gl.tex()); hk = [-1, -1, -1, -1, -1, -1]; tw = [gl.tex(), gl.tex(), gl.tex()]; tf = gl.tex(); fk = -1
  frames: (Blob | undefined)[] = []; dec = new Map<number, ImageBitmap | null>(); ready = false
  backs: (ImageBitmap | undefined)[] = []; tb = [gl.tex(), gl.tex()]; bk = [-1, -1]; tm = gl.tex(); tx = gl.tex(); matcap = false
  ca = gl.tex(); cb = gl.tex(); cu = ''; cprev = ''; cw = 1; ct0 = 0; cwant = ''
  constructor(public k: 'land' | 'port') {}
  url(f: string) { return `./m/${this.k}/${f}` }
  async load() {
    this.meta = await (await fetch(this.url('meta.json'))).json(); const m = this.meta, now = angles(new Date())
    const near = (h: number, i: number) => { const n = m.cam.steps[HANDS[h]], d = Math.abs(i - now[h] / 360 * n); return Math.min(d, n - d) }
    const first: Promise<unknown>[] = []
    HANDS.forEach((h, j) => { first.push(image(this.url(`hero/sh_${h}.webp`), 1).then(b => gl.up(this.tw[j], b)))
      for (let i = 0; i < m.cam.steps[h]; i++) { const d = near(j, i), p = image(this.url(`hero/${h}_${String(i).padStart(2, '0')}.webp`), d < 2.5 ? 1 : 20 + d, true).then(b => { this.sprites[h][i] = b }); if (d < 2.5) first.push(p) } })
    const u0 = Math.round(.3 / .88 * (m.cam.plates - 1) - .06)
    for (let i = 0; i < m.cam.plates; i++) { const p = image(this.url(`hero/plate_${String(i).padStart(2, '0')}.webp`), 5 + Math.abs(i - u0)).then(b => { this.plates[i] = b }); if (Math.abs(i - u0) < 2) first.push(p) }
    for (let i = 0; i < m.film; i++) { const pr = i % 16 == 0 ? 15 : i % 4 == 0 ? 40 : 60; blob(this.url(`film/${String(i).padStart(4, '0')}.webp`), pr + i / m.film * 10).then(b => { this.frames[i] = b; if (i % 4 === 0 || i === m.film - 1) this.small(i, b) }) }
    for (let i = 0; i < m.back.n; i++) image(this.url(`back/${String(i).padStart(2, '0')}.webp`), 80 + (i % 4 ? 5 : 0)).then(b => { this.backs[i] = b })
    image(this.url('back/matcap.webp'), 79).then(b => { gl.up(this.tm, b); this.matcap = true })
    if (m.flow) blob(this.url('film/flow.bin'), 14).then(b => b.arrayBuffer()).then(b => { this.flow = new Uint8Array(b) })
    if (m.loop) image(this.url('film/loop.webp'), 45).then(b => { const t = gl.tex(); gl.up(t, b); this.tl = t })
    await Promise.all(first); this.ready = true
  }
  nearest<X>(a: (X | undefined | null)[], i: number, wrap = false) { const n = a.length; if (a[i]) return i; for (let d = 1; d < n; d++) { const p = wrap ? mod(i - d, n) : i - d, q = wrap ? (i + d) % n : i + d; if (p >= 0 && a[p]) return p; if (q < n && a[q]) return q } return -1 }
  hero(ang: number[], u: number, view: number[]) {
    const m = this.meta, n = m.cam.plates, x = clamp(u) * (n - 1), i0 = Math.min(n - 2, Math.floor(x))
    ;[i0, i0 + 1].forEach((i, j) => { const slot = i & 1, k = this.nearest(this.plates, i); if (k >= 0 && this.tk[slot] !== k) { gl.up(this.tp[slot], this.plates[k]!); this.tk[slot] = k } })
    const lo = i0 & 1, tex: Record<string, WebGLTexture> = { a: this.tp[lo], b: this.tp[1 - lo] }, rc: number[] = [], da: number[] = [], sc: number[] = [], hm: number[] = []
    HANDS.forEach((h, j) => { const N = m.cam.steps[h], s = 360 / N, f = mod(ang[j], 360) / s, a = Math.floor(f); hm.push(f - a)
      const [cols, rows] = m.atlas[h]
      ;[a, a + 1].forEach((raw, q) => { const k = mod(raw, N), kk = this.nearest(this.sprites[h], k, true), slot = j * 2 + q; if (this.hk[slot] !== kk) { const o = j * 2 + 1 - q; if (this.hk[o] === kk) { [this.th[slot], this.th[o]] = [this.th[o], this.th[slot]]; [this.hk[slot], this.hk[o]] = [this.hk[o], this.hk[slot]] } else { gl.up(this.th[slot], this.sprites[h][kk]!, true); this.hk[slot] = kk } }
        rc.push(...m.crop[h][this.hk[slot]]); let dd = (mod(ang[j], 360) - this.hk[slot] * s) % 360; if (dd > 180) dd -= 360; if (dd < -180) dd += 360; da.push(dd * Math.PI / 180); sc.push((this.hk[slot] % cols) / cols, Math.floor(this.hk[slot] / cols) / rows, 1 / cols, 1 / rows) }) })
    for (let i = 0; i < 6; i++) tex['h' + i] = this.th[i]; for (let i = 0; i < 3; i++) tex['w' + i] = this.tw[i]
    gl.use('hero', view, tex, { ...cam(m.cam), m: x - i0, hz: HZ, sd: [.004, .004] }, { 'rc[0]': [4, rc], 'da[0]': [1, da], 'sc[0]': [4, sc], 'hm[0]': [1, hm] })
  }
  /** every fourth picture stays ready at half size, so a fast scroll in either direction always has something true to show */
  low = new Map<number, ImageBitmap>(); lq: (() => Promise<void>)[] = []; lb = 0
  small(i: number, b: Blob) { this.lq.push(async () => { const w = this.k === 'land' ? 800 : 416; this.low.set(i, await createImageBitmap(b, { resizeWidth: w, resizeQuality: 'medium' })) }); this.lrun() }
  lrun() { while (this.lb < 2 && this.lq.length) { this.lb++; this.lq.shift()!().catch(() => {}).finally(() => { this.lb--; this.lrun() }) } }
  lastX = 0; pace = 0
  want(i: number, dir: number) { // keep a window of decoded frames around the playhead
    const n = this.meta.film; for (const [k, b] of this.dec) if (Math.abs(k - i) > 34) { b?.close(); this.dec.delete(k) }
    let live = 0; for (const b of this.dec.values()) if (b === null) live++
    for (let d = 0; d < 26 && live < 5; d++) for (const k of d ? [i + d * dir, d < 9 ? i - d * dir : -1] : [i]) { const f = this.frames[k]; if (k >= 0 && k < n && f && !this.dec.has(k)) { this.dec.set(k, null); live++; createImageBitmap(f).then(b => { if (this.dec.has(k)) this.dec.set(k, b); else b.close() }) } }
  }
  tl = 0 as unknown as WebGLTexture
  swing(now: number, on: number, view: number[]) { const l = this.meta.loop!, f = now / 1000 * l.n / .8 % l.n, a = Math.floor(f); gl.use('loop', view, { a: this.tl }, { rc: l.rect, k0: a, k1: (a + 1) % l.n, m: 0, on }, {}, true) }
  fb = [gl.tex(), gl.tex()]; fbk = [-1, -1]; ff = gl.tex(); ffk = -1; flow?: Uint8Array
  film(t: number, dir: number, view: number[]) {
    const m = this.meta, n = m.film, x = clamp(t) * (n - 1), c = Math.round(x), i = Math.abs(x - c) < .03 || still ? Math.min(c, n - 2) : Math.min(n - 2, Math.floor(x)), f = Math.abs(x - c) < .03 || still ? c - i : x - i, q = m.flow; this.pace = this.pace * .7 + Math.abs(x - this.lastX) * .3; this.lastX = x; if (this.pace < 2.2 || this.low.size < 8) this.want(c, dir)
    const have = (k: number) => this.fbk[k & 1] === k || !!this.dec.get(k), put = (k: number) => { if (this.fbk[k & 1] !== k) { gl.up(this.fb[k & 1], this.dec.get(k)!); this.fbk[k & 1] = k } }
    if (this.flow && q && have(i) && have(i + 1)) {
      put(i); put(i + 1); if (this.ffk !== i) { const z = q.w * q.h * 2; gl.field(this.ff, q.w, q.h, this.flow.subarray(i * z, i * z + z)); this.ffk = i }
      gl.use('flow', view, { a: this.fb[i & 1], b: this.fb[1 - (i & 1)], fl: this.ff }, { m: f, sc: q.scale[i] }); this.fk = -1; this.shown = x; this.at = f === 0 ? i : f === 1 ? i + 1 : -1; return true
    }
    let near = -1; for (const k of this.low.keys()) if (near < 0 || Math.abs(k - x) < Math.abs(near - x)) near = k
    let best = -1; for (const [k, b] of this.dec) if (b && (best < 0 || Math.abs(k - c) < Math.abs(best - c))) best = k
    const useLow = near >= 0 && (best < 0 || Math.abs(near - x) < Math.abs(best - x) - .5), pic = useLow ? near : best
    if (pic >= 0 && pic !== this.fk && (this.fk < 0 || Math.abs(pic - x) < Math.abs(this.fk - x))) { gl.up(this.tf, (useLow ? this.low : this.dec).get(pic)!); this.fk = pic }
    this.at = this.shown = this.fk; if (this.fk < 0) return false; gl.use('plain', view, { a: this.tf }); return true
  }
  at = -1; shown = -1
  back(phi: number, on: number, view: number[]) {
    const N = this.meta.back.n, f = mod(phi, 360) / 360 * N, a = Math.floor(f), ks = [a % N, (a + 1) % N]; if (!this.backs.some(Boolean)) return false
    ks.forEach((k, j) => { const q = this.nearest(this.backs, k, true); if (this.bk[j] !== q) { if (this.bk[1 - j] === q) { this.tb.reverse(); this.bk.reverse() } else { gl.up(this.tb[j], this.backs[q]!); this.bk[j] = q } } })
    gl.use('back', view, { a: this.tb[0], b: this.tb[1], mc: this.tm, tx: this.tx }, { ...cam(this.meta.back), m: f - a, f0: ks[0], f1: ks[1], nf: N, on: this.matcap ? on : 0 }); return true
  }
  async choose(now = false) {
    const u = this.url(`cfg/${pick.metal}_${pick.dial}_${pick.strap}.webp`); if (u === this.cwant) return; this.cwant = u
    const b = await image(u, 0); if (this.cwant !== u) return
    ;[this.ca, this.cb] = [this.cb, this.ca]; gl.up(this.cb, b); this.cw = now || !this.cu || still ? 1 : 0; this.cu = u; this.ct0 = performance.now(); wake()
    if (now) for (const k in OPT) for (const v of OPT[k as keyof typeof OPT]) { const p = { ...pick, [k]: v }; blob(this.url(`cfg/${p.metal}_${p.dial}_${p.strap}.webp`), 90) }
  }
  cfg(e: number, view: number[]) { if (!this.cu) return; if (this.cw < 1) this.cw = clamp((performance.now() - this.ct0) / 1150); gl.use('cfg', view, { a: this.ca, b: this.cb }, { w: this.cw < 1 ? ease(this.cw) : 1, e }, {}, true) }
}
const OPT = { dial: ['lapis', 'nile', 'ivory', 'black'], metal: ['steel', 'gold'], strap: ['tan', 'brown', 'black'] } as const
let S = new Scene(set)

// ---------- time: 18,000 beats an hour, so the seconds hand moves in fifths
function angles(d: Date, sm = true): number[] {
  const ms = d.getMilliseconds() / 1000, b = ms * 5, f = b % 1, beat = (Math.floor(b) + (sm ? 1 - Math.exp(-f * 13) * Math.cos(f * 15) : 0)) / 5
  const s = d.getSeconds() + (still ? 0 : beat), m = d.getMinutes() + d.getSeconds() / 60 + ms / 60, h = d.getHours() % 12 + m / 60; return [h * 30, m * 6, s * 6]
}
const POSE = [304, 51.7, 222], turnTo = (a: number, b: number, t: number) => a + (mod(b - a + 180, 360) - 180) * t

// ---------- layout
let W = 0, H = 0, tops = { film: 0, name: 0, choose: 0, order: 0 }, sy = scrollY, dir = 1
function layout() {
  W = innerWidth; H = innerHeight; const c = gl.c, d = Math.min(devicePixelRatio || 1, 2, 2200 / Math.max(W, H)); c.width = Math.round(W * d); c.height = Math.round(H * d); g.viewport(0, 0, c.width, c.height)
  for (const k in tops) tops[k as keyof typeof tops] = $('#' + k).getBoundingClientRect().top + scrollY
  const want = portrait() ? 'port' : 'land'; if (want !== set) { set = want; S = new Scene(set); start() } wake()
}
const stageH = () => $('#stage').getBoundingClientRect().height || H
function view(aspect: number, off = -.07): number[] { const a = W / stageH(); return a > aspect ? [1, aspect / a, 0, 0] : [a / aspect, 1, aspect > 1 ? clamp(set === 'land' ? off : 0, -(1 - a / aspect) / 2, (1 - a / aspect) / 2) : 0, 0] }

// ---------- the light on the case back
let backOff = -.07
let phi = 62, phiT = 62, held = 0
const light = (e: PointerEvent) => { px = e.clientX / W; pT = performance.now(); if (zone !== 'name') return; const r = backCentre(); phiT = -Math.atan2(-(e.clientY - r[1]), e.clientX - r[0]) * 180 / Math.PI + 90; held = pT; wake() }
addEventListener('pointermove', light, { passive: true }); addEventListener('pointerdown', light, { passive: true })
let px = .3, pT = -1e9, zone = 'hero'
function backCentre() { if (!S.meta) return [W / 2, H / 2]; const c = S.meta.back, d = [0, 0, -5.25].map((v, i) => v - c.pos[i]), dot = (a: number[]) => a[0] * d[0] + a[1] * d[1] + a[2] * d[2], w = dot(c.fwd), u = dot(c.right) / w / c.tan * .5 + .5, v = .5 - dot(c.up) / w / (c.tan / c.aspect) * .5, q = view(c.aspect, backOff); return [((u - .5 - q[2]) / q[0] + .5) * W, ((v - .5 - q[3]) / q[1] + .5) * stageH()] }

// ---------- frame
let rest = 0, glide = 0, swing = 0, tt = 0, raf = 0, last = 0, born = 0, u = .3
function wake() { if (!raf) raf = requestAnimationFrame(frame) }
const caps = [...document.querySelectorAll<HTMLElement>('.cap')]
function frame(now: number) {
  raf = requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000 || .016); last = now
  const y = scrollY; if (Math.abs(y - sy) > H * 3) sy = y; const p0 = sy; sy += (y - sy) * (still ? 1 : 1 - Math.exp(-dt * 11)); if (Math.abs(y - sy) < .4) sy = y; if (Math.abs(sy - p0) > .2) dir = sy > p0 ? 1 : -1
  if (!S.ready) return; const m = S.meta
  const y0 = H * .32, end = tops.name, rew = clamp(sy / y0), t = still ? [0, .17, .25, .46, .61, .8, 1][Math.floor(clamp((sy - y0) / (end - y0)) * 6.01)] : clamp((sy - y0) / (end - y0 - H * .15)), enter = ease((sy - (tops.choose - H * .92)) / (H * .86))
  if (!born) { born = now; document.documentElement.classList.add('live') }
  zone = sy < y0 ? 'hero' : sy < end - H * .15 ? 'film' : enter < .5 ? 'name' : 'choose'
  let ok = true
  if (sy < y0) {
    const live = angles(new Date()), k = still ? 1 : ease((now - born) / 2100), spin = [POSE[0], POSE[1], POSE[2]].map((a, i) => a + (mod(live[i] - a, 360) + (i === 1 ? 360 : 0)) * k), r = ease(rew * 1.15)
    const auto = .5 - .5 * Math.cos((now - born) / 1000 * .62 + 1.1), byHand = now - pT < 2600 ? px : auto, want = still ? .27 : byHand; u += (want - u) * (1 - Math.exp(-dt * 2.4)); const ul = u + (.273 - u) * r
    S.hero(spin.map((a, i) => turnTo(a, POSE[i], r)), ul, view(m.cam.aspect)); S.want(0, 1)
  } else if (t < 1 && enter <= 0) {
    // at rest near the open pose the picture settles on one frame and the balance swings
    const l = m.loop, f = t * (m.film - 1), near = !still && l && S.tl && Math.abs(f - l.frame) < m.film * .055 && Math.abs(y - sy) < 1; rest = near ? rest + dt : 0
    glide += ((near && rest > .25 ? l!.frame - f : 0) - glide) * (1 - Math.exp(-dt * (near ? 5 : 14))); tt = t + glide / (m.film - 1)
    ok = S.film(tt, dir, view(m.aspect.film)); swing = near && S.at === l!.frame ? Math.min(1, swing + dt * 4) : 0; if (swing) S.swing(now, swing, view(m.aspect.film))
  } else {
    if (now - held > 3500 && !still) phiT += dt * 16; const onn = ease((sy - (end - H * .15)) / (H * .22)); phi += (mod(phiT - phi + 180, 360) - 180) * (1 - Math.exp(-dt * 6)); if (onn <= 0) phi = phiT = 62
    backOff = -.07 + .045 * onn
    if (enter < 1) ok = S.back(onn > 0 ? phi : 62, onn, view(m.back.aspect, backOff)) || S.film(1, 1, view(m.aspect.film)); if (enter < 1) S.want(m.film - 1, -1); if (enter > 0) S.cfg(enter, view(m.aspect.cfg, .035))
  }
  if (sy < y0 || t >= 1) tt = t
  if (zone === 'choose') placeFace()
  if (zone === 'name') { const [x, y] = backCentre(); pad.style.transform = `translate(${Math.round(x)}px,${Math.round(y)}px) translate(-50%,-50%)` }
  if (!ok) S.film(t, dir, view(m.aspect.film))
  for (const c of caps) { const [a, b] = c.dataset[set]!.split(',').map(Number), o = sy < y0 ? 0 : clamp(Math.min((t - a) / .012, (b - t) / .012)); c.style.opacity = String(o); c.style.transform = `translateY(${(1 - o) * (t < (a + b) / 2 ? 18 : -18)}px)`; c.style.visibility = o ? 'visible' : 'hidden' }
  for (const p of panels) { const o = 1 - ease((Math.abs(p.parentElement!.getBoundingClientRect().top) / H - .04) / .4); p.style.opacity = String(Math.max(.004, o)) }
  hero.style.opacity = String(1 - ease(sy / (H * .3))); labels(tt, m); head.classList.toggle('dim', zone === 'film' && t > .02 && t < .97)
}
const panels = [...document.querySelectorAll<HTMLElement>('.panel')], hero = $('.say'), pad = $('#pad'), head = $('header'), LB = $('#labels'); let lk = ''
function labels(t: number, m: Meta) {
  const o = clamp(Math.min((t - .56) / .02, (.68 - t) / .02)); LB.style.opacity = String(o); if (!o) return
  const fs = Object.keys(m.labels).map(Number), f = Math.round(t * (m.film - 1)); let k = fs[0]; for (const x of fs) if (Math.abs(x - f) < Math.abs(k - f)) k = x
  const v = view(m.aspect.film), P = m.labels[k], key = set + lang + Object.keys(P).join(); if (key !== lk) { lk = key; LB.innerHTML = Object.keys(P).map(n => `<span><i></i><b>${T[lang]['p_' + n]}</b></span>`).join('') }
  Object.values(P).forEach(([x, y], i) => { const X = ((x - .5 - v[2]) / v[0] + .5) * W, Y = ((y - .5 - v[3]) / v[1] + .5) * H, e = LB.children[i] as HTMLElement, line = e.firstElementChild as HTMLElement, tx = e.lastElementChild as HTMLElement
    if (set === 'land') { const last = i === LB.children.length - 1, up = i % 2 === 0 && !last, Y0 = last ? H * .69 : Y, Y2 = up ? H * .17 : H * .84; e.style.transform = `translate(${X}px,0)`; line.style.cssText = `top:${Math.min(Y0, Y2)}px;height:${Math.max(0, up ? Y0 - Y2 : Y2 - Y0)}px;width:1px;left:0`; tx.style.cssText = `left:0;right:auto;top:${up ? Y2 - 34 : Y2 + 8}px;transform:translateX(-50%)` }
    else { const r = i % 2 === 0, X2 = r ? W - 18 : 18; e.style.transform = `translate(0,${Y}px)`; line.style.cssText = `left:${Math.min(X, X2)}px;width:${Math.max(0, r ? X2 - X : X - X2)}px;height:1px;top:0`; tx.style.cssText = `top:${i === LB.children.length - 1 ? 7 : -27}px;${r ? 'right:18px' : 'left:18px'}`; e.style.width = '100%' } })
}

// ---------- the magnifier: a second, larger drawing of the watch face follows the pointer
const face = $('#face'), lens = $('#lens'), glass = lens.firstElementChild as HTMLElement, beat = new Beat(); let lensOn = false, lensU = ''
function faceBox() { // the bezel circle in pixels, from the camera the choices were drawn with
  const r = S.meta?.loupe; if (!r) return null; const v = view(S.meta.aspect.cfg, .035), h = stageH(), x = ((r[0] - .5 - v[2]) / v[0] + .5) * W, y = ((r[1] - .5 - v[3]) / v[1] + .5) * h; return [x, y, r[2] / v[0] * W, r[3] / v[1] * h]
}
function placeFace() { const b = faceBox(); if (b) face.style.cssText = `left:${b[0]}px;top:${b[1]}px;width:${b[2]}px;height:${b[3]}px` }
async function look(e: PointerEvent) {
  const b = faceBox(); if (!b || zone !== 'choose') return hide(); const d = lens.offsetWidth, f = Math.max(2, Math.min(2.9, (set === 'land' ? 1500 : 1400) / b[2] * 1.15)), pin = face.parentElement!.getBoundingClientRect(), x = e.clientX - pin.left, y = e.clientY - pin.top, up = e.pointerType === 'touch' ? d * .72 : 0
  const u = S.url(`cfg/loupe_${pick.metal}_${pick.dial}.webp`); if (u !== lensU) { lensU = u; const q = await blob(u, 0); if (lensU !== u) return; const o = glass.dataset.u; glass.dataset.u = URL.createObjectURL(q); glass.style.backgroundImage = `url(${glass.dataset.u})`; if (o) setTimeout(() => URL.revokeObjectURL(o), 500) }
  lens.style.transform = `translate(${x - d / 2}px,${y - d / 2 - up}px)`; glass.style.backgroundSize = `${b[2] * f}px ${b[3] * f}px`; glass.style.backgroundPosition = `${d / 2 - (x - b[0]) * f}px ${d / 2 - (y - b[1]) * f}px`; if (lensOn) { lens.classList.add('on'); document.body.classList.add('looking') }
}
const hide = () => { lensOn = false; lens.classList.remove('on'); document.body.classList.remove('looking') }
face.addEventListener('pointerenter', e => { lensOn = true; look(e) }); face.addEventListener('pointerdown', e => { lensOn = true; look(e) }); face.addEventListener('pointermove', look)
for (const n of ['pointerleave', 'pointercancel']) face.addEventListener(n, hide); face.addEventListener('pointerup', e => { if (e.pointerType === 'touch') hide() }); addEventListener('scroll', hide, { passive: true })
$('#tick').addEventListener('click', () => { beat.toggle(); $('#tick').setAttribute('aria-pressed', String(beat.on)); $('#tick').textContent = tx(beat.on ? 'tock' : 'tick') })

// ---------- words, choices, order
const num = (n: number) => new Intl.NumberFormat(lang === 'ar' ? 'ar-EG' : 'en-EG').format(n), tx = (k: string) => T[lang][k], sname = (v: string) => tx(v === 'black' ? 'sblack' : v)
function words() {
  document.documentElement.lang = lang; document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr'; document.title = tx('title')
  document.querySelectorAll<HTMLElement>('[data-t]').forEach(e => { e.textContent = tx(e.dataset.t!) }); document.querySelectorAll<HTMLElement>('[data-la]').forEach(e => e.setAttribute('aria-label', tx(e.dataset.la!)))
  const b = $('#lang'); b.textContent = tx('lang'); b.lang = lang === 'ar' ? 'en' : 'ar'; if (!touchedName) { name = tx('name0'); $<HTMLInputElement>('#engrave').value = name; cut() } options(); summary(); clock(); lk = ''; $('#tick').textContent = tx(beat.on ? 'tock' : 'tick'); $('#lensP').textContent = tx(matchMedia('(hover:hover)').matches ? 'lens' : 'lensT')
}
function options() { for (const k of ['dial', 'metal', 'strap'] as const) { const f = $('#o-' + k), foc = document.activeElement?.id; f.querySelectorAll('label').forEach(e => e.remove()); for (const v of OPT[k]) { const l = document.createElement('label'); l.className = `sw ${k}-${v}`; l.innerHTML = `<input type="radio" name="${k}" id="${k}-${v}" ${pick[k] === v ? 'checked' : ''}><i></i><span>${k === 'strap' ? sname(v) : tx(v)}</span>`; l.firstElementChild!.addEventListener('change', () => { (pick as Record<string, string>)[k] = v; S.choose(); summary() }); f.append(l) } if (foc?.startsWith(k + '-')) document.getElementById(foc)?.focus() } }
function summary() { $('#sum').textContent = tx('sumOf').replace('{dial}', tx('s_' + pick.dial)); $('#sum2').textContent = tx('sum2').replace('{metal}', tx('s_' + pick.metal)).replace('{strap}', tx('s_' + (pick.strap === 'black' ? 'sblack' : pick.strap))) + (name.trim() ? '\n' + tx('sum3').replace('{name}', name.trim()) : ''); $('#price').textContent = `${num(PRICE[pick.metal])} ${tx('cur')}` }
function cut() { document.fonts.load('700 40px "Aref Ruqaa"', name || 'ا').then(() => { gl.up(S.tx, engraving(name)); wake() }) }
function clock() { const d = new Date(); $('#clock').textContent = new Intl.DateTimeFormat(lang === 'ar' ? 'ar-EG' : 'en-GB', { hour: 'numeric', minute: '2-digit', hour12: lang === 'ar' }).format(d).replace(/\s?[صم]$/, '') }
$('#engrave').addEventListener('input', e => { name = (e.target as HTMLInputElement).value; touchedName = true; cut(); summary() })
$('#engrave').addEventListener('keydown', e => { if (e.key === 'Enter') (e.target as HTMLElement).blur() })
$('#lang').addEventListener('click', () => { lang = lang === 'ar' ? 'en' : 'ar'; localStorage.setItem('suhail-lang', lang); words(); layout() })
const dlg = $<HTMLDialogElement>('#done')
$('#buy').addEventListener('click', async () => {
  const c = $<HTMLCanvasElement>('#slipimg'), x = c.getContext('2d')!, b = await image(S.cwant, 0), land = set === 'land', w = b.width * (land ? .62 : 1), h = w * c.height / c.width
  x.drawImage(b, land ? b.width * .05 : 0, land ? (b.height - h) * .5 : b.height * .25 - h / 2, w, h, 0, 0, c.width, c.height)
  $('#slip').innerHTML = ''; for (const [a, v] of [[tx('dial'), tx(pick.dial)], [tx('metal'), tx(pick.metal)], [tx('strap'), sname(pick.strap)], [tx('engraved'), name.trim() || tx('none')], [tx('price'), $('#price').textContent!]]) { const r = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = a; dd.textContent = v; if (a === tx('engraved')) dd.className = 'cut'; r.append(dt, dd); $('#slip').append(r) }
  dlg.showModal()
})
$('#close').addEventListener('click', () => dlg.close()); dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close() })
document.querySelectorAll<HTMLAnchorElement>('header a').forEach(a => a.addEventListener('click', e => { e.preventDefault(); const k = a.getAttribute('href')!.slice(1), t = k === 'top' ? 0 : tops[k as 'name'] + (k === 'name' ? H * .3 : 2); sy = Math.abs(t - scrollY) > H * 2 ? t : sy; scrollTo({ top: t }) }))
async function start() { const s = S; cut(); await s.load(); if (s === S) { s.choose(true); cut(); wake() } }
requestAnimationFrame(() => gl.warm())
{ // paint the swatches once, unseen, while the still picture is up: the browser's first draw of them costs a few frames
  const w = document.createElement('div'); w.setAttribute('aria-hidden', 'true'); w.className = 'warm'
  w.innerHTML = ['dial-lapis', 'metal-steel', 'metal-gold'].map((c, i) => `<span class="sw ${c}"><i${i < 2 ? ' class="on"' : ''}></i></span>`).join(''); document.body.append(w); setTimeout(() => w.remove(), 1500)
}
addEventListener('resize', layout); setInterval(clock, 1000); document.addEventListener('visibilitychange', () => { beat.hush(document.hidden); if (document.hidden) { cancelAnimationFrame(raf); raf = 0 } else wake() })
words(); layout(); start(); document.fonts.ready.then(layout)
Object.assign(window, { suhail: { get at() { return { zone, sy, y: scrollY, dir, want: tt * ((S.meta?.film || 1) - 1), shown: S.shown, dec: S.dec.size } } } })
