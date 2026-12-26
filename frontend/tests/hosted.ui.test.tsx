import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from '../src/App'

vi.mock('../src/target', () => ({ hosted: true }))

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('the public entry offers a fresh simulation without operator credentials', async () => {
  const start = vi.fn(async () => new Response(null, { status: 429 }))
  vi.stubGlobal('fetch', start)
  render(<App />)
  expect(screen.queryByLabelText('Operator code')).toBeNull()
  expect(screen.queryByLabelText('Workspace')).toBeNull()
  fireEvent.click(screen.getByText('Start simulation'))
  expect((await screen.findByRole('alert')).textContent).toMatch(/try again/i)
  expect(start).toHaveBeenCalledWith(
    '/api/session',
    expect.objectContaining({ method: 'POST', body: '{}', cache: 'no-store' }),
  )
  expect(screen.getByText('Start simulation')).toBeTruthy()
})
