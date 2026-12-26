import type { State } from './types'

export class Unauthorized extends Error {}
export type Workspace = 'demo' | 'local'

export function client(code: string, space: Workspace, origin = '') {
  async function request(path: string, data?: unknown, tag?: string) {
    const res = await fetch(origin + '/api/lab/' + path, {
      headers: {
        Authorization: 'Bearer ' + code,
        'X-Workspace': space,
        'Content-Type': 'application/json',
        ...(tag ? { 'If-None-Match': tag } : {}),
      },
      method: data === undefined ? 'GET' : 'POST',
      body: JSON.stringify(data),
      signal: AbortSignal.timeout(35000),
      cache: 'no-store',
      redirect: 'error',
    })
    if (res.status === 304 && tag) return res
    if (res.status === 401)
      throw new Unauthorized(
        import.meta.env?.MODE === 'public-demo'
          ? 'Session unavailable. Reconnect to continue.'
          : 'Invalid operator code. Unlock again.',
      )
    if (!res.ok) {
      const problem = await res.json().catch(() => ({}))
      throw new Error(
        typeof problem.detail === 'string'
          ? problem.detail
          : 'Request failed (' + res.status + ')',
      )
    }
    return res
  }
  return {
    snapshot: async (tag?: string) => {
      const response = await request('state', undefined, tag)
      if (response.status === 304) return null
      const state: State = await response.json()
      if (
        state.space !== space ||
        !state.integrity ||
        !Array.isArray(state.events)
      )
        throw new Error('Invalid workspace response.')
      return { state, tag: response.headers.get('etag') ?? undefined }
    },
    json: async <T = unknown>(path: string, data?: unknown): Promise<T> =>
      (await request(path, data)).json(),
    file: async (path: string, data?: unknown) =>
      (await request(path, data)).blob(),
  }
}
