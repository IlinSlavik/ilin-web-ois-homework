import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
  const live = useLiveSeats()
  const connection = useLiveConnection()
  const publishedEvents = useLivePublishedEvents()
  const hasSnapshot = useState<boolean>('live-has-snapshot', () => false)
  let source: EventSource | null = null
  let hiddenTimer: ReturnType<typeof setTimeout> | null = null
  let hiddenAt = 0

  function connect() {
    if (source || document.visibilityState === 'hidden') return
    source = new EventSource('/api/live/seats')
    connection.value = 'reconnecting'

    source.addEventListener('open', () => {
      connection.value = 'connected'
    })
    source.addEventListener('error', () => {
      connection.value = source?.readyState === EventSource.OPEN ? 'connected' : 'reconnecting'
    })
    source.addEventListener('snapshot', (message) => {
      const items: SeatsUpdate[] = JSON.parse((message as MessageEvent).data)
      const next = Object.fromEntries(items.map(item => [item.event_id, {
        free_seats: item.free_seats,
        status: item.status,
      }]))
      if (hasSnapshot.value) {
        const newlyPublished = items
          .filter(item => item.status === 'published' && live.value[item.event_id]?.status !== 'published')
          .map(item => item.event_id)
        publishedEvents.value = [...new Set([...publishedEvents.value, ...newlyPublished])]
      }
      live.value = next
      hasSnapshot.value = true
    })
    source.addEventListener('seats', (message) => {
      const update: SeatsUpdate = JSON.parse((message as MessageEvent).data)
      const previousStatus = live.value[update.event_id]?.status
      if (update.status === 'published' && previousStatus !== 'published') {
        publishedEvents.value = [...new Set([...publishedEvents.value, update.event_id])]
      }
      live.value[update.event_id] = { free_seats: update.free_seats, status: update.status }
    })
  }

  function close() {
    source?.close()
    source = null
    connection.value = 'reconnecting'
  }

  onNuxtReady(() => {
    connect()
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'hidden') {
        hiddenAt = Date.now()
        if (hiddenTimer) clearTimeout(hiddenTimer)
        hiddenTimer = setTimeout(() => {
          close()
          hiddenTimer = null
        }, 60_000)
      }
      else {
        const wasHiddenLong = hiddenAt > 0 && Date.now() - hiddenAt >= 60_000
        if (hiddenTimer) clearTimeout(hiddenTimer)
        hiddenTimer = null
        hiddenAt = 0
        if (wasHiddenLong) close()
        connect()
      }
    })
  })
})
