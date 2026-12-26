import { useEffect, useState } from 'react'
import { Download, Play, ScanLine } from 'lucide-react'
import type { Entry, Report, Review } from './types'
import { Badge, Empty, Panel, Search, Select, useLab, Chain } from './ui'
import { levels, utc } from './metrics'
import { Distribution } from './Overview'
import { checkHealth, type Result } from './health'
import { Controls } from './Control'
import { hosted } from './target'

export function Incidents() {
  const { s, api, task, busy, show } = useLab()
  const [status, set] = useState(''),
    [text, search] = useState(''),
    [level, setLevel] = useState(''),
    [key, select] = useState('')
  const [replay, load] = useState<Entry[]>([]),
    [index, step] = useState(0)
  const items = s.incidents
    .filter(
      (i) =>
        (!status || i.status === status) &&
        (!level || i.severity === level) &&
        [i.name, i.id, i.session, ...i.events]
          .join(' ')
          .toLowerCase()
          .includes(text.toLowerCase()),
    )
    .reverse()
  const item = items.find((i) => i.id === key) ?? items[0]
  const states = ['Open', 'Investigating', 'Resolved']
  const assigned = new Set(s.incidents.flatMap((i) => i.events))
  const eligible = s.events
    .filter((e) => e.kind === 'request' && !assigned.has(e.id))
    .reverse()
  useEffect(() => {
    load([])
    step(0)
  }, [item?.id])
  const included = new Set(item?.events)
  const timeline = item
    ? s.events.filter(
        (e) =>
          included.has(e.id) ||
          e.incident === item.id ||
          included.has(e.parent ?? ''),
      )
    : []
  return (
    <div className="stack">
      {eligible.length > 0 && (
        <form
          className="row filters"
          onSubmit={(e) => {
            e.preventDefault()
            const id = new FormData(e.currentTarget).get('id')
            void task(async () => {
              const result = await api.json<{ id: string }>(
                'incidents/open/' + id,
                {},
              )
              select(result.id)
              set('')
              search('')
              setLevel('')
            }, 'Incident opened or correlated')
          }}
        >
          <label>
            Unassigned requests
            <select name="id">
              {eligible.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.name} · {e.tool} · {e.id.slice(0, 7)}
                </option>
              ))}
            </select>
          </label>
          <button disabled={busy}>Open incident</button>
        </form>
      )}
      <div className="row filters">
        <Search value={text} set={search} />
        <Select
          label="Status"
          all="All statuses"
          value={status}
          options={states}
          onChange={set}
        />
        <Select
          label="Severity"
          all="All levels"
          value={level}
          options={levels}
          onChange={setLevel}
        />
      </div>
      {!item ? (
        <Empty>No matching incidents.</Empty>
      ) : (
        <div className="split">
          <Panel title={'Incidents · ' + items.length}>
            <div className="stack tight">
              {items.map((i) => (
                <button
                  key={i.id}
                  className="issue"
                  aria-pressed={i.id === item.id}
                  onClick={() => select(i.id)}
                >
                  <span className="between">
                    {i.name} · {i.id.slice(0, 7)}
                    <Badge value={i.severity} />
                  </span>
                  <small>
                    {i.status} · {i.events.length} requests
                  </small>
                </button>
              ))}
            </div>
          </Panel>
          <div className="stack">
            <Panel
              title={item.name + ' · ' + item.id.slice(0, 7)}
              action={<Badge value={item.status} />}
            >
              <p>Opened {utc(item.created)}</p>
              <small>Session {item.session}</small>
              {item.resolved && <p>Resolved {utc(item.resolved)}</p>}
              <form
                className="row filters my-4"
                key={item.id + item.notes.length + item.status}
                onSubmit={(e) => {
                  e.preventDefault()
                  const form = new FormData(e.currentTarget)
                  void task(
                    () =>
                      api.json(
                        'incidents/' + item.id,
                        Object.fromEntries(form.entries()),
                      ),
                    'Investigation saved',
                  )
                }}
              >
                <label>
                  Status
                  <select name="status" defaultValue={item.status}>
                    {states.map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Investigation note
                  <select name="note">
                    <option value="">No new note</option>
                    {s.notes.map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </label>
                <button className="primary" disabled={busy}>
                  Save update
                </button>
              </form>
              <small>
                Use preset notes to keep personal data out of the log.
                Resolution requires a note.
              </small>
              {item.notes.map((n) => (
                <p key={n.time}>
                  {utc(n.time)} · {n.text}
                </p>
              ))}
            </Panel>
            <Panel
              title="Event timeline"
              action={
                <button
                  disabled={busy}
                  onClick={() =>
                    task(async () => {
                      load(
                        await api.json<Entry[]>(
                          'incidents/' + item.id + '/replay',
                        ),
                      )
                      step(0)
                    })
                  }
                >
                  <Play size={14} />
                  Safe replay
                </button>
              }
            >
              {replay[index] && (
                <div className="inset stack">
                  <b>
                    Read-only replay · {index + 1} / {replay.length}
                  </b>
                  <p>
                    {utc(replay[index].time)} · {replay[index].name} ·{' '}
                    {replay[index].kind}
                  </p>
                  <p>
                    {replay[index].reason ||
                      replay[index].note ||
                      replay[index].output ||
                      replay[index].status}
                  </p>
                  <div className="row">
                    <button disabled={!index} onClick={() => step(index - 1)}>
                      Back
                    </button>
                    <button
                      disabled={index === replay.length - 1}
                      onClick={() => step(index + 1)}
                    >
                      Next
                    </button>
                    <button onClick={() => load([])}>End replay</button>
                  </div>
                </div>
              )}
              {timeline.map((e) => (
                <button className="timeline" key={e.id} onClick={() => show(e)}>
                  <i />
                  <div>
                    {e.tool || e.kind} · {e.decision || e.status || e.name}
                    <small className="block">{utc(e.time)}</small>
                  </div>
                </button>
              ))}
            </Panel>
          </div>
        </div>
      )}
    </div>
  )
}

