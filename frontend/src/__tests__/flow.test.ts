import { describe, it, expect, vi, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useSyncStore } from '../stores/sync'

// Happy path through the store: start run -> SSE events -> finished summary.
class FakeEventSource {
  static CLOSED = 2
  static last: FakeEventSource
  readyState = 1
  listeners: Record<string, (m: MessageEvent) => void> = {}
  onerror: (() => void) | null = null
  constructor(public url: string) { FakeEventSource.last = this }
  addEventListener(t: string, fn: (m: MessageEvent) => void) { this.listeners[t] = fn }
  close() { this.readyState = 2 }
  emit(t: string, data: unknown) { this.listeners[t](new MessageEvent(t, { data: JSON.stringify(data) })) }
}

describe('sync happy path', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.stubGlobal('EventSource', FakeEventSource)
  })

  it('streams events and ends with the run summary', async () => {
    const summary = { week_start: 'a', week_end: 'b', dry_run: false, status: 'ok', kids: [] }
    vi.stubGlobal('fetch', vi.fn(async (url: string) => {
      const body = url.endsWith('/run') ? { runId: 'r1' } : { runId: 'r1', status: 'ok', summary }
      return { ok: true, json: async () => body }
    }))
    const s = useSyncStore()
    await s.start({ week: 0, weeks: 1, keepPast: false, pruneAll: false, confirmPruneAll: false })
    expect(s.running).toBe(true)
    FakeEventSource.last.emit('kid_sync_done', { step: 'kid_sync_done', message: 'synced', level: 'info', ts: 't', counters: {} })
    expect(s.events).toHaveLength(1)
    FakeEventSource.last.emit('end', { status: 'ok' })
    await vi.waitFor(() => expect(s.summary).toEqual(summary))
    expect(s.running).toBe(false)
    expect(s.status).toBe('ok')
  })

  it('surfaces server refusal (e.g. run already active)', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 409, statusText: 'Conflict', json: async () => ({ detail: 'A sync is already running' }) })))
    const s = useSyncStore()
    await s.start({ week: null, weeks: 1, keepPast: false, pruneAll: false, confirmPruneAll: false })
    expect(s.error).toBe('A sync is already running')
    expect(s.running).toBe(false)
  })
})
