import test from 'node:test'
import assert from 'node:assert/strict'
import { metrics, filterEvents, utc } from '../src/metrics.ts'
import { client } from '../src/api.ts'
const events = [
  {
    kind: 'request',
    name: 'Atlas',
    severity: 'Low',
    decision: 'ALLOW',
    session: 'A1',
  },
  {
    kind: 'request',
    name: 'Beacon',
    severity: 'Critical',
    decision: 'BLOCK',
    findings: [{ category: 'Prompt injection' }],
  },
  { kind: 'approved', severity: 'High', decision: 'ALLOW' },
]
test('counts real requests separately from review events', () => {
  const m = metrics({
    events,
    agents: [{ active: true }, { active: false }],
    approvals: [{ status: 'pending' }, { status: 'expired' }],
  })
  assert.equal(m.requests.length, 2)
  assert.deepEqual(m.counts, [1, 0, 0, 1])
  assert.equal(m.active, 1)
  assert.equal(m.pending, 1)
  assert.equal(m.blocked, 1)
})
test('filters by findings, session, severity and decision', () => {
  assert.equal(filterEvents(events, 'injection', 'BLOCK', 'Critical').length, 1)
  assert.equal(filterEvents(events, 'a1', 'ALLOW', 'Low').length, 1)
  assert.equal(filterEvents(events, 'a1', 'BLOCK', '').length, 0)
})
test('renders UTC time without converting to browser timezone', () => {
  assert.equal(utc('2026-01-01T23:14:09.001+00:00'), '2026-01-01 23:14:09 UTC')
})
test('handles API failures without displaying raw error bodies', async (t) => {
  t.mock.method(
    globalThis,
    'fetch',
    async () => new Response('private fixture', { status: 500 }),
  )
  await assert.rejects(
    client('test', 'local').json('state'),
    /Request failed \(500\)/,
  )
})
