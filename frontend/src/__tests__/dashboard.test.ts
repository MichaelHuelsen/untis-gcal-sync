import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import DashboardView from '../views/DashboardView.vue'
import { useSyncStore } from '../stores/sync'

describe('DashboardView', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('starts a plain sync without confirmation', async () => {
    const sync = useSyncStore()
    const start = vi.spyOn(sync, 'start').mockResolvedValue()
    const w = mount(DashboardView)
    await w.get('[data-test=run]').trigger('click')
    expect(start).toHaveBeenCalledWith({ week: null, weeks: 1, keepPast: false, pruneAll: false, confirmPruneAll: false })
  })

  it('requires explicit confirmation before prune-all', async () => {
    const sync = useSyncStore()
    const start = vi.spyOn(sync, 'start').mockResolvedValue()
    const w = mount(DashboardView)
    await w.get('[data-test=prune-all]').setValue(true)
    await w.get('[data-test=week]').setValue('1')
    await w.get('[data-test=weeks]').setValue(3)
    await w.get('[data-test=run]').trigger('click')
    expect(start).not.toHaveBeenCalled()
    expect(w.text()).toContain('Delete manual events too?')

    await w.get('button.secondary:last-of-type').trigger('click')  // cancel
    expect(start).not.toHaveBeenCalled()

    await w.get('[data-test=run]').trigger('click')
    await w.get('button.danger').trigger('click')
    expect(start).toHaveBeenCalledWith({ week: 1, weeks: 3, keepPast: false, pruneAll: true, confirmPruneAll: true })
  })
})
