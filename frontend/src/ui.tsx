import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import {
  ArrowRight,
  Inbox,
  X,
  ChevronRight,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react'
import type { State, Entry, Finding, Integrity } from './types'
import { utc, filterEvents, levels, choices } from './metrics'
import type { client } from './api'

type Context = {
  s: State
  api: ReturnType<typeof client>
  busy: boolean
  go: (p: string) => void
  show: (e: Entry) => void
  task: (fn: () => Promise<unknown>, message?: string) => Promise<void>
  download: (fmt: string, body?: unknown) => void
  theme: string
  toggle: () => void
}
export const Lab = createContext<Context | null>(null)
export function useLab() {
  return useContext(Lab)!
}

export function Badge({ value }: { value: string }) {
  const key = value.toLowerCase().split(' ')[0]
  return <span className={'badge ' + key}>{value}</span>
}
export function Empty({
  children = 'No matching records',
}: {
  children?: ReactNode
}) {
  return (
    <div className="empty">
      <Inbox size={23} />
      {children}
    </div>
  )
}
export function Panel({
  title,
  action,
  children,
}: {
  title: string
  action?: ReactNode
  children: ReactNode
}) {
  return (
    <section className="panel">
      <div className="panel-title">
        <h2>{title}</h2>
        {action}
      </div>
      {children}
    </section>
  )
}
export function Select({
  label,
  value,
  options,
  onChange,
  all,
}: {
  label: string
  value: string
  options: string[]
  onChange: (s: string) => void
  all?: string
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {all && <option value="">{all}</option>}
        {options.map((o) => (
          <option key={o}>{o}</option>
        ))}
      </select>
    </label>
  )
}
export function Search({
  value,
  set,
}: {
  value: string
  set: (s: string) => void
}) {
  return (
    <label>
      Search
      <input
        placeholder="Filter records…"
        type="search"
        value={value}
        onChange={(e) => set(e.target.value)}
      />
    </label>
  )
}
export function Link({ page, label }: { page: string; label: string }) {
  const { go } = useLab()
  return (
    <button className="link" onClick={() => go(page)}>
      {label}
      <ArrowRight size={14} />
    </button>
  )
}
export function Chain({ value }: { value: Integrity }) {
  return (
    <span className={'chain ' + (value.ok ? 'good' : 'bad')}>
      {value.ok ? <CheckCircle2 size={15} /> : <AlertTriangle size={15} />}
      {value.ok ? 'Chain verified' : 'Integrity failure'}
    </span>
  )
}
export function Explanation({ finding: f }: { finding: Finding }) {
  return (
    <div className="finding">
      <div className="row">
        <Badge value={f.severity} />
        <b>{f.category}</b>
        <code>
          {f.rule} · +{f.weight}
        </code>
      </div>
      <p>{f.explanation}</p>
      <p className="accent">{f.remediation}</p>
      <small>Finding {f.id}</small>
    </div>
  )
}
export function Details({ row: e }: { row: Entry }) {
  const { s } = useLab()
  return (
    <div className="stack">
      <div className="row">
        <b>{e.name}</b>
        <Badge value={e.decision || e.kind} />
        {e.severity && <Badge value={e.severity} />}
      </div>
      {e.scenario && (
        <div className="inset">
          <strong>{s.cases[e.scenario].title}</strong>
          <p>{s.cases[e.scenario].text}</p>
          <code>
            {e.tool} / {e.resource}
          </code>
        </div>
      )}
      {e.reason && <p>{e.reason}</p>}
      {e.score !== undefined && <b>Risk {e.score} / 100</b>}
      {e.findings?.map((f) => (
        <Explanation key={f.id} finding={f} />
      ))}
      {e.output && <p className="inset">{e.output}</p>}
      {e.note && (
        <p>
          {e.note} · {e.status}
        </p>
      )}
      <dl>
        {Object.entries({
          Time: utc(e.time),
          Event: e.id,
          Role: e.role,
          Session: e.session,
          Model: e.model,
          Policy: e.version,
          Parent: e.parent,
          Incident: e.incident,
          Change: JSON.stringify(e.policy || e.settings),
          Previous: e.previous,
          'SHA-256': e.hash,
        }).map(
          ([k, v]) =>
            v && (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ),
        )}
      </dl>
    </div>
  )
}
export function Dialog({
  close,
  children,
}: {
  close: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    ref.current?.showModal()
  }, [])
  return (
    <dialog ref={ref} onCancel={close} aria-label="Event details">
      <div className="between mb-5">
        <h2>Event details</h2>
        <button aria-label="Close details" onClick={close}>
          <X size={16} />
        </button>
      </div>
      {children}
    </dialog>
  )
}
export function Events({
  rows,
  compact = false,
}: {
  rows: Entry[]
  compact?: boolean
}) {
  const { show } = useLab()
  const [query, set] = useState(''),
    [decision, setDecision] = useState(''),
    [level, setLevel] = useState('')
  const [size, more] = useState(25)
  const items = compact
    ? rows.slice(-6).reverse()
    : filterEvents(rows, query, decision, level).reverse()
  return (
    <>
      {!compact && (
        <div className="row filters">
          <Search value={query} set={set} />
          <Select
            label="Decision"
            all="All decisions"
            options={choices}
            value={decision}
            onChange={setDecision}
          />
          <Select
            label="Severity"
            all="All levels"
            options={levels}
            value={level}
            onChange={setLevel}
          />
        </div>
      )}
      {!items.length ? (
        <Empty>
          {rows.length
            ? 'No events match these filters.'
            : 'No events yet. Run a scenario in Playground.'}
        </Empty>
      ) : (
        <div className="scroll">
          <table className="event-table">
            <thead>
              <tr>
                <th>Time · UTC</th>
                <th>Agent</th>
                <th>Activity</th>
                <th>Decision</th>
                <th>Risk</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {items.slice(0, compact ? 6 : size).map((e) => (
                <tr key={e.id}>
                  <td title={utc(e.time)}>
                    {compact
                      ? e.time.slice(11, 19)
                      : e.time.slice(5, 19).replace('T', ' ')}
                  </td>
                  <td>
                    <b>{e.name}</b>
                  </td>
                  <td>
                    <code>{e.tool || e.kind}</code>
                    {e.parent && <small> · {e.kind}</small>}
                  </td>
                  <td>{e.decision ? <Badge value={e.decision} /> : '—'}</td>
                  <td>
                    <span className={e.severity?.toLowerCase()}>
                      {e.score ?? '—'}
                    </span>
                  </td>
                  <td>
                    <button
                      aria-label={'Inspect ' + e.name + ' ' + e.kind}
                      className="icon"
                      onClick={() => show(e)}
                    >
                      <ChevronRight size={17} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {!compact && items.length > size && (
        <button onClick={() => more(size + 25)}>Show more</button>
      )}
    </>
  )
}
