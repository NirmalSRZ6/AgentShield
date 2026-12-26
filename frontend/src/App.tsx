import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  LayoutDashboard,
  Bot,
  Radio,
  FlaskConical,
  SlidersHorizontal,
  ScanLine,
  ListChecks,
  FolderSearch,
  ScrollText,
  Boxes,
  FileChartColumn,
  Settings2,
  LockKeyhole,
  Sun,
  Moon,
  Menu,
  X,
  ChevronRight,
  ShieldCheck,
  ArrowUpRight,
} from 'lucide-react'
import { client, type Workspace, Unauthorized } from './api'
import type { Entry, State } from './types'
import { Lab, Dialog, Details, Empty } from './ui'
import { Overview, Monitor, Detections, Audit } from './Overview'
import { Agents, Playground, Policies, Approvals } from './Control'
import { Incidents, MCP, Reports, Settings } from './Investigate'
import { hosted } from './target'

const pages = [
  ['Overview', LayoutDashboard, Overview, 'Security overview'],
  ['Agents', Bot, Agents, 'Agent management'],
  ['Live monitor', Radio, Monitor, 'Live security monitor'],
  ['Playground', FlaskConical, Playground, 'Security playground'],
  ['Policies', SlidersHorizontal, Policies, 'Policy management'],
  ['Detections', ScanLine, Detections, 'Threat detections'],
  ['Approvals', ListChecks, Approvals, 'Approval center'],
  ['Incidents', FolderSearch, Incidents, 'Incident investigation'],
  ['Audit logs', ScrollText, Audit, 'Audit logs'],
  ['MCP review', Boxes, MCP, 'MCP security review'],
  ['Reports', FileChartColumn, Reports, 'Security reports'],
  ['Settings', Settings2, Settings, 'Settings'],
] as const

function Brand() {
  return (
    <div className="brand">
      <img src="/shield.svg" alt="" width="33" height="37" />
      Agent<span>Shield</span>
    </div>
  )
}
export default function App() {
  const [token, unlock] = useState('')
  const [initial, seed] = useState<{ state: State; tag?: string }>()
  const [space, switchSpace] = useState<Workspace>('demo')
  const [theme, setTheme] = useState(
    !hosted && localStorage.getItem('theme') === 'light' ? 'light' : 'dark',
  )
  const [error, fail] = useState(''),
    [loading, wait] = useState(false)
  const lock = useCallback(() => {
    seed(undefined)
    unlock('')
  }, [])
  useEffect(() => {
    if (!token) return
    const idleMs = 15 * 60 * 1000
    if (hosted) {
      const lifetime = setTimeout(lock, idleMs)
      return () => clearTimeout(lifetime)
    }
    let deadline = Date.now() + idleMs
    let timer = setTimeout(lock, idleMs)
    const activity = (event: Event) => {
      if (Date.now() >= deadline) return lock()
      if (event.type === 'visibilitychange') return
      clearTimeout(timer)
      deadline = Date.now() + idleMs
      timer = setTimeout(lock, idleMs)
    }
    const events = ['keydown', 'pointerdown', 'wheel', 'visibilitychange']
    events.forEach((event) => document.addEventListener(event, activity, true))
    return () => {
      clearTimeout(timer)
      events.forEach((event) =>
        document.removeEventListener(event, activity, true),
      )
    }
  }, [token, lock])
  const toggle = () => {
    const next = theme === 'light' ? 'dark' : 'light'
    setTheme(next)
    if (!hosted) localStorage.setItem('theme', next)
  }
  return (
    <div data-theme={theme}>
      {!token && hosted ? (
        <div className="login">
          <section className="panel stack">
            <Brand />
            <h1>Agent security demo</h1>
            <p>
              Investigate 20 tool requests, trace blocked actions and review a
              simulated ticket change.
            </p>
            <p>
              Only synthetic data. Your private exercise resets on refresh,
              after 15 minutes or when the service restarts.
            </p>
            <button
              className="primary"
              disabled={loading}
              onClick={async () => {
                wait(true)
                fail('')
                try {
                  const res = await fetch('/api/session', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: '{}',
                    cache: 'no-store',
                    redirect: 'error',
                    signal: AbortSignal.timeout(30000),
                  })
                  if (!res.ok) throw Error()
                  const { token } = await res.json()
                  const snapshot = await client(token, 'demo').snapshot()
                  if (!snapshot) throw Error()
                  seed(snapshot)
                  unlock(token)
                } catch {
                  fail(
                    'Demo temporarily unavailable. Please try again in a minute.',
                  )
                } finally {
                  wait(false)
                }
              }}
            >
              {loading ? 'Preparing exercise…' : 'Start simulation'}
              <ChevronRight size={16} />
            </button>
            {error && (
              <p role="alert" className="bad">
                {error}
              </p>
            )}
            <small>Simulation only · No live AI or external tools</small>
          </section>
        </div>
      ) : !token && !hosted ? (
        <div className="login">
          <form
            className="panel stack"
            onSubmit={async (e) => {
              e.preventDefault()
              const code = String(
                new FormData(e.currentTarget).get('code'),
              ).trim()
              wait(true)
              fail('')
              try {
                const snapshot = await client(code, space).snapshot()
                if (!snapshot) throw new Error('Missing initial snapshot')
                seed(snapshot)
                unlock(code)
              } catch {
                fail(
                  'Could not unlock. Check the running server and operator code.',
                )
              } finally {
                wait(false)
              }
            }}
          >
            <Brand />
            <h1>Operator sign-in</h1>
            <p>
              Use the code from your AgentShield terminal. The console locks
              after 15 minutes of inactivity. Restart the server after 8 hours
              to get a new code.
            </p>
            <label>
              Operator code
              <input
                name="code"
                type="password"
                disabled={loading}
                required
                autoComplete="off"
                maxLength={100}
              />
            </label>
            <label>
              Workspace
              <select
                disabled={loading}
                value={space}
                onChange={(e) => switchSpace(e.target.value as Workspace)}
              >
                <option value="demo">Demo · synthetic exercises</option>
                <option value="local">Local · isolated workspace</option>
              </select>
            </label>
            {error && (
              <p className="bad" role="alert">
                {error}
              </p>
            )}
            <button className="primary" disabled={loading}>
              {loading ? 'Connecting…' : 'Open console'}
              <ChevronRight size={16} />
            </button>
            <small>Loopback only · No external tools or delivery</small>
          </form>
        </div>
      ) : (
        <Console
          key={space}
          {...{ token, space, theme, toggle, initial }}
          switchSpace={(target) => {
            seed(undefined)
            switchSpace(target)
          }}
          lock={lock}
        />
      )}
    </div>
  )
}

