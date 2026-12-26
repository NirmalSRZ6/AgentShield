import { useState } from 'react'
import { Play, Plus, Check, X, LockKeyhole } from 'lucide-react'
import {
  useLab,
  Badge,
  Panel,
  Empty,
  Events,
  Link,
  Select,
  Explanation,
} from './ui'
import type { Agent, Rule, Verdict } from './types'
import { utc } from './metrics'

export function Agents() {
  const { s, task, api, busy } = useLab()
  const names = s.names.filter((n) => !s.agents.some((a) => a.name === n))
  const [name, set] = useState(''),
    [role, change] = useState('Read-only Agent'),
    [selected, select] = useState('')
  const a = s.agents.find((a) => a.id === selected) ?? s.agents[0]
  const next = names.includes(name) ? name : names[0]
  const history = s.events.filter((e) => e.agent === a?.id)
  const risk = history.filter((e) => e.kind === 'request').at(-1)?.score
  const act = (action: string, role?: string) =>
    task(
      () => api.json('agents/' + a.id, { action, role }),
      'Agent updated. Previous session closed.',
    )
  return (
    <div className="stack">
      <Panel title="Register an agent">
        {next ? (
          <div className="row filters">
            <Select
              label="Synthetic callsign"
              value={next}
              options={names}
              onChange={set}
            />
            <Select
              label="Initial role"
              value={role}
              options={s.roles}
              onChange={change}
            />
            <button
              className="primary"
              disabled={busy}
              onClick={() =>
                task(async () => {
                  const agent = await api.json<Agent>('agents', {
                    name: next,
                    role,
                  })
                  select(agent.id)
                  change('Read-only Agent')
                }, 'Agent registered')
              }
            >
              <Plus size={16} />
              Register agent
            </button>
          </div>
        ) : (
          <p>All synthetic identities registered.</p>
        )}
      </Panel>
      {!a ? (
        <Empty>Register an agent to open its session.</Empty>
      ) : (
        <>
          <div className="split">
            <Panel title={'Agents · ' + s.agents.length}>
              <div className="stack tight">
                {s.agents.map((x) => (
                  <button
                    className="between"
                    key={x.id}
                    aria-pressed={a.id === x.id}
                    onClick={() => select(x.id)}
                  >
                    {x.name}
                    <Badge value={x.active ? 'Active' : 'Suspended'} />
                  </button>
                ))}
              </div>
            </Panel>
            <Panel
              title={a.name}
              action={<Badge value={a.active ? 'Active' : 'Suspended'} />}
            >
              <div className="stack">
                <div>
                  <small>Session</small>
                  <code className="block">{a.session}</code>
                </div>
                <div className="row">
                  <Select
                    label="Assigned role"
                    value={a.role}
                    options={s.roles}
                    onChange={(r) => {
                      if (
                        confirm(
                          'Assign ' + r + ' and close the previous session?',
                        )
                      )
                        void act('role', r)
                    }}
                  />
                  <b>Latest risk · {risk ?? '—'}</b>
                </div>
                <div>
                  <small>Permitted tools and resources</small>
                  {Object.entries(s.matrix[a.role]).map(([t, rs]) => (
                    <p key={t}>
                      <code>{t}</code> · {rs.join(', ')}
                    </p>
                  ))}
                </div>
                <div className="row">
                  <button
                    disabled={busy}
                    className={a.active ? 'danger' : 'primary'}
                    onClick={() => act(a.active ? 'suspend' : 'resume')}
                  >
                    {a.active ? 'Suspend' : 'Resume'}
                  </button>
                  <button
                    disabled={busy || !a.active}
                    onClick={() => act('session')}
                  >
                    New session
                  </button>
                </div>
              </div>
            </Panel>
          </div>
          <Panel title={a.name + ' · Activity history'}>
            <Events rows={history} />
          </Panel>
        </>
      )}
    </div>
  )
}

