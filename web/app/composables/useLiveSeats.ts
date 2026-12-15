import type { MaybeRefOrGetter } from 'vue'
import type { EventItem } from '~/types/api'

export interface LiveEventState {
  free_seats: number
  status: string
}

export const useLiveSeats = () => useState<Record<number, LiveEventState>>('live-seats', () => ({}))
export const useLiveConnection = () => useState<'connected' | 'reconnecting'>('live-connection', () => 'reconnecting')
export const useLivePublishedEvents = () => useState<number[]>('live-published-events', () => [])

export function useFreeSeats(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'free_seats'>>) {
  const live = useLiveSeats()
  return computed(() => {
    const current = toValue(event)
    return live.value[current.id]?.free_seats ?? current.free_seats
  })
}

export function useLiveStatus(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'status'>>) {
  const live = useLiveSeats()
  return computed(() => {
    const current = toValue(event)
    return live.value[current.id]?.status ?? current.status
  })
}
