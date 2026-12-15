export default defineEventHandler(async (event) => {
  const id = idParam(event)
  const answer = await callApi(event, `/api/events/${id}/registrations`)
  setResponseStatus(event, answer.status)
  if (answer.status !== 200 || !Array.isArray(answer.data)) return answer.data
  return answer.data.map((participant: { user_id: number, full_name: string, created_at: string }) => ({
    user_id: participant.user_id,
    full_name: participant.full_name,
    created_at: participant.created_at,
  }))
})