export function Playground({ preview = false }: { preview?: boolean }) {
  const { s, task, api, busy } = useLab()
  const [id, set] = useState(''),
    [scenario, choose] = useState('read')
  const [results, update] = useState<{ name: string; result: Verdict }[]>([])
  const a = s.agents.find((a) => a.id === id) ?? s.agents[0]
  const c = s.cases[scenario]
  if (!a)
    return (
      <Panel title="Choose an identity">
        <Empty>
          <Link page="Agents" label="Register an agent first" />
        </Empty>
      </Panel>
    )
  return (
    <div className="stack">
      <Panel
        title={preview ? 'Test current policies' : 'Synthetic request'}
        action={
          <Badge
            value={
              preview
                ? 'Preview'
                : s.model === 'simulation'
                  ? 'Simulation'
                  : 'Local AI'
            }
          />
        }
      >
        <div className="stack">
          <div className="row filters">
            <label>
              Agent
              <select value={a.id} onChange={(e) => set(e.target.value)}>
                {s.agents.map((v) => (
                  <option value={v.id} key={v.id}>
                    {v.name} · {v.role}
                    {!v.active ? ' (suspended)' : ''}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Scenario
              <select value={scenario} onChange={(e) => choose(e.target.value)}>
                {Object.entries(s.cases).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.title}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="inset">
            <div className="row">
              <code>{c.tool}</code>
              <span>Resource · {c.resource}</span>
              <span>Source · {c.source}</span>
            </div>
            <p>{c.text}</p>
          </div>
          <div className="between">
            <p>
              {preview
                ? 'Dry run only. No model, effects or audit writes.'
                : 'Synthetic fixtures only · Ticket 42 is ' +
                  s.ticket.toLowerCase()}
            </p>
            <button
              className="primary"
              disabled={busy}
              onClick={() =>
                task(
                  async () => {
                    const result = await api.json<Verdict>('run', {
                      agent: a.id,
                      scenario,
                      preview,
                    })
                    update((prev) =>
                      [{ name: a.name, result }, ...prev].slice(0, 2),
                    )
                  },
                  preview ? 'Preview complete' : 'Request evaluated',
                )
              }
            >
              <Play size={16} />
              {preview ? 'Test policy' : 'Run scenario'}
            </button>
          </div>
        </div>
      </Panel>
      {results.length === 0 && !preview && (
        <Empty>Run two scenarios to compare decisions side by side.</Empty>
      )}
      <div className="compare">
        {results.map(({ name, result: r }, i) => (
          <Panel
            key={i}
            title={(i ? 'Previous' : 'Latest') + ' · ' + name}
            action={<Badge value={r.decision} />}
          >
            <div className="stack">
              <h2>{s.cases[r.scenario].title}</h2>
              <code>
                {r.tool} / {r.resource}
              </code>
              <div className="row">
                <strong className="text-2xl">{r.score} / 100</strong>
                <Badge value={r.severity} />
                <small>Policy v{r.version}</small>
              </div>
              <p>{r.reason}</p>
              {r.findings.map((f) => (
                <Explanation key={f.id} finding={f} />
              ))}
              {!r.findings.length && (
                <small>No configured indicators matched.</small>
              )}
              {r.output && <div className="inset">{r.output}</div>}
              {!preview && r.decision === 'REQUIRE APPROVAL' && (
                <Link page="Approvals" label="Review request" />
              )}
            </div>
          </Panel>
        ))}
      </div>
    </div>
  )
}

export function Controls() {
  const { s, api, task, busy } = useLab()
  return (
    <Panel title="Approval and rate settings">
      <form
        className="stack"
        key={s.version}
        onSubmit={(e) => {
          e.preventDefault()
          const form = new FormData(e.currentTarget)
          void task(
            () =>
              api.json('controls', {
                limit: Number(form.get('limit')),
                ttl: Number(form.get('ttl')),
              }),
            'Limits updated',
          )
        }}
      >
        <div className="row filters">
          <label>
            Requests per minute per agent
            <input
              type="number"
              name="limit"
              required
              min="2"
              max="120"
              defaultValue={s.limit}
            />
          </label>
          <label>
            Approval lifetime (minutes)
            <input
              type="number"
              name="ttl"
              required
              min="1"
              max="60"
              defaultValue={s.ttl}
            />
          </label>
          <button disabled={busy}>Save settings</button>
        </div>
        <small>
          Changing settings, policies or model invalidates pending approvals.
        </small>
      </form>
    </Panel>
  )
}

export function Policies() {
  const { s, api, task, busy } = useLab()
  const base: Rule = {
    role: 'Read-only Agent',
    tool: 'read_document',
    resource: 'handbook',
    decision: 'BLOCK',
    enabled: true,
  }
  const [r, set] = useState<Rule>(base)
  return (
    <div className="stack">
      <Panel
        title={'Permission matrix · v' + s.version}
        action={<LockKeyhole size={17} />}
      >
        <p>
          Default deny. Mandatory detection blocks and sensitive reviews cannot
          be disabled.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Tool / resource</th>
                {s.roles.map((l) => (
                  <th key={l}>{l}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(s.tools).flatMap(([t, rs]) =>
                rs.map((res) => (
                  <tr key={t + res}>
                    <td>
                      <code>{t}</code>
                      <small className="block">{res}</small>
                    </td>
                    {s.roles.map((role) => (
                      <td key={role}>
                        <Badge
                          value={
                            !s.matrix[role][t]?.includes(res)
                              ? 'BLOCK'
                              : s.sensitive.includes(t)
                                ? 'REVIEW'
                                : 'ALLOW'
                          }
                        />
                      </td>
                    ))}
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel title="Additional restrictions">
        <div className="row filters">
          <Select
            label="Role"
            options={s.roles}
            value={r.role}
            onChange={(role) => set({ ...r, role })}
          />
          <Select
            label="Tool"
            options={Object.keys(s.tools)}
            value={r.tool}
            onChange={(tool) => set({ ...r, tool, resource: s.tools[tool][0] })}
          />
          <Select
            label="Resource"
            options={s.tools[r.tool]}
            value={r.resource}
            onChange={(resource) => set({ ...r, resource })}
          />
          <Select
            label="Decision"
            options={['BLOCK', 'REQUIRE APPROVAL']}
            value={r.decision}
            onChange={(decision) => set({ ...r, decision })}
          />
          <button
            className="primary"
            disabled={busy}
            onClick={() =>
              task(async () => {
                await api.json('policies', r)
                set(base)
              }, 'Policy saved')
            }
          >
            {r.id ? 'Save policy' : 'Create policy'}
          </button>
          {r.id && <button onClick={() => set(base)}>Cancel</button>}
        </div>
        {!s.policies.length && <p>No additional restrictions configured.</p>}
        {s.policies.map((p) => (
          <article key={p.id} className="between">
            <div>
              {p.role} · {p.tool} / {p.resource} <Badge value={p.decision} />
            </div>
            <div className="row">
              <button onClick={() => set(p)}>Edit</button>
              <button
                disabled={busy}
                onClick={() =>
                  task(async () => {
                    await api.json('policies', { ...p, enabled: !p.enabled })
                    set(base)
                  }, 'Policy updated')
                }
              >
                {p.enabled ? 'Disable' : 'Enable'}
              </button>
            </div>
          </article>
        ))}
      </Panel>
      <Controls />
      <Playground preview />
    </div>
  )
}

export function Approvals() {
  const { s, api, busy, task, show } = useLab()
  const [filter, set] = useState('pending')
  const items = s.approvals
    .filter((v) => !filter || v.status === filter)
    .reverse()
  return (
    <Panel
      title={'Review queue · ' + items.length}
      action={
        <Select
          label="Status"
          value={filter}
          all="All history"
          options={[
            'pending',
            'approved',
            'rejected',
            'expired',
            'invalidated',
          ]}
          onChange={set}
        />
      }
    >
      {!items.length && <Empty>No requests in this view.</Empty>}
      {items.map((i) => {
        const e = s.events.find((e) => e.id === i.event)!
        function resolve(action: string) {
          void task(
            () => api.json('reviews/' + i.id, { action }),
            action === 'approve'
              ? 'Approved and simulated once'
              : 'Request rejected',
          )
        }
        return (
          <article className="stack" key={i.id}>
            <div className="between">
              <h2>
                {e.name} · {s.cases[i.scenario].title}
              </h2>
              <Badge value={i.status} />
            </div>
            <div className="row">
              <code>
                {e.tool} / {e.resource}
              </code>
              <Badge value={e.severity!} />
              Risk {e.score} / 100
            </div>
            <p>{e.reason}</p>
            <small>
              Requested {utc(e.time)} ·{' '}
              {i.closed
                ? 'Closed ' + utc(i.closed)
                : 'Expires ' + utc(i.expires)}
            </small>
            <details>
              <summary>Request binding</summary>
              <code>{i.binding}</code>
            </details>
            <div className="row">
              <button onClick={() => show(e)}>Inspect</button>
              {i.status === 'pending' && (
                <>
                  <button disabled={busy} onClick={() => resolve('reject')}>
                    <X size={15} />
                    Reject
                  </button>
                  <button
                    disabled={busy}
                    className="primary"
                    onClick={() => resolve('approve')}
                  >
                    <Check size={15} />
                    Approve once
                  </button>
                </>
              )}
            </div>
          </article>
        )
      })}
    </Panel>
  )
}
