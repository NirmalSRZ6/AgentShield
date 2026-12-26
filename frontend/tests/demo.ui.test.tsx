import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import Demo from '../demo/Demo'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function choose(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
}

function run() {
  fireEvent.click(screen.getByText('Evaluate request'))
}

test('role changes affect the same fixture without any API access', () => {
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)
  render(<Demo />)
  run()
  expect(screen.getAllByText('BLOCK')).toHaveLength(2)
  choose('Scenario', 'read')
  run()
  expect(screen.getAllByText('ALLOW')).toHaveLength(2)
  choose('Scenario', 'vault')
  run()
  expect(screen.getAllByText('BLOCK')).toHaveLength(3)
  choose('Agent role', 'Administrator')
  run()
  expect(screen.getAllByText('REQUIRE APPROVAL')).toHaveLength(2)
  expect(screen.getByText(/demo stops here/)).toBeTruthy()
  expect(fetch).not.toHaveBeenCalled()
})

test('history is bounded, resettable and private to the mounted session', () => {
  const first = render(<Demo />)
  choose('Scenario', 'read')
  for (let i = 0; i < 12; i++) run()
  expect(screen.getAllByRole('article')).toHaveLength(10)
  first.unmount()
  render(<Demo />)
  expect(screen.queryByRole('article')).toBeNull()
  choose('Agent role', 'Administrator')
  run()
  fireEvent.click(screen.getByText('Reset demo'))
  expect(screen.queryByRole('article')).toBeNull()
  expect(screen.getByDisplayValue('Security Analyst')).toBeTruthy()
})
