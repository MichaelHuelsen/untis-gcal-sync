import { defineStore } from 'pinia'
import { api, type Run, type RunEvent, type RunSummary, type SyncOptions } from '../api/client'

const STEPS = ['run_started', 'kid_fetch_done', 'kid_sync_done', 'kid_failed', 'cleanup_done', 'run_failed', 'run_finished']

export const useSyncStore = defineStore('sync', {
  state: () => ({
    events: [] as RunEvent[],
    runId: '' as string,
    running: false,
    status: '' as string,
    summary: null as RunSummary | null,
    preview: null as RunSummary | null,
    error: '',
    history: [] as Run[],
  }),
  actions: {
    async dryRun(week: number | null, weeks = 1) {
      this.error = ''
      this.preview = null
      try {
        this.preview = await api.dryRun(week, weeks)
      } catch (e) {
        this.error = (e as Error).message
      }
    },
    async start(opts: SyncOptions) {
      this.error = ''
      this.events = []
      this.summary = null
      this.status = 'running'
      try {
        const { runId } = await api.startRun(opts)
        this.runId = runId
        this.running = true
        this.follow(runId)
      } catch (e) {
        this.status = ''
        this.error = (e as Error).message
      }
    },
    follow(runId: string) {
      const es = new EventSource(api.streamUrl(runId))
      const onEvent = (m: Event) => { this.events.push(JSON.parse((m as MessageEvent).data)) }
      STEPS.forEach((s) => es.addEventListener(s, onEvent))
      es.addEventListener('end', async (m) => {
        es.close()
        this.status = JSON.parse((m as MessageEvent).data).status
        this.running = false
        this.summary = (await api.run(runId)).summary
      })
      es.onerror = () => {
        // The server closes the stream when the run is over; only report if still running.
        if (this.running && es.readyState === EventSource.CLOSED) {
          this.running = false
          this.error = 'Lost connection to the server'
        }
      }
    },
    async loadHistory() {
      this.history = await api.runs()
    },
  },
})
