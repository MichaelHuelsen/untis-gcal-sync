<script setup lang="ts">
import { ref } from 'vue'
import ConfigForm from '../components/ConfigForm.vue'
import { useConfigStore } from '../stores/config'

const cfg = useConfigStore()
const saved = ref(false)
</script>

<template>
  <h2>Settings</h2>
  <p>Google: <span :class="['valid', 'refreshable'].includes(cfg.google?.token ?? '') ? 'ok' : 'error'">{{ cfg.google?.token }}</span></p>
  <ConfigForm v-if="cfg.config" :initial="cfg.config" @saved="saved = true" />
  <p v-if="saved" class="ok">Saved.</p>
</template>
