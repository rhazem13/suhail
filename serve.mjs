// serves dist on http://127.0.0.1:4863
import { createServer } from 'node:http'
import { createReadStream, statSync } from 'node:fs'
import { extname, join, normalize, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
const root = fileURLToPath(new URL('./dist', import.meta.url)), port = +(process.env.PORT || 4863)
const type = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.avif': 'image/avif', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.bin': 'application/octet-stream', '.png': 'image/png' }
createServer((q, r) => {
  let p; try { p = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)) } catch { r.writeHead(400).end(); return }
  const f = join(root, p.endsWith(sep) ? p + 'index.html' : p)
  let s; try { s = statSync(f) } catch {}
  if (!f.startsWith(root) || !s?.isFile()) { r.writeHead(404, { 'content-type': 'text/plain' }).end('404'); return }
  r.writeHead(200, { 'content-type': type[extname(f)] || 'application/octet-stream', 'content-length': s.size, 'cache-control': f.includes(sep + 'assets' + sep) ? 'public, max-age=31536000, immutable' : 'no-cache' })
  q.method === 'HEAD' ? r.end() : createReadStream(f).pipe(r)
}).listen(port, '127.0.0.1', () => console.log(`http://127.0.0.1:${port}`))
