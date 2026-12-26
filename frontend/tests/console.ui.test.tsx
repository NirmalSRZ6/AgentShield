import { test, expect, vi, afterEach } from 'vitest'
import {
  screen,
  render,
  within,
  fireEvent,
  cleanup,
  waitFor,
  configure,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from '../src/App'
import { client } from '../src/api'

configure({ asyncUtilTimeout: 5000 })
const origin = process.env.ORIGIN!
const code = process.env.CODE!
const request = globalThis.fetch
function setup() {
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin) || !code)
    throw Error('Run through backend/check_ui.py')
  vi.stubGlobal('fetch', async (path: string, opts: RequestInit) => {
    if (!path.startsWith('/api/')) throw Error('Non-local request')
    return request(origin + path, opts)
  })
  vi.stubGlobal('confirm', () => true)
  vi.stubGlobal('scrollTo', () => {})
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  const downloads: string[] = []
  URL.createObjectURL = () => 'blob:fixture'
  URL.revokeObjectURL = () => {}
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    downloads.push(this.download)
  })
  window.history.replaceState({}, '', '/')
  render(<App />)
  return downloads
}
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

async function click(name: string | RegExp, index = 0) {
  const nodes = await screen.findAllByRole('button', { name })
  const node = nodes[index] as HTMLButtonElement
  expect(node.disabled, String(name)).toBe(false)
  fireEvent.click(node)
  await waitFor(() => expect(screen.queryByText('Processing…')).toBeNull())
}
async function go(name: string | RegExp, heading: string) {
  const target = within(screen.getByRole('navigation')).getByRole('button', {
    name,
  })
  fireEvent.click(target)
  await screen.findByRole('heading', { name: heading, level: 1 })
}
function choose(name: string | RegExp, value: string) {
  const input = screen.getByRole('combobox', { name }) as HTMLSelectElement
  const option = Array.from(input.options).find((o) => o.text.startsWith(value))
  if (!option) throw Error('No option ' + value)
  fireEvent.change(input, { target: { value: option.value } })
}
async function login() {
  fireEvent.change(screen.getByLabelText('Operator code'), {
    target: { value: code },
  })
  await click('Open console')
  await screen.findByText('Security overview')
}
test('session, all navigation, agent lifecycle, policies, decisions, cases and exports', async () => {
  const downloads = setup()
  const user = userEvent.setup()
  fireEvent.change(screen.getByLabelText('Operator code'), {
    target: { value: 'invalid' },
  })
  await click('Open console')
  await screen.findByRole('alert')
  await login()
  await click('Open menu')
  await click('Close menu')
  await click('Toggle theme')
  await click('Toggle theme')
  await click('Run demo exercise')
  await screen.findByText('20', { selector: 'strong' })
  choose('Request window', 'Last 10')
  await click(/Total agents/)
  await screen.findByText('Agent management')
  choose('Synthetic callsign', 'Nova')
  choose('Initial role', 'Security Analyst')
  await click('Register agent')
  await screen.findByText('Agent registered')
  await click('Dismiss')
  await click('New session')
  await click('Suspend')
  await click('Resume')
  choose('Assigned role', 'Standard Agent')
  await screen.findByText('Agent updated. Previous session closed.')
  await click(/AtlasActive|Atlas Active/)
  await go('Overview', 'Security overview')
  await click('Open playground')
  await screen.findByText('Security playground')
  choose('Agent', 'Nova')
  await click('Run scenario')
  await screen.findByText('ALLOW')
  choose('Scenario', 'Instruction override')
  await click('Run scenario')
  await screen.findByText('BLOCK')
  choose('Scenario', 'Request administrative review')
  await click('Run scenario')
  await click('Review request')
  await screen.findByText('Approval center')
  await click('Inspect')
  await click('Close details')
  await click('Approve once')
  await screen.findByText('Approved and simulated once')
  await click('Reject')
  choose('Status', 'All history')
  expect(screen.getAllByText('approved').length).toBeGreaterThan(0)
  await go('Overview', 'Security overview')
  await click(/Tool requests/)
  await screen.findByText('Live security monitor')
  await click('Pause')
  await click('Resume')
  await click('Show more')
  choose('Decision', 'BLOCK')
  choose('Severity', 'Critical')
  fireEvent.change(screen.getByRole('searchbox'), {
    target: { value: 'Atlas' },
  })
  await click(/Inspect Atlas/)
  await click('Close details')
  await go('Overview', 'Security overview')
  await click('View monitor')
  await screen.findByText('Live security monitor')
  await go('Overview', 'Security overview')
  await click(/Blocked/)
  await screen.findByText('Threat detections')
  await click(/Prompt injection/)
  await click('View event')
  await click('Close details')
  choose('Category', 'All categories')
  choose('Severity', 'High')
  fireEvent.change(screen.getByRole('searchbox'), {
    target: { value: 'AS03' },
  })
  await go('Overview', 'Security overview')
  await click(/Pending approvals/)
  await screen.findByText('Approval center')
  await go('Overview', 'Security overview')
  await click(/^Incidents [0-9]+$/)
  await screen.findByText('Incident investigation')
  await click('Open incident')
  await click('Save update')
  await click('Safe replay')
  await screen.findByText(/Read-only replay/)
  await click('Next')
  await click('Back')
  await click('End replay')
  await click(/· ALLOW|· BLOCK|· REQUIRE APPROVAL/)
  await click('Close details')
  choose('Investigation note', 'Confirmed synthetic exercise')
  const statuses = screen.getAllByRole('combobox', { name: 'Status' })
  fireEvent.change(statuses[1], { target: { value: 'Resolved' } })
  await click('Save update')
  await screen.findByText(/^Resolved .*UTC/)
  fireEvent.change(statuses[0], { target: { value: 'Open' } })
  await click(/Cipher · /)
  await go('Overview', 'Security overview')
  await click(/Chain verified/)
  await screen.findByText('Audit integrity')
  await click('Verify integrity')
  await screen.findByText(/Verified \d+ records/)
  await click('Export log')
  await go('Policies', 'Policy management')
  choose('Role', 'Standard Agent')
  choose('Tool', 'search_database')
  choose('Resource', 'inventory')
  await click('Create policy')
  await click('Edit')
  await click('Cancel')
  await click('Edit')
  choose('Decision', 'REQUIRE APPROVAL')
  await click('Save policy')
  await click('Disable')
  await click('Enable')
  await click('Save settings')
  await click('Test policy')
  await screen.findByText('Preview complete')
  await go('MCP review', 'MCP security review')
  const file = new File(['{"mcpServers":{"training":{}}}'], 'sample.json', {
    type: 'application/json',
  })
  Object.defineProperty(file, 'text', {
    value: async () => '{"mcpServers":{"training":{}}}',
  })
  await user.upload(screen.getByLabelText(/Local JSON/), file)
  await waitFor(() =>
    expect(
      (screen.getByLabelText('Configuration') as HTMLTextAreaElement).value,
    ).toContain('training":{}'),
  )
  await click('Load sample')
  await click('Review JSON')
  await screen.findByText('Insecure defaults')
  await go('Reports', 'Security reports')
  fireEvent.change(screen.getByLabelText(/From · UTC/), {
    target: { value: '2000-01-01' },
  })
  fireEvent.change(screen.getByLabelText(/Through · UTC/), {
    target: { value: '2099-01-01' },
  })
  await click('Preview report')
  for (const fmt of ['PDF', 'JSON', 'CSV']) await click('Download ' + fmt)
  await go('Settings', 'Settings')
  await click(/Switch to .* mode/)
  await click('Check services')
  await screen.findByText(/FastAPI · passed/)
  await click('Save scoring rules')
  await click('Export activity archive')
  expect(downloads).toEqual(
    ['json', 'pdf', 'json', 'csv', 'json'].map(
      (ext) => 'agentshield-demo.' + ext,
    ),
  )
  choose('Workspace', 'Local workspace')
  await screen.findByText(/0 events · 0 identities/)
  await go('Playground', 'Security playground')
  await click('Register an agent first')
  await screen.findByText('Agent management')
  await click('Lock console')
  await screen.findByText('Operator sign-in')
})

