<script setup lang="ts">
import type { EventItem } from '~/types/api'

definePageMeta({ middleware: 'organizer' })
useSeoMeta({ title: 'Изменить мероприятие', robots: 'noindex' })

const route = useRoute()
const user = useUser()
const id = computed(() => String(route.params.id))
const { data: event, error } = await useFetch<EventItem>(() => `/api/events/${id.value}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

const canManage = computed(() => !!event.value && !!user.value && (
  user.value.role === 'admin'
  || (user.value.role === 'organizer' && user.value.clubs.some(club => club.id === event.value!.club_id))
))
if (!canManage.value) {
  throw createError({ status: 403, statusText: 'Forbidden', message: 'Вы не можете изменять это мероприятие', fatal: true })
}
</script>

<template>
  <EventForm v-if="event" :event="event" />
</template>
