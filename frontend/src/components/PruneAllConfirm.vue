<script setup lang="ts">
defineEmits<{ confirm: []; cancel: [] }>()
</script>

<template>
  <div class="banner error" role="alertdialog" aria-label="Confirm prune all">
    <p><strong>Delete manual events too?</strong> “Prune all” removes every event before this week and all
      duplicates in the timetable calendars, including events you added by hand. This cannot be undone.</p>
    <button class="danger" @click="$emit('confirm')">Yes, prune everything</button>
    <button class="secondary" @click="$emit('cancel')">Cancel</button>
  </div>
</template>
