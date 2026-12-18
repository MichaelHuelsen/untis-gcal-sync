import { createRouter, createWebHistory } from 'vue-router'
import { useConfigStore } from './stores/config'
import SetupView from './views/SetupView.vue'
import DashboardView from './views/DashboardView.vue'
import RunsView from './views/RunsView.vue'
import SettingsView from './views/SettingsView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'dashboard', component: DashboardView },
    { path: '/setup', name: 'setup', component: SetupView },
    { path: '/runs', name: 'runs', component: RunsView },
    { path: '/settings', name: 'settings', component: SettingsView },
  ],
})

// First visit without kids -> wizard.
router.beforeEach(async (to) => {
  const cfg = useConfigStore()
  if (!cfg.loaded) await cfg.load()
  if (to.name !== 'setup' && !cfg.configured && !cfg.error) return { name: 'setup' }
})
