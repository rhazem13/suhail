// text → V-cut: rg = slope direction and strength, b = depth, a = coverage
const W = 1536, H = 768, MAX = 80
const cv = document.createElement('canvas'); cv.width = W; cv.height = H
const cx = cv.getContext('2d', { willReadFrequently: true })!
export function engraving(text: string): ImageData {
  cx.clearRect(0, 0, W, H); cx.fillStyle = '#fff'; cx.textAlign = 'center'; cx.textBaseline = 'alphabetic'
  const ar = /[\u0600-\u06ff]/.test(text); cx.direction = ar ? 'rtl' : 'ltr'
  let s = 460; const f = () => cx.font = `700 ${s}px "Aref Ruqaa", serif`
  f(); let m = cx.measureText(text)
  const w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight, h = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent
  if (text.trim()) { s *= Math.min(1, 1330 / w, 560 / h); f(); m = cx.measureText(text) }
  cx.fillText(text, W / 2 + (m.actualBoundingBoxLeft - m.actualBoundingBoxRight) / 2, H / 2 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2)
  const src = cx.getImageData(0, 0, W, H).data, INF = 1e6, d = new Float32Array(W * H)
  for (let i = 0; i < d.length; i++) { const a = src[i * 4 + 3] / 255; d[i] = a <= .5 ? 0 : a < 1 ? (a - .5) ** 2 : INF }
  edt(d); let e = new Float32Array(W * H)
  for (let i = 0; i < d.length; i++) e[i] = Math.min(MAX, Math.sqrt(d[i]))
  for (let k = 0; k < 5; k++) e = blur(e); const out = new ImageData(W, H), o = out.data
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    const i = y * W + x, a = src[i * 4 + 3]; if (!a) { o[i * 4] = o[i * 4 + 1] = 128; continue }
    const gx = (e[i + 1] - e[i - 1]) / 2, gy = (e[i + W] - e[i - W]) / 2
    o[i * 4] = 128 + gx * 92; o[i * 4 + 1] = 128 - gy * 92; o[i * 4 + 2] = Math.min(1, e[i] / 46) * 255; o[i * 4 + 3] = a
  }
  return out
}
function blur(a: Float32Array) { const b = new Float32Array(a.length); for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) { const i = y * W + x; b[i] = (a[i] * 4 + (a[i - 1] + a[i + 1] + a[i - W] + a[i + W]) * 2 + a[i - W - 1] + a[i - W + 1] + a[i + W - 1] + a[i + W + 1]) / 16 } return b }
function edt(d: Float32Array) { // Felzenszwalb & Huttenlocher
  const n = Math.max(W, H), f = new Float32Array(n), v = new Int32Array(n), z = new Float32Array(n + 1)
  const line = (o: number, st: number, len: number) => {
    let any = false; for (let q = 0; q < len; q++) { f[q] = d[o + q * st]; if (f[q] > 0) any = true } if (!any) return
    let k = 0; v[0] = 0; z[0] = -1e20; z[1] = 1e20
    for (let q = 1; q < len; q++) { let s; do { const r = v[k]; s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r) } while (s <= z[k] && --k > -1); k++; v[k] = q; z[k] = s; z[k + 1] = 1e20 }
    k = 0; for (let q = 0; q < len; q++) { while (z[k + 1] < q) k++; const r = v[k]; d[o + q * st] = (q - r) ** 2 + f[r] }
  }
  for (let x = 0; x < W; x++) line(x, W, H); for (let y = 0; y < H; y++) line(y * W, 1, W)
}
