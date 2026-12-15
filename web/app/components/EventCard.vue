<script setup lang="ts">
import type { EventItem } from '~/types/api'

const props = defineProps<{ event: EventItem }>()
const liveStatus = useLiveStatus(() => props.event)
</script>

<template>
  <article v-if="liveStatus === 'published'" class="card">
    <p class="card__club"><NuxtLink :to="`/clubs/${event.club.slug}`">{{ event.club.name }}</NuxtLink></p>
    <h2 class="card__title">
      <NuxtLink :to="`/events/${event.id}`">{{ event.title }}</NuxtLink>
    </h2>
    <p class="card__when">
      {{ formatDate(event.starts_at) }} · {{ formatTimeRange(event.starts_at, event.ends_at) }}
    </p>
    <p class="card__where">{{ event.room?.name }}, {{ event.room?.building }}</p>
    <SeatsLabel :event="event" />
  </article>
</template>
