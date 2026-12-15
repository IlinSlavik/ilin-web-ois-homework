<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()
const slug = computed(() => String(route.params.slug))

const { data: club, error: clubError } = await useFetch<Club>(() => `/api/clubs/slug/${encodeURIComponent(slug.value)}`)
if (clubError.value) {
  const notFound = clubError.value.status === 404 || clubError.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого клуба нет' : 'Не удалось загрузить клуб',
    fatal: true,
  })
}

const { data: events, error: eventsError } = await useFetch<EventPage>('/api/events', {
  query: computed(() => ({ club_id: club.value?.id, size: 100 })),
})
if (eventsError.value) {
  throw createError({ status: 502, statusText: 'Bad Gateway', message: 'Не удалось загрузить мероприятия клуба', fatal: true })
}

const pageUrl = computed(() => `${config.public.siteUrl}/clubs/${slug.value}`)
useSeoMeta({
  title: () => club.value?.name,
  description: () => club.value?.description || `Мероприятия клуба ${club.value?.name ?? ''}`,
  ogTitle: () => club.value?.name,
  ogDescription: () => club.value?.description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: pageUrl,
  ogType: 'website',
  ogLocale: 'ru_RU',
})
</script>

<template>
  <section v-if="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p class="event__description">{{ club.description }}</p>

    <h2>Мероприятия клуба</h2>
    <p v-if="!events?.items.length" class="empty">У клуба пока нет мероприятий</p>
    <div v-else class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
  </section>
</template>
