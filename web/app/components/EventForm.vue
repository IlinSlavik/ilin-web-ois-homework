<script setup lang="ts">
import type { Club, EventItem } from '~/types/api'

const props = defineProps<{ event?: EventItem }>()
const { data: loadedOptions } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
const options = loadedOptions.value ?? { clubs: [] as Club[], rooms: [] as Room[] }

function tomskParts(value?: string) {
  if (!value) return { date: '', time: '18:00' }
  const instant = new Date(value)
  const date = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tomsk' }).format(instant)
  const time = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Tomsk', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).format(instant)
  return { date, time }
}

const startParts = tomskParts(props.event?.starts_at)
const endParts = tomskParts(props.event?.ends_at)
const form = reactive({
  title: props.event?.title ?? '',
  description: props.event?.description ?? '',
  club_id: props.event?.club_id ?? (options.clubs.length === 1 ? options.clubs[0]!.id : null),
  room_id: props.event?.room_id ?? null as number | null,
  date: startParts.date,
  endDate: endParts.date || startParts.date,
  start: startParts.time,
  end: endParts.time === '18:00' && !props.event ? '20:00' : endParts.time,
  capacity: props.event?.capacity ?? 30,
})
const room = computed(() => options.rooms.find(item => item.id === form.room_id))
const error = ref('')
const pending = ref(false)
const tomsk = (date: string, time: string) => `${date}T${time}:00+07:00`

async function submit() {
  error.value = ''
  pending.value = true
  try {
    const body = {
      title: form.title,
      description: form.description,
      room_id: form.room_id,
      starts_at: tomsk(form.date, form.start),
      ends_at: tomsk(form.endDate, form.end),
      capacity: form.capacity,
      ...(!props.event ? { club_id: form.club_id } : {}),
    }
    const saved = props.event
      ? await $fetch<EventItem>(`/bff/events/${props.event.id}`, { method: 'PATCH', body })
      : await $fetch<EventItem>('/bff/events', { method: 'POST', body })
    await navigateTo(`/events/${saved.id}`)
  }
  catch (cause) {
    error.value = apiErrorMessage(cause)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <form class="form form--wide" @submit.prevent="submit">
    <h1>{{ event ? 'Изменить мероприятие' : 'Новое мероприятие' }}</h1>

    <label class="field">
      <span>Название</span>
      <input v-model.trim="form.title" required minlength="3" maxlength="200">
    </label>

    <label class="field">
      <span>Описание</span>
      <textarea v-model.trim="form.description" rows="4" maxlength="5000" />
    </label>

    <div class="form__row">
      <label class="field">
        <span>Клуб</span>
        <select v-model.number="form.club_id" required :disabled="!!event">
          <option :value="null" disabled>Выберите клуб</option>
          <option v-for="club in options.clubs" :key="club.id" :value="club.id">{{ club.name }}</option>
        </select>
      </label>
      <label class="field">
        <span>Аудитория</span>
        <select v-model.number="form.room_id" required>
          <option :value="null" disabled>Выберите аудиторию</option>
          <option v-for="item in options.rooms" :key="item.id" :value="item.id">{{ item.name }} — до {{ item.capacity }} мест</option>
        </select>
      </label>
    </div>

    <div class="form__row">
      <label class="field">
        <span>Дата начала</span>
        <input v-model="form.date" type="date" required>
      </label>
      <label class="field">
        <span>Начало</span>
        <input v-model="form.start" type="time" required>
      </label>
      <label class="field">
        <span>Дата окончания</span>
        <input v-model="form.endDate" type="date" required>
      </label>
      <label class="field">
        <span>Конец</span>
        <input v-model="form.end" type="time" required>
      </label>
      <label class="field">
        <span>Мест</span>
        <input v-model.number="form.capacity" type="number" required min="1" :max="room?.capacity ?? 1000">
      </label>
    </div>

    <p class="form__hint">Время — по Томску. После создания мероприятие уходит на модерацию.</p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Сохраняем…' : (event ? 'Сохранить' : 'Создать') }}</button>
  </form>
</template>
