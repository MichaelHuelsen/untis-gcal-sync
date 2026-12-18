import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ConfigForm from '../components/ConfigForm.vue'
import { useConfigStore } from '../stores/config'
import type { Config } from '../api/client'

const initial: Config = {
  timezone: 'Europe/Berlin',
  labels: { calendarPrefix: 'T', cancelledSuffix: ' (x)', teacherLabel: 'Teacher', unknownSubject: 'Lesson' },
  kids: [],
}

describe('ConfigForm', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('starts with one blank kid and emits saved on success', async () => {
    const store = useConfigStore()
    const save = vi.spyOn(store, 'save').mockResolvedValue(true)
    const w = mount(ConfigForm, { props: { initial } })
    expect(w.findAll('fieldset').length).toBe(2) // one kid + labels
    await w.get('[data-test=name]').setValue('Anna')
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(save.mock.calls[0][0].kids[0].name).toBe('Anna')
    expect(w.emitted('saved')).toBeTruthy()
  })

  it('shows server diagnostics next to the field and does not emit', async () => {
    const store = useConfigStore()
    store.diagnostics = [{ level: 'error', field: 'kids[0].server', message: 'Use the bare host name' }]
    vi.spyOn(store, 'save').mockResolvedValue(false)
    const w = mount(ConfigForm, { props: { initial } })
    await w.get('form').trigger('submit')
    await flushPromises()
    expect(w.text()).toContain('Use the bare host name')
    expect(w.emitted('saved')).toBeFalsy()
  })
})
