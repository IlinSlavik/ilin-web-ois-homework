import type { User } from '~/types/api'

export default defineEventHandler(async (event) => {
  const body = await readBody<{ email: string, full_name: string, password: string }>(event)
  const registration = await callApi<User>(event, '/api/auth/register', { method: 'POST', body })
  if (registration.status !== 201) {
    setResponseStatus(event, registration.status)
    return registration.data
  }

  // Registration and login are one browser-to-BFF operation. The API sets the session cookie on login.
  const login = await callApi<User>(event, '/api/auth/login', {
    method: 'POST',
    body: { email: body.email, password: body.password },
  })
  if (login.status !== 201) {
    setResponseStatus(event, 503)
    return { detail: 'Регистрация сохранена, но автоматический вход не удался. Войдите со своими данными.' }
  }
  return login.data
})
