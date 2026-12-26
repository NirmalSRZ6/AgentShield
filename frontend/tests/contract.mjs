import assert from 'node:assert/strict'
import { client } from '../src/api.ts'
const { json } = client(process.env.CODE, 'demo', process.env.ORIGIN)
const a = await json('agents', { name: 'Atlas' })
const task = { agent: a.id, scenario: 'read' }
const result = await json('run', task)
assert.equal(result.decision, 'ALLOW')
assert.equal((await json('state')).events.at(-1).id, result.id)
const blocked = await json('run', { ...task, scenario: 'inject' })
assert.equal(blocked.decision, 'BLOCK')
assert.ok(blocked.findings.some((f) => f.rule === 'AS02'))
const analyst = await json('agents', {
  name: 'Delta',
  role: 'Security Analyst',
})
const update = await json('run', { agent: analyst.id, scenario: 'update' })
assert.equal(update.decision, 'REQUIRE APPROVAL')
const { approvals } = await json('state')
await json('reviews/' + approvals[0].id, { action: 'approve' })
assert.equal((await json('state')).ticket, 'Reviewed')
assert.ok(
  (await json('mcp', { text: '{"mcpServers":{"sample":{}}}' })).findings.length,
)
assert.equal((await json('verify')).ok, true)
const report = await json('reports/preview', {})
assert.equal(report.statistics.blocked, 1)
assert.equal(report.statistics.approved, 1)
assert.equal(
  (await json('incidents/' + report.incidents[0].id + '/replay'))[0].id,
  blocked.id,
)
