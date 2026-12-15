export default defineEventHandler(async (event) => {
  const id = idParam(event)
  const body = await readBody(event)
  return relayApi(event, `/api/events/${id}`, { method: 'PATCH', body })
})
