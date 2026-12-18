<script setup lang="ts">
import { ref, computed, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'
import ConfigForm from '../components/ConfigForm.vue'
import LessonTable from '../components/LessonTable.vue'
import { useConfigStore } from '../stores/config'
import { useSyncStore } from '../stores/sync'

const router = useRouter()
const cfg = useConfigStore()
const sync = useSyncStore()
const step = ref(1)
const authError = ref('')
let poll: ReturnType<typeof setInterval> | undefined

const authorized = computed(() => ['valid', 'refreshable'].includes(cfg.google?.token ?? ''))

async function authorize() {
  authError.value = ''
  try {
    await api.startGoogle()
  } catch (e) {
    authError.value = (e as Error).message
    return
  }
  poll = setInterval(async () => {
    await cfg.refreshGoogle()
    if (!cfg.google?.flowRunning) clearInterval(poll)
  }, 1500)
}
onBeforeUnmount(() => clearInterval(poll))
</script>

<template>
  <h2>Setup</h2>
  <p class="muted">Step {{ step }} of 3</p>

  <section v-if="step === 1">
    <h3>1. Google Calendar access</h3>
    <p v-if="!cfg.google?.credentialsFile" class="warning banner">
      <code>credentials.json</code> not found in the project folder. Create a Desktop OAuth client as described in
      the README (step 2), then reload this page.
    </p>
    <p v-else-if="authorized" class="ok">✔ Authorized.</p>
    <template v-else>
      <p>A browser window opens on this computer to grant access.</p>
      <button :disabled="cfg.google?.flowRunning" @click="authorize">
        {{ cfg.google?.flowRunning ? 'Waiting for consent…' : 'Authorize Google' }}
      </button>
    </template>
    <p v-if="authError || cfg.google?.flowError" class="error banner">{{ authError || 'Authorization failed' }}</p>
    <p><button :disabled="!authorized" @click="step = 2">Next</button></p>
  </section>

  <section v-else-if="step === 2 && cfg.config">
    <h3>2. Kids &amp; logins</h3>
    <ConfigForm :initial="cfg.config" @saved="step = 3" />
  </section>

  <section v-else-if="step === 3">
    <h3>3. Test fetch</h3>
    <p>Fetches this week’s timetable without touching Google.</p>
    <button @click="sync.dryRun(0)">Preview current week</button>
    <p v-if="sync.error" class="error banner">{{ sync.error }}</p>
    <template v-if="sync.preview">
      <LessonTable v-for="k in sync.preview.kids" :key="k.name" :kid="k" />
    </template>
    <p><button :disabled="sync.preview?.status !== 'ok'" @click="router.push('/')">Finish</button></p>
  </section>
</template>
