<script setup lang="ts">
import type { EventItem, Participant } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()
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

const liveStatus = useLiveStatus(() => event.value!)
const viewers = ref(0)
let viewersSource: EventSource | null = null
let viewersHiddenTimer: ReturnType<typeof setTimeout> | null = null
let viewersHiddenAt = 0

function connectViewers() {
  if (viewersSource || document.visibilityState === 'hidden') return
  viewersSource = new EventSource(`/api/live/events/${id.value}/viewers`)
  viewersSource.addEventListener('viewers', (message) => {
    const update = JSON.parse((message as MessageEvent).data) as { event_id: number, count: number }
    if (update.event_id === Number(id.value)) viewers.value = update.count
  })
}

function closeViewers() {
  viewersSource?.close()
  viewersSource = null
}

const onVisibilityChange = () => {
  if (document.visibilityState === 'hidden') {
    viewersHiddenAt = Date.now()
    if (viewersHiddenTimer) clearTimeout(viewersHiddenTimer)
    viewersHiddenTimer = setTimeout(() => {
      closeViewers()
      viewersHiddenTimer = null
    }, 60_000)
  }
  else {
    const wasHiddenLong = viewersHiddenAt > 0 && Date.now() - viewersHiddenAt >= 60_000
    if (viewersHiddenTimer) clearTimeout(viewersHiddenTimer)
    viewersHiddenTimer = null
    viewersHiddenAt = 0
    if (wasHiddenLong) closeViewers()
    connectViewers()
  }
}

watch(id, () => {
  closeViewers()
  viewers.value = 0
  connectViewers()
})

onMounted(() => {
  connectViewers()
  document.addEventListener('visibilitychange', onVisibilityChange)
})
onBeforeUnmount(() => {
  closeViewers()
  document.removeEventListener('visibilitychange', onVisibilityChange)
  if (viewersHiddenTimer) clearTimeout(viewersHiddenTimer)
})

const canManage = computed(() => !!event.value && !!user.value && (
  user.value.role === 'admin'
  || (user.value.role === 'organizer' && user.value.clubs.some(club => club.id === event.value!.club_id))
))
const participants = ref<Participant[]>([])
const participantsLoaded = ref(false)
const participantsError = ref('')

onMounted(async () => {
  if (!canManage.value || !event.value) return
  try {
    participants.value = await $fetch<Participant[]>(`/bff/events/${event.value.id}/participants`)
  }
  catch (cause) {
    participantsError.value = apiErrorMessage(cause)
  }
  finally {
    participantsLoaded.value = true
  }
})

function participantTime(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    timeZone: 'Asia/Tomsk', dateStyle: 'short', timeStyle: 'short',
  }).format(new Date(value))
}

const when = computed(() =>
  event.value ? `${formatDate(event.value.starts_at)}, ${formatTimeRange(event.value.starts_at, event.value.ends_at)}` : '',
)
const description = computed(() =>
  event.value ? `${when.value}, ${event.value.room.name}. ${event.value.description}` : '',
)

useSeoMeta({
  title: () => event.value?.title,
  description,
  ogTitle: () => event.value?.title,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogUrl: () => `${config.public.siteUrl}/events/${route.params.id}`,
  ogType: 'website',
  ogSiteName: 'WEB-ОИС',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <article v-if="event" class="event">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <p class="card__club"><NuxtLink :to="`/clubs/${event.club.slug}`">{{ event.club.name }}</NuxtLink></p>
    <span v-if="liveStatus !== 'published'" class="badge">{{ liveStatus === 'pending' ? 'На модерации' : (liveStatus === 'rejected' ? 'Отклонено' : 'Отменено') }}</span>
    <h1>{{ event.title }}</h1>

    <dl class="facts">
      <dt>Когда</dt>
      <dd>{{ when }}</dd>
      <dt>Где</dt>
      <dd>{{ event.room.name }}, {{ event.room.building }}</dd>
      <dt>Места</dt>
      <dd><SeatsLabel :event="event" show-capacity /></dd>
    </dl>

    <p class="event__description">{{ event.description }}</p>
    <div v-if="canManage" class="register">
      <NuxtLink class="button" :to="`/events/${event.id}/edit`">Изменить</NuxtLink>
    </div>
    <p class="form__hint">Сейчас смотрят: {{ viewers }}</p>
    <RegisterButton v-if="liveStatus === 'published'" :event="event" />

    <section v-if="canManage" class="participants">
      <h2>Участники<template v-if="participantsLoaded"> ({{ participants.length }})</template></h2>
      <p v-if="!participantsLoaded && !participantsError" class="form__hint">Загружаем список…</p>
      <p v-if="participantsError" class="form__error">{{ participantsError }}</p>
      <ol v-if="participantsLoaded && participants.length">
        <li v-for="person in participants" :key="person.user_id">
          {{ person.full_name }} — {{ participantTime(person.created_at) }}
        </li>
      </ol>
      <p v-else-if="participantsLoaded && !participants.length" class="empty">Пока никто не записался.</p>
    </section>
  </article>
</template>