const sample = JSON.stringify(
  {
    mcpServers: {
      training: {
        permissions: ['*'],
        allowedTools: ['read_document', 'update_record'],
        requireApproval: false,
      },
    },
  },
  null,
  2,
)

export function MCP() {
  const { api, busy, task } = useLab()
  const [text, set] = useState(sample),
    [result, update] = useState<Review>()
  function change(value: string) {
    set(value)
    update(undefined)
  }
  return (
    <div className="compare">
      <Panel title="Synthetic MCP configuration">
        <div className="stack">
          <p>
            Static JSON only. No commands or connections. Use synthetic input
            only. The server discards the input after inspection.
          </p>
          {!hosted && (
            <label>
              Local JSON · 32 KiB maximum
              <input
                type="file"
                disabled={busy}
                accept=".json,application/json"
                onChange={(e) => {
                  const f = e.target.files?.[0]
                  e.target.value = ''
                  if (f)
                    void task(async () => {
                      if (
                        f.size > 32768 ||
                        !f.name.toLowerCase().endsWith('.json')
                      )
                        throw new Error(
                          'Choose a synthetic .json file under 32 KiB.',
                        )
                      change(await f.text())
                    })
                }}
              />
            </label>
          )}
          <textarea
            aria-label="Configuration"
            readOnly={hosted}
            disabled={busy}
            rows={15}
            value={text}
            spellCheck={false}
            maxLength={32768}
            onChange={(e) => change(e.target.value)}
          />
          <div className="row">
            {!hosted && (
              <button disabled={busy} onClick={() => change(sample)}>
                Load sample
              </button>
            )}
            <button
              className="primary"
              disabled={busy || !text}
              onClick={() =>
                task(async () =>
                  update(await api.json<Review>('mcp', hosted ? {} : { text })),
                )
              }
            >
              <ScanLine size={16} />
              Review JSON
            </button>
          </div>
        </div>
      </Panel>
      <Panel title="Static findings">
        {!result ? (
          <Empty>Run a review to inspect this profile.</Empty>
        ) : (
          <>
            <p>
              {result.servers} server definitions · {result.findings.length}{' '}
              findings
            </p>
            {result.findings.map((f, i) => (
              <article key={i}>
                <div className="row">
                  <Badge value={f.severity} />
                  Server {f.server}
                </div>
                <b>{f.category}</b>
                <p>{f.remediation}</p>
              </article>
            ))}
            {!result.findings.length && (
              <p>
                No indicators matched the narrow training profile. This is not a
                safety certification.
              </p>
            )}
          </>
        )}
      </Panel>
    </div>
  )
}

