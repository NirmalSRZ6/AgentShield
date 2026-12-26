import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative } from 'node:path'

const root = 'dist-demo/'
const expected = new Set([
  'index.html',
  'assets/index.js',
  'assets/index.css',
  'assets/shield.svg',
  'assets/licenses.txt',
])
for (const f of readdirSync(root, { recursive: true, withFileTypes: true })) {
  const path = join(f.parentPath, f.name)
  const name = relative(root, path).replaceAll('\\', '/')
  if (name === 'assets' && f.isDirectory()) continue
  assert.ok(f.isFile(), `Unexpected entry: ${name}`)
  const key = name.replace(
    /^(assets\/(?:index|shield))-[\w-]+(\.(?:css|js|svg))$/,
    '$1$2',
  )
  assert.ok(expected.delete(key), `Unexpected or duplicate file: ${name}`)
  const body = readFileSync(path, 'utf8')
  assert.doesNotMatch(
    body,
    /\/api\/|11434|localhost|127\.0\.0\.1|ollama|Bearer |operator code|localStorage|sessionStorage|indexedDB|document\.cookie|XMLHttpRequest|WebSocket|fetch\s*\(/i,
  )
}
assert.equal(expected.size, 0, `Missing files: ${[...expected].join(', ')}`)
const html = readFileSync(root + 'index.html', 'utf8')
assert.match(html, /connect-src 'none'/)
assert.doesNotMatch(html, /(src|href)="(?:https?:)?\/\//)
console.log(
  'Public artifact checked. Only five static files, no operator or model client markers.',
)
