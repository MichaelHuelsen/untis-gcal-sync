<script setup lang="ts">
import type { RunEvent } from '../api/client'
defineProps<{ events: RunEvent[] }>()
const counters = (c: Record<string, number>) => Object.entries(c).map(([k, v]) => `${k}=${v}`).join(' ')
</script>

<template>
  <pre class="log" aria-live="polite"><div v-for="(e, i) in events" :key="i" :class="e.level">{{ e.ts.slice(11, 19) }} {{ e.kid ? `[${e.kid}] ` : '' }}{{ e.message }} {{ counters(e.counters) }}</div><div v-if="!events.length">Waiting…</div></pre>
</template>