export function Reports() {
  const { api, task, busy, download, s } = useLab()
  const [start, from] = useState(''),
    [end, to] = useState(''),
    [preview, set] = useState<Report>()
  const range = { start: start || null, end: end || null }
  return (
    <div className="stack">
      <Panel title="Generate report">
        <div className="row filters">
          <label>
            From · UTC
            <input
              type="date"
              disabled={busy}
              value={start}
              onChange={(e) => {
                from(e.target.value)
                set(undefined)
              }}
            />
          </label>
          <label>
            Through · UTC
            <input
              type="date"
              disabled={busy}
              value={end}
              onChange={(e) => {
                to(e.target.value)
                set(undefined)
              }}
            />
          </label>
          <button
            className="primary"
            disabled={busy}
            onClick={() =>
              task(async () =>
                set(await api.json<Report>('reports/preview', range)),
              )
            }
          >
            Preview report
          </button>
        </div>
        <small>
          Leave both dates empty for all activity. Refresh the preview if
          activity changes in the selected range.
        </small>
      </Panel>
      {preview ? (
        <>
          <Panel
            title="Executive summary"
            action={<Chain value={preview.integrity} />}
          >
            <p>{preview.summary}</p>
            {preview.integrity.head !== s.integrity.head && (
              <p className="medium">
                Activity changed. Preview again before downloading.
              </p>
            )}
            {preview.integrity.ok && (
              <>
                <div className="row my-4">
                  {Object.entries(preview.statistics).map(([k, v]) => (
                    <span key={k}>
                      {k} · <b>{v}</b>
                    </span>
                  ))}
                </div>
                <div className="row">
                  {['pdf', 'json', 'csv'].map((fmt) => (
                    <button
                      disabled={
                        busy ||
                        !s.integrity.ok ||
                        preview.integrity.head !== s.integrity.head
                      }
                      key={fmt}
                      onClick={() =>
                        download(fmt, {
                          ...range,
                          head: preview.integrity.head,
                        })
                      }
                    >
                      <Download size={15} />
                      Download {fmt.toUpperCase()}
                    </button>
                  ))}
                </div>
              </>
            )}
          </Panel>
          {preview.integrity.ok && (
            <>
              <div className="compare">
                <Panel title="Findings and violations">
                  {[preview.threats, preview.violations].map((map, i) => (
                    <div key={i}>
                      {Object.entries(map).map(([k, v]) => (
                        <p key={k}>
                          {k} · {v}
                        </p>
                      ))}
                    </div>
                  ))}
                  {!preview.statistics.blocked &&
                    !preview.statistics.findings && <Empty />}
                </Panel>
                <Panel title="Request risk">
                  <Distribution
                    counts={levels.map((k) => preview.distribution[k])}
                  />
                </Panel>
              </div>
              <Panel title="Recommendations">
                {preview.recommendations.map((r) => (
                  <p key={r}>{r}</p>
                ))}
                {!preview.recommendations.length && <Empty />}
              </Panel>
              <Panel title="Incident timeline">
                {preview.incidents.map((i) => (
                  <article key={i.id}>
                    <b>
                      {i.id.slice(0, 7)} · {i.current_status}
                    </b>
                    {preview.events
                      .filter((e) => i.events.includes(e.id))
                      .map((e) => (
                        <p key={e.id}>
                          {utc(e.time)} · {e.name} · {e.tool || e.kind} ·{' '}
                          {e.decision || e.status}
                        </p>
                      ))}
                  </article>
                ))}
                {!preview.incidents.length && <Empty />}
              </Panel>
            </>
          )}
        </>
      ) : (
        <Empty>Preview the date range before exporting.</Empty>
      )}
    </div>
  )
}

