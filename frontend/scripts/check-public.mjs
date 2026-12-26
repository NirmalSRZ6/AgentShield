import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'

const root = 'dist-public/assets'
const files = readdirSync(root)
const bundles = files.filter((f) => f.endsWith('.js'))
assert.equal(bundles.length, 1)
assert.ok(!files.some((f) => f.endsWith('.map')))
const js = readFileSync(root + '/' + bundles[0], 'utf8')
assert.match(js, /Start simulation/)
assert.match(js, /\/api\/session/)
assert.doesNotMatch(
  js,
  /Operator sign-in|Ollama|qwen3-vl|Operator code|Local workspace|11434|type:"file"/i,
)
console.log(
  'Public demo entry verified. No operator, model or upload controls.',
)
