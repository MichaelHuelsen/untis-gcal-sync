import { defineStore } from 'pinia'
import { api, type Config, type Diagnostic, type GoogleStatus } from '../api/client'

export const useConfigStore = defineStore('config', {
  state: () => ({
    config: null as Config | null,
    google: null as GoogleStatus | null,
    diagnostics: [] as Diagnostic[],
    error: '' as string,
    loaded: false,
  }),
  getters: {
    configured: (s) => !!s.config && s.config.kids.length > 0,
  },
  actions: {
    async load() {
      try {
        this.config = await api.getConfig()
        this.google = await api.google()
        this.error = ''
      } catch (e) {
        this.error = (e as Error).message
      }
      this.loaded = true
    },
    async save(c: Config): Promise<boolean> {
      const r = await api.saveConfig(c)
      this.diagnostics = r.diagnostics
      if (r.saved) this.config = r.config
      return r.saved
    },
    async refreshGoogle() {
      this.google = await api.google()
    },
  },
})