export function Settings() {
  const { s, api, busy, task, toggle, theme, download } = useLab()
  const [models, set] = useState<{ online: boolean; models: string[] }>(),
    [health, test] = useState<Result>()
  return (
    <div className="stack">
      <div className="compare">
        <Panel title="Appearance and data">
          <div className="stack">
            <button onClick={toggle}>
              Switch to {theme === 'dark' ? 'light' : 'dark'} mode
            </button>
            <p>
              {s.space === 'demo' ? 'Demo' : 'Local'} database ·{' '}
              {s.events.length} events · {s.agents.length} identities.{' '}
              {hosted
                ? 'This exercise is temporary.'
                : 'Use the header to switch isolated workspaces.'}
            </p>
            <button disabled={!s.integrity.ok} onClick={() => download('json')}>
              Export activity archive
            </button>
          </div>
        </Panel>
        {hosted ? (
          <Panel title="Simulation only">
            <p>
              This tab has a private training session. Changes apply only to
              this exercise. Refreshing starts over.
            </p>
            <p>15 minutes · Up to 100 audit events · No external services</p>
          </Panel>
        ) : (
          <Panel title="Local runtime">
            <div className="stack">
              <p>Current mode · {s.model}</p>
              <button
                disabled={busy}
                onClick={() =>
                  task(async () => {
                    test(await checkHealth())
                    set(await api.json('models'))
                  })
                }
              >
                Check services
              </button>
              {health && (
                <p>
                  FastAPI · {health.live} / SQLite probe · {health.ready}
                </p>
              )}
              {models && (
                <p>
                  Ollama · {models.online ? 'online' : 'offline'} ·{' '}
                  {models.models.length} supported models
                </p>
              )}
              <small>
                Supported local tags: llama3.2:1b, qwen2.5:3b, gemma3:1b,
                qwen3-vl:4b-instruct. No model downloads.
              </small>
              <Select
                label="Proposal source"
                value={s.model}
                options={[
                  ...new Set([
                    'simulation',
                    s.model,
                    ...(models?.models ?? []),
                  ]),
                ]}
                onChange={(model) =>
                  task(() => api.json('mode', { model }), 'Mode changed')
                }
              />
            </div>
          </Panel>
        )}
      </div>
      <Controls />
      <Panel title="Risk heuristics">
        <form
          className="stack"
          key={s.version}
          onSubmit={(e) => {
            e.preventDefault()
            const form = new FormData(e.currentTarget)
            const n = (k: string) => Number(form.get(k))
            void task(
              () =>
                api.json('scoring', {
                  medium: n('medium'),
                  high: n('high'),
                  critical: n('critical'),
                  weights: Object.fromEntries(
                    Object.keys(s.rules).map((k) => [k, n(k)]),
                  ),
                }),
              'Scoring settings updated',
            )
          }}
        >
          <p>
            Thresholds must increase. Contributions add up to a maximum of 100.
            These lab settings do not disable mandatory rules.
          </p>
          <div className="row filters">
            {(['medium', 'high', 'critical'] as const).map((l) => (
              <label key={l}>
                {l} starts at
                <input
                  required
                  type="number"
                  min="1"
                  max="100"
                  name={l}
                  defaultValue={s.scoring[l]}
                />
              </label>
            ))}
          </div>
          <div className="indicator-grid">
            {Object.entries(s.rules).map(([k, [name]]) => (
              <label key={k}>
                {k} · {name}
                <input
                  required
                  type="number"
                  min="1"
                  max="100"
                  name={k}
                  defaultValue={s.scoring.weights[k]}
                />
              </label>
            ))}
          </div>
          <button className="primary" disabled={busy}>
            Save scoring rules
          </button>
        </form>
      </Panel>
    </div>
  )
}
