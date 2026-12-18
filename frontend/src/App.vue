<script setup lang="ts">
import { useConfigStore } from './stores/config'
const cfg = useConfigStore()
</script>

<template>
  <header>
    <strong>Untis → Calendar sync</strong>
    <nav>
      <RouterLink to="/">Sync</RouterLink>
      <RouterLink to="/runs">History</RouterLink>
      <RouterLink to="/settings">Settings</RouterLink>
    </nav>
  </header>
  <main>
    <p v-if="cfg.error" class="banner error" role="alert">Cannot reach the server: {{ cfg.error }}</p>
    <RouterView />
  </main>
</template>
