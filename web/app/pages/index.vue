<script setup lang="ts">
import type { Club, EventItem, EventPage } from '~/types/api'

const PAGE_SIZE = 6
const route = useRoute()
const config = useRuntimeConfig()

const clubId = computed(() => Number(route.query.club) || undefined)
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const days7 = computed(() => route.query.days === '7')

// useState сериализует дату, рассчитанную на сервере, и повторно использует её при гидратации.
const tomskToday = useState('tomsk-today', () =>
  new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tomsk' }).format(new Date()),
)
const dateTo = computed(() => {
  const date = new Date(`${tomskToday.value}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + 7)
  return date.toISOString().slice(0, 10)
})

const { data: clubs } = await useFetch<Club[]>('/api/clubs')
const apiQuery = computed(() => ({
  club_id: clubId.value,
  page: page.value,
  size: PAGE_SIZE,
  ...(days7.value ? { date_from: tomskToday.value, date_to: dateTo.value } : {}),
}))
const { data: afisha, error } = await useFetch<EventPage>('/api/events', { query: apiQuery })
const publishedEvents = useLivePublishedEvents()

watch(publishedEvents, async (ids) => {
  if (!afisha.value || page.value !== 1) return
  for (const id of ids) {
    if (afisha.value.items.some(item => item.id === id)) continue
    try {
      const item = await $fetch<EventItem>(`/api/events/${id}`)
      if (clubId.value && item.club_id !== clubId.value) continue
      if (days7.value) {
        const itemDate = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tomsk' }).format(new Date(item.starts_at))
        if (itemDate < tomskToday.value || itemDate > dateTo.value) continue
      }
      const items = [...afisha.value.items, item].sort((a, b) => a.starts_at.localeCompare(b.starts_at))
      afisha.value = { ...afisha.value, items: items.slice(0, PAGE_SIZE), total: afisha.value.total + 1 }
    }
    catch {
      // A publication can be reverted before the detail request reaches the API.
    }
  }
}, { deep: true })

if (error.value) {
  throw createError({ status: 502, statusText: 'Bad Gateway', message: 'Не удалось загрузить афишу', fatal: true })
}

const pages = computed(() => Math.ceil((afisha.value?.total ?? 0) / PAGE_SIZE))

function afishaLink(club?: number, toPage = 1, withinSevenDays = days7.value) {
  const query: Record<string, string> = {}
  if (club) query.club = String(club)
  if (toPage > 1) query.page = String(toPage)
  if (withinSevenDays) query.days = '7'
  return { path: '/', query }
}

const description = 'Лекции, турниры, кино и мастер-классы студенческих клубов. Записаться можно онлайн.'
useSeoMeta({
  title: 'Афиша',
  description,
  ogTitle: 'Афиша студенческих клубов · WEB-ОИС',
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: config.public.siteUrl,
  ogType: 'website',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <div>
    <h1>Афиша</h1>

    <nav class="filters" aria-label="Клубы">
      <NuxtLink :to="afishaLink(undefined)" class="chip" :class="{ 'chip--active': !clubId }">Все</NuxtLink>
      <NuxtLink
        v-for="club in clubs"
        :key="club.id"
        :to="afishaLink(club.id)"
        class="chip"
        :class="{ 'chip--active': club.id === clubId }"
      >
        {{ club.name }}
      </NuxtLink>
    </nav>

    <nav class="filters" aria-label="Даты">
      <NuxtLink :to="afishaLink(clubId, 1, false)" class="chip" :class="{ 'chip--active': !days7 }">
        Все даты
      </NuxtLink>
      <NuxtLink :to="afishaLink(clubId, 1, true)" class="chip" :class="{ 'chip--active': days7 }">
        Ближайшие 7 дней
      </NuxtLink>
    </nav>

    <p v-if="!afisha?.items.length" class="empty">Здесь пока пусто — загляните позже.</p>

    <div v-else class="grid">
      <EventCard v-for="event in afisha.items" :key="event.id" :event="event" />
    </div>

    <nav v-if="pages > 1" class="pager" aria-label="Страницы">
      <NuxtLink v-if="page > 1" :to="afishaLink(clubId, page - 1)">← Раньше</NuxtLink>
      <span>Страница {{ page }} из {{ pages }}</span>
      <NuxtLink v-if="page < pages" :to="afishaLink(clubId, page + 1)">Позже →</NuxtLink>
    </nav>
  </div>
</template>
