<script setup lang="ts">
import { reactive, computed } from 'vue'
import type { Config, Kid } from '../api/client'
import { useConfigStore } from '../stores/config'

const props = defineProps<{ initial: Config }>()
const emit = defineEmits<{ saved: [] }>()
const store = useConfigStore()

const form = reactive<Config>(JSON.parse(JSON.stringify(props.initial)))
if (!form.kids.length) form.kids.push(blankKid())

function blankKid(): Kid {
  return { name: '', server: '', school: '', username: '', password: '', student: 'self' }
}
const errorFor = computed(() => (field: string) =>
  store.diagnostics.find((d) => d.level === 'error' && d.field === field)?.message)
const warnings = computed(() => store.diagnostics.filter((d) => d.level === 'warning'))
const errors = computed(() => store.diagnostics.filter((d) => d.level === 'error'))

async function save() {
  if (await store.save(JSON.parse(JSON.stringify(form)))) emit('saved')
}
</script>

<template>
  <form @submit.prevent="save">
    <label>Timezone <input v-model="form.timezone" /></label>
    <span v-if="errorFor('timezone')" class="error">{{ errorFor('timezone') }}</span>

    <fieldset v-for="(kid, i) in form.kids" :key="i">
      <legend>Kid {{ i + 1 }}</legend>
      <div class="row">
        <label>Name (calendar name) <input v-model="kid.name" data-test="name" /></label>
        <label>Login <input v-model="kid.username" autocomplete="off" /></label>
        <label>
          Password
          <input v-model="kid.password" type="password" autocomplete="new-password"
                 :placeholder="kid.hasPassword ? 'unchanged' : ''" />
        </label>
      </div>
      <div class="row">
        <label>Server <input v-model="kid.server" placeholder="xyz.webuntis.com" /></label>
        <label>School <input v-model="kid.school" /></label>
        <label>Student <input v-model="kid.student" placeholder="self or numeric id" /></label>
      </div>
      <p v-for="f in ['name','server','school','username','password','student']" :key="f">
        <span v-if="errorFor(`kids[${i}].${f}`)" class="error">{{ errorFor(`kids[${i}].${f}`) }}</span>
      </p>
      <button v-if="form.kids.length > 1" type="button" class="secondary" @click="form.kids.splice(i, 1)">Remove</button>
    </fieldset>
    <button type="button" class="secondary" @click="form.kids.push(blankKid())">+ Add kid</button>

    <fieldset>
      <legend>Calendar texts</legend>
      <p class="warning banner">
        Changing the prefix creates new calendars; the old ones stay behind.
      </p>
      <div class="row">
        <label>Calendar prefix <input v-model="form.labels.calendarPrefix" /></label>
        <label>Cancelled suffix <input v-model="form.labels.cancelledSuffix" /></label>
        <label>Teacher label <input v-model="form.labels.teacherLabel" /></label>
        <label>Unknown subject <input v-model="form.labels.unknownSubject" /></label>
      </div>
    </fieldset>

    <p v-for="d in errors.filter((d) => !/^kids\[|timezone/.test(d.field))" :key="d.field" class="error">{{ d.message }}</p>
    <p v-for="d in warnings" :key="d.field" class="warning banner">{{ d.message }}</p>
    <button type="submit">Save</button>
  </form>
</template>
