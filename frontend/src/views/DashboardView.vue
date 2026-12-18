<script setup lang="ts">
import { ref } from 'vue'
import LessonTable from '../components/LessonTable.vue'
import LiveLog from '../components/LiveLog.vue'
import PruneAllConfirm from '../components/PruneAllConfirm.vue'
import { useSyncStore } from '../stores/sync'

const sync = useSyncStore()
const week = ref<string>('')  // '' = default (upcoming week on weekends)
const weeks = ref(1)
const keepPast = ref(false)
const pruneAll = ref(false)
const confirming = ref(false)

const weekValue = () => (week.value === '' ? null : Number(week.value))
const weeksValue = () => Math.min(8, Math.max(1, Math.floor(Number(weeks.value)) || 1))

function run() {
  if (pruneAll.value) confirming.value = true
  else go(false)
}
function go(confirmed: boolean) {
  confirming.value = false
  sync.start({ week: weekValue(), weeks: weeksValue(), keepPast: keepPast.value, pruneAll: pruneAll.value, confirmPruneAll: confirmed })
}
</script>

<template>
  <h2>Sync</h2>
  <section>
    <div class="row">
      <label>Starting week
        <select v-model="week" data-test="week">
          <option value="">Automatic</option>
          <option value="0">This week</option>
          <option value="1">Next week</option>
          <option value="2">In two weeks</option>
        </select>
      </label>
      <label>Number of weeks
        <input v-model.number="weeks" type="number" min="1" max="8" data-test="weeks" />
      </label>
    </div>
    <label><input v-model="keepPast" type="checkbox" /> Keep past events (skip cleanup)</label>
    <label><input v-model="pruneAll" type="checkbox" data-test="prune-all" /> Prune all, including manual events</label>

    <PruneAllConfirm v-if="confirming" @confirm="go(true)" @cancel="confirming = false" />
    <div v-else class="row">
      <button class="secondary" :disabled="sync.running" @click="sync.dryRun(weekValue(), weeksValue())">Preview</button>
      <button data-test="run" :disabled="sync.running" @click="run">{{ sync.running ? 'Syncing…' : 'Sync now' }}</button>
    </div>
    <p v-if="sync.error" class="error banner" role="alert">{{ sync.error }}</p>
  </section>

  <section v-if="sync.preview">
    <h3>Preview {{ sync.preview.week_start }} – {{ sync.preview.week_end }}</h3>
    <LessonTable v-for="k in sync.preview.kids" :key="k.name" :kid="k" />
  </section>

  <section v-if="sync.status">
    <h3>Run <span :class="sync.status === 'ok' ? 'ok' : sync.status === 'failed' ? 'error' : ''">{{ sync.status }}</span></h3>
    <LiveLog :events="sync.events" />
    <table v-if="sync.summary"><tbody>
      <tr><th>Kid</th><th>Status</th><th>Inserted</th><th>Replaced</th><th>Cleaned</th></tr>
      <tr v-for="k in sync.summary.kids" :key="k.name">
        <td>{{ k.name }}</td><td>{{ k.status }}<span v-if="k.error" class="error"> – {{ k.error }}</span></td>
        <td>{{ k.inserted }}</td><td>{{ k.deleted }}</td><td>{{ k.duplicates_pruned + k.past_pruned }}</td>
      </tr>
    </tbody></table>
  </section>
</template>
