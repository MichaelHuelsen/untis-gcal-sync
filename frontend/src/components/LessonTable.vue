<script setup lang="ts">
import type { KidResult } from '../api/client'
defineProps<{ kid: KidResult }>()
const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { weekday: 'short' })
const time = (iso: string) => iso.slice(11, 16)
</script>

<template>
  <h4>{{ kid.name }} <span class="muted">({{ kid.fetched }} lessons)</span></h4>
  <p v-if="kid.error" class="error banner">{{ kid.error }}</p>
  <table v-if="kid.lessons.length"><tbody>
    <tr v-for="(l, i) in kid.lessons" :key="i" :class="{ cancelled: l.cancelled }">
      <td>{{ day(l.start) }}</td><td>{{ time(l.start) }}–{{ time(l.end) }}</td>
      <td>{{ l.subject }}</td><td>{{ l.rooms }}</td><td>{{ l.teachers }}</td>
    </tr>
  </tbody></table>
</template>
