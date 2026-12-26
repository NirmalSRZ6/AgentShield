import { useState } from 'react'
import { hosted } from './target'
import {
  Bot,
  Activity,
  ShieldBan,
  ListChecks,
  FolderSearch,
  Pause,
  Play,
  ShieldCheck,
  Download,
} from 'lucide-react'
import { metrics, levels, utc } from './metrics'
import {
  useLab,
  Panel,
  Badge,
  Chain,
  Empty,
  Events,
  Link,
  Select,
  Explanation,
  Search,
} from './ui'
import type { Entry, Integrity } from './types'

function Trend({ rows }: { rows: Entry[] }) {
  const [count, set] = useState('20')
  const subset = rows.slice(-Number(count))
  const x = (i: number) =>
    subset.length === 1 ? 280 : 34 + (i * 504) / (subset.length - 1)
  const y = (v: number) => 164 - v * 1.48
  const points = subset.map((e, i) => x(i) + ',' + y(e.score!)).join(' ')
  return (
    <Panel
      title="Threat activity"
      action={
        <select
          aria-label="Request window"
          value={count}
          onChange={(e) => set(e.target.value)}
        >
          {[10, 20, 50].map((n) => (
            <option key={n} value={n}>
              Last {n} requests
            </option>
          ))}
        </select>
      }
    >
      {!subset.length ? (
        <Empty>Run a scenario to see request risk.</Empty>
      ) : (
        <>
          <div className="legend">
            <span>
              <i />
              Risk score
            </span>
            <span>
              <i className="red" />
              Blocked request
            </span>
          </div>
          <svg
            viewBox="0 0 550 193"
            className="trend"
            role="img"
            aria-label={
              'Risk scores in request order: ' +
              subset.map((e) => e.score).join(', ')
            }
          >
            <defs>
              <linearGradient id="fill" x2="0" y2="1">
                <stop stopColor="var(--cyan)" stopOpacity=".23" />
                <stop offset="1" stopColor="var(--cyan)" stopOpacity=".01" />
              </linearGradient>
            </defs>
            {[0, 25, 50, 75, 100].map((v) => (
              <g key={v}>
                <text x="1" y={y(v) + 4}>
                  {v}
                </text>
                <path
                  d={'M32 ' + y(v) + 'H540'}
                  stroke="var(--line)"
                  strokeDasharray="4 4"
                />
              </g>
            ))}
            {subset.length > 1 && (
              <>
                <polygon
                  fill="url(#fill)"
                  points={'34,164 ' + points + ' 538,164'}
                />
                <polyline
                  fill="none"
                  stroke="var(--cyan)"
                  strokeLinejoin="round"
                  strokeWidth="2.4"
                  points={points}
                />
              </>
            )}
            {subset.map((e, i) => (
              <g key={e.id}>
                <circle
                  cx={x(i)}
                  cy={y(e.score!)}
                  r={e.decision === 'BLOCK' ? 4 : 3}
                  fill={e.decision === 'BLOCK' ? 'var(--red)' : 'var(--cyan)'}
                  stroke="var(--panel)"
                  strokeWidth="1.3"
                >
                  <title>
                    {e.name} · {e.tool} · {e.score} / 100 · {utc(e.time)}
                  </title>
                </circle>
                {i % Math.ceil(subset.length / 6) === 0 && (
                  <text x={x(i)} y={187} textAnchor="middle">
                    #{rows.length - subset.length + i + 1}
                  </text>
                )}
              </g>
            ))}
          </svg>
        </>
      )}
    </Panel>
  )
}
export function Distribution({ counts }: { counts: number[] }) {
  const total = counts.reduce((a, b) => a + b, 0)
  const colors = ['var(--green)', 'var(--amber)', 'var(--orange)', 'var(--red)']
  return (
    <div className="dist">
      <svg
        viewBox="0 0 144 144"
        role="img"
        aria-label="Risk distribution by request"
      >
        <circle
          cx="72"
          cy="72"
          r="60"
          fill="none"
          stroke="var(--line)"
          strokeWidth="13"
        />
        {total > 0 &&
          counts.map(
            (n, i) =>
              n > 0 && (
                <circle
                  key={i}
                  transform="rotate(-90 72 72)"
                  cx="72"
                  cy="72"
                  r="60"
                  fill="none"
                  stroke={colors[i]}
                  strokeWidth="13"
                  pathLength="100"
                  strokeDasharray={
                    Math.max(0.1, (100 * n) / total - 0.65) + ' 100'
                  }
                  strokeDashoffset={
                    (-100 * counts.slice(0, i).reduce((a, b) => a + b, 0)) /
                    total
                  }
                />
              ),
          )}
        <text
          x="72"
          y="73"
          textAnchor="middle"
          fontWeight="650"
          fontSize="29"
          fill="var(--ink)"
        >
          {total}
        </text>
        <text
          x="72"
          y="91"
          fill="var(--muted)"
          fontSize="11"
          textAnchor="middle"
        >
          Requests
        </text>
      </svg>
      <div>
        {levels.map((l, i) => (
          <div key={l} className="risk-key">
            <i style={{ background: colors[i] }} />
            {l}
            <b>{counts[i]}</b>
          </div>
        ))}
      </div>
    </div>
  )
}
export function Overview() {
  const { s, go } = useLab()
  const { requests, counts, active, blocked, pending } = metrics(s)
  const stats = [
    ['Total agents', s.agents.length, Bot, 'Agents'],
    ['Tool requests', requests.length, Activity, 'Live monitor'],
    ['Blocked', blocked, ShieldBan, 'Detections'],
    ['Pending approvals', pending, ListChecks, 'Approvals'],
    ['Incidents', s.incidents.length, FolderSearch, 'Incidents'],
  ] as const
  return (
    <div className="stack">
      <div className="stats">
        {stats.map(([label, value, Icon, page], i) => (
          <button
            key={label}
            aria-label={[
              label,
              value,
              ...(i === 0 ? [active, 'active'] : []),
            ].join(' ')}
            onClick={() => go(page)}
          >
            <span>
              <Icon size={17} />
              {label}
            </span>
            <strong>{value}</strong>
            {i === 0 && <small>{active} active</small>}
          </button>
        ))}
      </div>
      <div className="charts">
        <Trend rows={requests} />
        <Panel title="Risk distribution">
          <Distribution counts={counts} />
        </Panel>
      </div>
      <Panel
        title="Recent security events"
        action={<Link page="Live monitor" label="View monitor" />}
      >
        <Events rows={s.events} compact />
      </Panel>
      <button className="between audit-strip" onClick={() => go('Audit logs')}>
        <Chain value={s.integrity} />
        <span>SHA-256 · {s.events.length} events</span>
      </button>
    </div>
  )
}
export function Monitor() {
  const { s } = useLab()
  const [frozen, pause] = useState<Entry[] | null>(null)
  return (
    <Panel
      title={
        frozen
          ? 'Paused snapshot'
          : hosted
            ? 'Live feed · Updates after each action'
            : 'Live feed · 3s refresh'
      }
      action={
        <button onClick={() => pause(frozen ? null : s.events)}>
          {frozen ? <Play size={15} /> : <Pause size={15} />}
          {frozen ? 'Resume' : 'Pause'}
        </button>
      }
    >
      <Events rows={frozen ?? s.events} />
    </Panel>
  )
}
export function Audit() {
  const { s, api, task, download, busy } = useLab()
  const [result, set] = useState('')
  return (
    <div className="stack">
      <Panel title="Audit integrity" action={<Chain value={s.integrity} />}>
        <p>
          {hosted ? 'Session' : 'Local'} SHA-256 chain · {s.integrity.count}{' '}
          events. Keep a trusted copy of the head separately to detect
          replacement.
        </p>
        <code className="block inset my-3">{s.integrity.head}</code>
        <div className="row">
          <button
            className="primary"
            disabled={busy}
            onClick={() =>
              task(async () => {
                const v = await api.json<Integrity>('verify')
                set(
                  (v.ok
                    ? 'Verified ' + v.count + ' records'
                    : 'Mismatch at ' + v.position) +
                    ' · ' +
                    utc(new Date().toISOString()),
                )
              })
            }
          >
            <ShieldCheck size={16} />
            Verify integrity
          </button>
          <button disabled={!s.integrity.ok} onClick={() => download('json')}>
            <Download size={16} />
            Export log
          </button>
          {result && <small>{result}</small>}
        </div>
      </Panel>
      <Panel title="Event ledger">
        <Events rows={s.events} />
      </Panel>
    </div>
  )
}
export function Detections() {
  const { s, show } = useLab()
  const [category, set] = useState(''),
    [level, select] = useState(''),
    [text, search] = useState('')
  const [size, more] = useState(25)
  const findings = s.events
    .flatMap((e) => e.findings?.map((f) => ({ e, f })) ?? [])
    .reverse()
  const ruleCounts = new Map<string, number>()
  for (const { f } of findings)
    ruleCounts.set(f.rule, (ruleCounts.get(f.rule) ?? 0) + 1)
  const items = findings.filter(
    ({ f }) =>
      (!category || category === f.category) &&
      (!level || f.severity === level) &&
      [f.id, f.name, f.category, f.rule]
        .join(' ')
        .toLowerCase()
        .includes(text.toLowerCase()),
  )
  return (
    <div className="stack">
      <Panel title="Indicators by category">
        <div className="indicator-grid">
          {Object.entries(s.rules).map(([key, [name]]) => (
            <button
              key={key}
              aria-pressed={category === name}
              onClick={() => set(category === name ? '' : name)}
            >
              {name}
              <b>{ruleCounts.get(key) ?? 0}</b>
            </button>
          ))}
        </div>
      </Panel>
      <Panel title={'Findings · ' + items.length}>
        <div className="filters row">
          <Search value={text} set={search} />
          <Select
            label="Category"
            all="All categories"
            options={Object.values(s.rules).map((v) => v[0])}
            value={category}
            onChange={set}
          />
          <Select
            label="Severity"
            all="All levels"
            options={levels}
            value={level}
            onChange={select}
          />
        </div>
        {!items.length && <Empty />}
        {items.slice(0, size).map(({ e, f }) => (
          <article key={f.id}>
            <div className="between">
              <b>
                {f.name} · {f.score}/100
              </b>
              <small>{utc(f.time)}</small>
              <Badge value={f.decision} />
              <button onClick={() => show(e)}>View event</button>
            </div>
            <Explanation finding={f} />
          </article>
        ))}
        {items.length > size && (
          <button onClick={() => more(size + 25)}>Show more findings</button>
        )}
      </Panel>
    </div>
  )
}
