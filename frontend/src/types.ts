import type { Workspace } from './api'
export type Agent = {
  id: string
  name: string
  role: string
  session: string
  active: boolean
}
export type Finding = {
  id: string
  time: string
  name: string
  category: string
  rule: string
  explanation: string
  remediation: string
  severity: string
  score: number
  decision: string
  weight: number
}
export type Verdict = {
  decision: string
  reason: string
  severity: string
  score: number
  findings: Finding[]
  scenario: string
  resource: string
  tool: string
  output?: string
  model: string
  version: number
}
export type Entry = Partial<Verdict> &
  Omit<Agent, 'active'> & {
    kind: string
    time: string
    agent: string
    previous: string
    hash: string
    parent?: string
    note?: string
    status?: string
    incident?: string
    settings?: unknown
    policy?: unknown
  }
export type Approval = {
  id: string
  event: string
  agent: string
  scenario: string
  status: string
  binding: string
  expires: string
  closed?: string
}
export type Incident = {
  id: string
  name: string
  created: string
  resolved: string | null
  severity: string
  status: string
  session: string
  events: string[]
  notes: { time: string; text: string }[]
}
export type Rule = {
  id?: string
  role: string
  tool: string
  resource: string
  decision: string
  enabled: boolean
}
export type Integrity = {
  ok: boolean
  position: number | null
  head: string
  count: number
}
export type Review = {
  servers: number
  findings: {
    category: string
    remediation: string
    severity: string
    server: number
  }[]
}
export type State = {
  space: Workspace
  events: Entry[]
  agents: Agent[]
  integrity: Integrity
  roles: string[]
  names: string[]
  tools: Record<string, string[]>
  cases: Record<
    string,
    {
      text: string
      source: string
      title: string
      tool: string
      resource: string
    }
  >
  matrix: Record<string, Record<string, string[]>>
  sensitive: string[]
  policies: Rule[]
  approvals: Approval[]
  incidents: Incident[]
  notes: string[]
  model: string
  version: number
  ttl: number
  limit: number
  ticket: string
  rules: Record<string, [string, number, string, string]>
  scoring: {
    medium: number
    high: number
    critical: number
    weights: Record<string, number>
  }
}
export type Report = {
  summary: string
  integrity: Integrity
  distribution: Record<string, number>
  statistics: Record<string, number>
  threats: Record<string, number>
  violations: Record<string, number>
  recommendations: string[]
  events: Entry[]
  incidents: { id: string; current_status: string; events: string[] }[]
}
