export type Check = 'passed' | 'failed' | 'unknown'
export type Result = { live: Check; ready: Check; checkedAt: Date }

async function probe(name: 'live' | 'ready'): Promise<Check> {
  try {
    const response = await fetch(`/api/health/${name}`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(4000),
      redirect: 'error',
    })
    const data: unknown = await response.json()
    if (!data || typeof data !== 'object' || !('status' in data))
      return 'unknown'
    if (name === 'live') {
      return response.status === 200 && data.status === 'ok'
        ? 'passed'
        : 'unknown'
    }
    if (!('sqlite' in data)) return 'unknown'
    if (
      response.status === 200 &&
      data.status === 'ready' &&
      data.sqlite === 'ok'
    ) {
      return 'passed'
    }
    if (
      response.status === 503 &&
      data.status === 'unavailable' &&
      data.sqlite === 'unavailable'
    ) {
      return 'failed'
    }
  } catch {
    // No valid response means the underlying component's state is unknown.
  }
  return 'unknown'
}

export async function checkHealth(): Promise<Result> {
  const [live, ready] = await Promise.all([probe('live'), probe('ready')])
  return { live, ready, checkedAt: new Date() }
}
