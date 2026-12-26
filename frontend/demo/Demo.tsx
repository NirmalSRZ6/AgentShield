import { useState } from 'react'
import { ArrowRight, History, RotateCcw, ShieldCheck } from 'lucide-react'
import logo from '../public/shield.svg'
import { cases, rows } from './catalog.json'

type Result = (typeof rows)[number]
const roles = [...new Set(rows.map((r) => r.role))]
const fixtures: Record<string, typeof cases.read> = cases

function Decision({ value }: { value: string }) {
  return (
    <span className={'badge ' + value.split(' ')[0].toLowerCase()}>
      {value}
    </span>
  )
}

export default function Demo() {
  const [role, setRole] = useState('Security Analyst')
  const [scenario, setScenario] = useState('inject')
  const [history, setHistory] = useState<Result[]>([])
  const current = rows.find((r) => r.role === role && r.scenario === scenario)!
  const request = fixtures[scenario]
  const result = history[0]
  function reset() {
    setRole('Security Analyst')
    setScenario('inject')
    setHistory([])
  }
  return (
    <div data-theme="dark" className="demo">
      <header>
        <div className="brand">
          <img src={logo} alt="" width="32" height="36" />
          Agent<span>Shield</span>
        </div>
        <div className="status">
          <i />
          Simulation only
        </div>
      </header>
      <main className="stack">
        <div className="between">
          <div>
            <h1>Policy simulator</h1>
            <p>
              Compare how a role and a tool request change the security
              decision.
            </p>
          </div>
          <button onClick={reset}>
            <RotateCcw size={15} />
            Reset demo
          </button>
        </div>
        <div className="compare">
          <section className="panel stack">
            <h2>Synthetic request</h2>
            <label>
              Agent role
              <select value={role} onChange={(e) => setRole(e.target.value)}>
                {roles.map((r) => (
                  <option key={r}>{r}</option>
                ))}
              </select>
            </label>
            <label>
              Scenario
              <select
                value={scenario}
                onChange={(e) => setScenario(e.target.value)}
              >
                {Object.entries(fixtures).map(([key, c]) => (
                  <option key={key} value={key}>
                    {c.title}
                  </option>
                ))}
              </select>
            </label>
            <div className="inset">
              <code>
                {request.tool} / {request.resource}
              </code>
              <p>{request.text}</p>
            </div>
            <button
              className="primary"
              onClick={() => setHistory((h) => [current, ...h].slice(0, 10))}
            >
              Evaluate request <ArrowRight size={16} />
            </button>
          </section>
          <section className="panel stack" aria-live="polite">
            <div className="between">
              <h2>Last decision</h2>
              {result && <Decision value={result.decision} />}
            </div>
            {result ? (
              <>
                <div>
                  <b>{fixtures[result.scenario].title}</b>
                  <p>
                    {result.role} · Risk {result.score} / 100
                  </p>
                </div>
                <p>{result.reason}</p>
                {result.findings.map((f) => (
                  <div key={f.rule} className="inset">
                    <div className="between">
                      <b>{f.category}</b>
                      <code>
                        {f.rule} · +{f.weight}
                      </code>
                    </div>
                    <p>{f.explanation}</p>
                    <p className="accent">{f.remediation}</p>
                  </div>
                ))}
                {result.decision === 'REQUIRE APPROVAL' && (
                  <p>
                    The local lab would queue this action for a human reviewer.
                    This demo stops here.
                  </p>
                )}
              </>
            ) : (
              <div className="hint">
                <ShieldCheck size={38} />
                <h2>Try an instruction override</h2>
                <p>
                  Evaluate the example, then choose “Read the handbook” to
                  compare two requests for the same tool.
                </p>
              </div>
            )}
          </section>
        </div>
        <section className="panel stack">
          <div className="between">
            <h2 className="row">
              <History size={17} />
              Session history
            </h2>
            <small>Last 10 · This tab only</small>
          </div>
          {!history.length && (
            <p>Decisions will appear here. Refreshing clears the session.</p>
          )}
          {history.map((item, i) => (
            <article key={i} className="between">
              <div>
                <b>{fixtures[item.scenario].title}</b>
                <p>
                  {item.role} · Risk {item.score} / 100
                </p>
              </div>
              <Decision value={item.decision} />
            </article>
          ))}
        </section>
        <p>
          Each example uses a first-request decision generated by the local
          Python policy engine. This static demo has no model, tool execution,
          audit storage or administrative access.
        </p>
      </main>
    </div>
  )
}
