export interface Labels { calendarPrefix: string; cancelledSuffix: string; teacherLabel: string; unknownSubject: string }
export interface Kid {
  name: string; server: string; school: string; username: string; student: string
  password?: string; hasPassword?: boolean
}
export interface Config { timezone: string; labels: Labels; kids: Kid[] }
export interface Diagnostic { level: 'error' | 'warning'; field: string; message: string }
export interface SaveResult { saved: boolean; diagnostics: Diagnostic[]; config: Config | null }
export interface Lesson { start: string; end: string; subject: string; teachers: string; rooms: string; cancelled: boolean }
export interface KidResult {
  name: string; status: string; fetched: number; deleted: number; inserted: number
  duplicates_pruned: number; past_pruned: number; calendar: string | null; error: string | null; lessons: Lesson[]
}
export interface RunSummary { week_start: string; week_end: string; dry_run: boolean; status: string; kids: KidResult[] }
export interface RunEvent {
  runId: string; ts: string; step: string; level: string; kid: string | null; message: string
  counters: Record<string, number>
}
export interface Run { runId: string; status: string; options: Record<string, unknown>; summary: RunSummary | null; events?: RunEvent[] }
export interface GoogleStatus { token: string; credentialsFile: boolean; flowRunning: boolean; flowError: string | null }
export interface SyncOptions { week: number | null; weeks: number; keepPast: boolean; pruneAll: boolean; confirmPruneAll: boolean }

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

async function req<T>(method: string, url: string, body?: unknown): Promise<T> {
  const res = await fetch(url, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const j = await res.json()
      detail = typeof j.detail === 'string' ? j.detail : 'Invalid request'
    } catch { /* keep statusText */ }
    throw new ApiError(res.status, detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  getConfig: () => req<Config>('GET', '/api/config'),
  saveConfig: (c: Config) => req<SaveResult>('PUT', '/api/config', c),
  google: () => req<GoogleStatus>('GET', '/api/auth/google'),
  startGoogle: () => req<{ started: boolean }>('POST', '/api/auth/google/start'),
  students: (kid: string) => req<{ id: number; name: string }[]>('GET', `/api/students/resolve?kid=${encodeURIComponent(kid)}`),
  dryRun: (week: number | null, weeks = 1) => req<RunSummary>('POST', '/api/sync/dry-run', { week, weeks }),
  startRun: (o: SyncOptions) => req<{ runId: string }>('POST', '/api/sync/run', o),
  runs: () => req<Run[]>('GET', '/api/sync/runs'),
  run: (id: string) => req<Run>('GET', `/api/sync/runs/${id}`),
  streamUrl: (id: string) => `/api/sync/stream/${id}`,
}