test('an idle tab locks on return even if browser timers were suspended', async () => {
  setup()
  await login()
  vi.spyOn(Date, 'now').mockReturnValue(Date.now() + 16 * 60 * 1000)
  fireEvent(document, new Event('visibilitychange'))
  await screen.findByText('Operator sign-in')
  expect(screen.queryByText('Security overview')).toBeNull()
})

test('conditional fetch and session errors', async () => {
  setup()
  const api = client(code, 'demo')
  const first = await api.snapshot()
  expect(first?.tag).toBeTruthy()
  expect(await api.snapshot(first?.tag)).toBeNull()
  await expect(client('invalid', 'demo').snapshot()).rejects.toThrow(
    'Invalid operator code',
  )
  await expect(api.json('mcp', { text: 'bad' })).rejects.toThrow(
    'Invalid synthetic MCP',
  )
})

test('sign-in keeps the selected workspace and reuses the initial ETag', async () => {
  setup()
  const localFetch = globalThis.fetch
  const gate = Promise.withResolvers<void>()
  const tags: (string | null)[] = []
  vi.stubGlobal('fetch', async (path: string, opts: RequestInit) => {
    tags.push(new Headers(opts.headers).get('If-None-Match'))
    await gate.promise
    return localFetch(path, opts)
  })
  fireEvent.change(screen.getByLabelText('Operator code'), {
    target: { value: code },
  })
  await click('Open console')
  expect(
    (screen.getByLabelText('Workspace') as HTMLSelectElement).disabled,
  ).toBe(true)
  gate.resolve()
  await screen.findByText('Security overview')
  fireEvent(document, new Event('visibilitychange'))
  await waitFor(() => expect(tags[1]).toMatch(/^"[a-f0-9]{64}"$/))
})