function Console({
  token,
  initial,
  space,
  switchSpace,
  theme,
  toggle,
  lock,
}: {
  token: string
  initial?: { state: State; tag?: string }
  space: Workspace
  switchSpace: (s: Workspace) => void
  theme: string
  toggle: () => void
  lock: () => void
}) {
  const api = useMemo(() => client(token, space), [token, space])
  const [s, set] = useState<State | undefined>(initial?.state),
    [selected, show] = useState<Entry>(),
    [route, goTo] = useState(location.hash.slice(1)),
    [mobile, open] = useState(false)
  const [error, fail] = useState(''),
    [offline, disconnect] = useState(false),
    [success, notify] = useState(''),
    [busy, working] = useState(false)
  const [name, , Page, title] = pages.find(([p]) => p === route) ?? pages[0]
  const tag = useRef<string | undefined>(initial?.tag)
  const seq = useRef(0)
  const pendingPoll = useRef(false)
  const refresh = useCallback(async () => {
    const index = ++seq.current
    try {
      const snapshot = await api.snapshot(tag.current)
      if (index === seq.current) {
        if (snapshot) {
          tag.current = snapshot.tag
          set(snapshot.state)
          if (!snapshot.state.integrity.ok) show(undefined)
        }
        disconnect(false)
      }
    } catch (e) {
      if (index === seq.current) {
        if (e instanceof Unauthorized) lock()
        else disconnect(true)
      }
    }
  }, [api, lock])
  useEffect(() => {
    const poll = async () => {
      if (document.hidden || pendingPoll.current) return
      pendingPoll.current = true
      try {
        await refresh()
      } finally {
        pendingPoll.current = false
      }
    }
    if (!initial) void poll()
    const timer = hosted ? undefined : setInterval(poll, 3000)
    document.addEventListener('visibilitychange', poll)
    function escape(e: KeyboardEvent) {
      if (e.key === 'Escape') open(false)
    }
    window.addEventListener('keydown', escape)
    const listen = () => {
      const hash = location.hash.slice(1)
      goTo(
        pages.find(([label]) => encodeURIComponent(label) === hash)?.[0] ??
          'Overview',
      )
      open(false)
      show(undefined)
      window.scrollTo(0, 0)
    }
    listen()
    window.addEventListener('hashchange', listen)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', poll)
      window.removeEventListener('keydown', escape)
      seq.current++
      window.removeEventListener('hashchange', listen)
    }
  }, [refresh, initial])
  useEffect(() => {
    if (success) {
      const id = setTimeout(() => notify(''), 3500)
      return () => clearTimeout(id)
    }
  }, [success])
  function go(p: string) {
    location.hash = encodeURIComponent(p)
    open(false)
    fail('')
  }
  async function task(fn: () => Promise<unknown>, message = '') {
    if (busy || offline) return
    working(true)
    fail('')
    notify('')
    try {
      await fn()
      await refresh()
      notify(message)
    } catch (e) {
      if (e instanceof Unauthorized) lock()
      fail(e instanceof Error ? e.message : 'Request failed. Try again.')
    } finally {
      working(false)
    }
  }
  function download(fmt: string, body: unknown = {}) {
    void task(async () => {
      const url = URL.createObjectURL(await api.file('reports/' + fmt, body))
      const link = document.createElement('a')
      link.href = url
      link.download = 'agentshield-' + space + '.' + fmt
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 30000)
    }, 'Export generated')
  }
  if (!s)
    return (
      <div className="login">
        <Empty>
          {offline
            ? 'Server unavailable. Retrying…'
            : 'Connecting to workspace…'}
          <button onClick={() => void refresh()}>Retry now</button>
          <button onClick={lock}>Lock console</button>
        </Empty>
      </div>
    )
  const pending = s.approvals.filter((item) => item.status === 'pending').length
  return (
    <Lab.Provider
      value={{ s, api, busy, go, show, task, download, theme, toggle }}
    >
      <div className="shell">
        {mobile && (
          <button
            aria-label="Close menu"
            className="scrim"
            onClick={() => open(false)}
          />
        )}
        <aside id="sidebar" className={mobile ? 'visible-menu' : ''}>
          <Brand />
          <nav aria-label="Console">
            {pages.map(([label, Icon], i) => (
              <div key={label}>
                {i % 4 === 0 && (
                  <h3>{['Workspace', 'Security', 'Management'][i / 4]}</h3>
                )}
                <button
                  aria-current={name === label ? 'page' : undefined}
                  onClick={() => go(label)}
                >
                  <Icon size={17} />
                  {label}
                  {label === 'Approvals' && pending > 0 && <em>{pending}</em>}
                </button>
              </div>
            ))}
          </nav>
          <div className="operator">
            <div className="avatar">{hosted ? 'D' : 'LO'}</div>
            <div>
              {hosted ? 'Demo visitor' : 'Local operator'}
              <small>
                {hosted ? 'Isolated session' : 'Single-user session'}
              </small>
            </div>
          </div>
        </aside>
        <div className="content">
          <header>
            <button
              aria-label="Open menu"
              aria-expanded={mobile}
              aria-controls="sidebar"
              className="icon hamburger"
              onClick={() => open(true)}
            >
              <Menu size={20} />
            </button>
            <div className="status">
              <i className={offline ? 'offline' : ''} />
              {offline
                ? 'Disconnected'
                : hosted
                  ? 'Simulation demo'
                  : s.model === 'simulation'
                    ? 'Simulation mode'
                    : 'Local AI · ' + s.model}
            </div>
            <div className="spacer" />
            {!hosted && (
              <select
                aria-label="Workspace"
                value={space}
                className={'workspace ' + space}
                disabled={busy}
                onChange={(e) => switchSpace(e.target.value as Workspace)}
              >
                <option value="demo">Demo · Synthetic</option>
                <option value="local">Local workspace</option>
              </select>
            )}
            <button className="icon" aria-label="Toggle theme" onClick={toggle}>
              {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            {hosted ? (
              <button
                disabled={busy}
                onClick={async () => {
                  try {
                    await api.json('end', {})
                  } catch {
                    /* Session may already have expired. */
                  }
                  lock()
                  go('Overview')
                }}
              >
                End demo
              </button>
            ) : (
              <button className="icon" aria-label="Lock console" onClick={lock}>
                <LockKeyhole size={17} />
              </button>
            )}
          </header>
          <main>
            <div className="between heading">
              <h1>{title}</h1>
              {name === 'Overview' && (
                <button className="primary" onClick={() => go('Playground')}>
                  <FlaskConical size={16} />
                  Open playground
                  <ArrowUpRight size={15} />
                </button>
              )}
            </div>
            {offline && (
              <div role="alert" className="banner bad">
                Connection lost. Showing the last snapshot. Actions paused while
                reconnecting.
              </div>
            )}
            {!s.integrity.ok && (
              <div role="alert" className="banner bad">
                Audit failure at position {s.integrity.position}. Event data
                withheld. Writes and replay disabled. Preserve this database for
                investigation.
              </div>
            )}
            {space === 'demo' && !s.events.length && s.integrity.ok && (
              <div className="banner between">
                <div>
                  <b>Try a synthetic exercise</b>
                  <p>
                    Run 20 requests across five agents in this separate demo
                    database.
                  </p>
                </div>
                <button
                  className="primary"
                  disabled={busy || offline}
                  onClick={() =>
                    task(() => api.json('demo', {}), 'Demo exercise completed')
                  }
                >
                  Run demo exercise
                </button>
              </div>
            )}
            {!s.integrity.ok &&
            !['Audit logs', 'Reports', 'Settings'].includes(name) ? (
              <Empty>Workspace quarantined. Open Audit logs to verify.</Empty>
            ) : (
              <fieldset disabled={offline} className="workspace-page">
                <Page key={String(s.integrity.ok)} />
              </fieldset>
            )}
          </main>
        </div>
        {selected && (
          <Dialog close={() => show(undefined)}>
            <Details row={selected} />
          </Dialog>
        )}
        {(error || success || busy) && (
          <div
            role={error ? 'alert' : 'status'}
            className={'toast ' + (error ? 'bad' : '')}
          >
            <ShieldCheck size={18} />
            {error || success || 'Processing…'}
            {!busy && (
              <button
                className="icon"
                aria-label="Dismiss"
                onClick={() => {
                  fail('')
                  notify('')
                }}
              >
                <X size={16} />
              </button>
            )}
          </div>
        )}
      </div>
    </Lab.Provider>
  )
}
