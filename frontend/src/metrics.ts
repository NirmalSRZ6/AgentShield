import type { Entry, State } from './types'
export const levels = ['Low', 'Medium', 'High', 'Critical']
export const choices = ['ALLOW', 'BLOCK', 'REQUIRE APPROVAL']
export function metrics(s: State) {
  const requests = s.events.filter((e) => e.kind === 'request')
  const counts = levels.map(
    (l) => requests.filter((e) => e.severity === l).length,
  )
  return {
    requests,
    counts,
    active: s.agents.filter((a) => a.active).length,
    blocked: requests.filter((e) => e.decision === 'BLOCK').length,
    pending: s.approvals.filter((i) => i.status === 'pending').length,
  }
}
export function filterEvents(
  rows: Entry[],
  search: string,
  decision: string,
  level: string,
) {
  const term = search.toLowerCase().trim()
  return rows.filter(
    (e) =>
      (!decision || e.decision === decision) &&
      (!level || e.severity === level) &&
      (!term ||
        [
          e.id,
          e.session,
          e.name,
          e.agent,
          e.kind,
          e.decision,
          e.resource,
          e.tool,
          e.scenario,
          e.hash,
          e.reason,
          ...(e.findings ?? []).map((f) => f.category),
        ]
          .join(' ')
          .toLowerCase()
          .includes(term)),
  )
}
export function utc(iso: string) {
  return iso.slice(0, 19).replace('T', ' ') + ' UTC'
}