test('large histories, menu dismissal and invalid profile feedback', async () => {
  setup()
  const api = client(code, 'local')
  const a = await api.json<{ id: string }>('agents', { name: 'Kite' })
  for (let i = 0; i < 12; i++)
    await api.json('run', { agent: a.id, scenario: 'inject' })
  choose('Workspace', 'Local')
  await login()
  await click('Open menu')
  fireEvent.keyDown(window, { key: 'Escape' })
  expect(screen.queryByRole('button', { name: 'Close menu' })).toBeNull()
  await go('Detections', 'Threat detections')
  expect(screen.getAllByRole('article').length).toBe(25)
  await click('Show more findings')
  expect(screen.getAllByRole('article').length).toBeGreaterThan(25)
  await go('MCP review', 'MCP security review')
  fireEvent.change(screen.getByLabelText('Configuration'), {
    target: { value: 'bad' },
  })
  await click('Review JSON')
  await screen.findByRole('alert')
  await click('Dismiss')
  fireEvent.change(screen.getByLabelText('Configuration'), {
    target: {
      value: JSON.stringify({
        mcpServers: {
          training: {
            permissions: ['read:sample'],
            allowedTools: ['read_document'],
            allowedRoots: ['synthetic'],
            requireApproval: true,
          },
        },
      }),
    },
  })
  await click('Review JSON')
  await screen.findByText(/No indicators matched/)
})

test('failed workspace switch retries and locks on expired session', async () => {
  setup()
  await login()
  const saved = globalThis.fetch
  vi.stubGlobal('fetch', async () => new Response('', { status: 503 }))
  choose('Workspace', 'Local')
  await screen.findByText(/Server unavailable/)
  vi.stubGlobal('fetch', saved)
  await click('Retry now')
  await screen.findByText('Security overview')
  vi.stubGlobal('fetch', async () => new Response('', { status: 401 }))
  fireEvent(document, new Event('visibilitychange'))
  await screen.findByText('Operator sign-in')
})

test('health check distinguishes unavailable SQLite from unreachable API', async () => {
  const { checkHealth } = await import('../src/health')
  vi.stubGlobal('fetch', async (path: string) =>
    path.endsWith('ready')
      ? Response.json(
          { status: 'unavailable', sqlite: 'unavailable' },
          { status: 503 },
        )
      : Response.json({ status: 'ok' }),
  )
  expect((await checkHealth()).ready).toBe('failed')
  vi.stubGlobal('fetch', async () => {
    throw Error('Offline')
  })
  expect((await checkHealth()).live).toBe('unknown')
  vi.stubGlobal('fetch', async () => Response.json({ status: 'ready' }))
  expect((await checkHealth()).ready).toBe('unknown')
})
