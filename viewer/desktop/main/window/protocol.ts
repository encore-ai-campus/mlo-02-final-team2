import { readFile } from 'node:fs/promises'
import path from 'node:path'
import { net, protocol } from 'electron'
import type { Originals } from '../services/original'

export const HOST = 'viewongi'
const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2',
}
const CSP = [
  "default-src 'none'", "script-src 'self'", "style-src 'self' 'unsafe-inline'", "font-src 'self'", "img-src 'self' data: blob:",
  "media-src 'self'", "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'",
].join('; ')
const notFound = () => new Response(null, { status: 404 })

/** app 준비 전에 불러야 한다. */
export function declareScheme(): void {
  protocol.registerSchemesAsPrivileged([{ scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }])
}

export function serveApp(root: string, originals: Originals, dev: string | undefined): void {
  protocol.handle('app', async (req) => {
    const url = new URL(req.url)
    if (url.host !== HOST || req.method !== 'GET') return notFound()
    if (url.pathname.startsWith('/clip/')) return originals.serve(url.pathname.slice(6), req.headers.get('range'))
    if (dev) return net.fetch(dev + url.pathname)
    const file = path.resolve(root, '.' + (url.pathname === '/' ? '/index.html' : decodeURIComponent(url.pathname)))
    if (!file.startsWith(root + path.sep)) return notFound()
    try {
      const headers = { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream', 'content-security-policy': CSP, 'x-content-type-options': 'nosniff' }
      return new Response(new Uint8Array(await readFile(file)), { headers })
    } catch {
      return notFound()
    }
  })
}
