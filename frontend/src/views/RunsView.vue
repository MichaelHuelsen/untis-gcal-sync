<script setup lang="ts">
import { onMounted } from 'vue'
import { useSyncStore } from '../stores/sync'

const sync = useSyncStore()
onMounted(() => sync.loadHistory())
</script>

<template>
  <h2>History</h2>
  <p v-if="!sync.history.length" class="muted">No runs yet.</p>
  <section v-for="r in sync.history" :key="r.runId">
    <strong>{{ r.summary?.week_start }} – {{ r.summary?.week_end }}</strong>
    <span :class="r.status === 'ok' ? 'ok' : 'error'"> {{ r.status }}</span>
    <span v-if="r.summary?.dry_run" class="muted"> (dry run)</span>
    <ul>
      <li v-for="k in r.summary?.kids ?? []" :key="k.name">
        {{ k.name }}: {{ k.status }}, inserted {{ k.inserted }}, replaced {{ k.deleted }}
        <span v-if="k.error" class="error">{{ k.error }}</span>
      </li>
    </ul>
  </section>
</template>
