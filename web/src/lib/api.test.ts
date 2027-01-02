import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// supabase.ts throws at import without VITE_ env vars; the client only needs a session token.
vi.mock('./supabase', () => ({
  supabase: {
    auth: { getSession: async () => ({ data: { session: { access_token: 'test-jwt' } } }) },
  },
}))

import {
  BffError,
  GET_RETRY_DELAY_MS,
  createApiKey,
  getAccount,
  ingestCsv,
  revokeApiKey,
} from './api'

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.useFakeTimers()
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

// Runs a call to completion while advancing past the retry delay.
async function settle<T>(p: Promise<T>): Promise<T> {
  p.catch(() => {}) // asserted by the caller; stops an unhandled-rejection report meanwhile
  await vi.advanceTimersByTimeAsync(GET_RETRY_DELAY_MS + 1)
  return p
}

describe('GET retry on 5xx', () => {
  it('retries a GET once after a 500 and returns the second answer', async () => {
    const account = { org_id: 'o', quota: 1000, usage_this_month: 3 }
    fetchMock
      .mockResolvedValueOnce(new Response('Internal error', { status: 500 }))
      .mockResolvedValueOnce(json(200, account))
    await expect(settle(getAccount())).resolves.toEqual(account)
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('retries a GET after a 502 edge error', async () => {
    fetchMock
      .mockResolvedValueOnce(new Response('', { status: 502 }))
      .mockResolvedValueOnce(json(200, { org_id: 'o', quota: 1, usage_this_month: 0 }))
    await settle(getAccount())
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('retries only once: a second 5xx surfaces as an error', async () => {
    fetchMock.mockResolvedValue(json(500, { detail: 'boom' }))
    const p = settle(getAccount())
    await expect(p).rejects.toBeInstanceOf(BffError)
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })

  it('does not retry a GET that got a 4xx', async () => {
    fetchMock.mockResolvedValue(json(404, { detail: 'nope' }))
    await expect(settle(getAccount())).rejects.toMatchObject({ status: 404 })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('does not retry a GET that succeeded', async () => {
    fetchMock.mockResolvedValue(json(200, { org_id: 'o', quota: 1, usage_this_month: 0 }))
    await settle(getAccount())
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})

describe('never retries a write', () => {
  it('POST (create API key) is sent once even on a 500', async () => {
    fetchMock.mockResolvedValue(json(500, { detail: 'boom' }))
    await expect(settle(createApiKey('k'))).rejects.toBeInstanceOf(BffError)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0][1]?.method).toBe('POST')
  })

  it('POST (CSV ingest) is sent once even on a 503', async () => {
    fetchMock.mockResolvedValue(new Response('', { status: 503 }))
    const file = new File(['review_text\nok'], 'r.csv', { type: 'text/csv' })
    await expect(settle(ingestCsv(file))).rejects.toThrow()
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('DELETE (revoke key) is sent once even on a 500', async () => {
    fetchMock.mockResolvedValue(json(500, { detail: 'boom' }))
    await expect(settle(revokeApiKey('id-1'))).rejects.toBeInstanceOf(BffError)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0][1]?.method).toBe('DELETE')
  })
})
