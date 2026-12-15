<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()
const fullName = ref('')
const email = ref('')
const password = ref('')
const errors = reactive({ full_name: '', email: '', password: '', general: '' })
const pending = ref(false)

const next = computed(() => {
  const value = String(route.query.next ?? '/')
  return value.startsWith('/') && !value.startsWith('//') && !value.startsWith('/\\') ? value : '/'
})

function clearErrors() {
  errors.full_name = ''
  errors.email = ''
  errors.password = ''
  errors.general = ''
}

function handleError(cause: unknown) {
  const error = cause as { statusCode?: number, status?: number, data?: { detail?: unknown } }
  const status = error.statusCode ?? error.status
  const detail = error.data?.detail
  if (status === 409) {
    errors.email = 'Этот email уже зарегистрирован'
    return
  }
  if (status === 422 && Array.isArray(detail)) {
    for (const item of detail as Array<{ loc?: Array<string | number>, msg?: string }>) {
      const field = item.loc?.at(-1)
      if (field === 'email') errors.email = 'Проверьте адрес почты'
      else if (field === 'password') errors.password = 'Пароль — не короче 15 символов'
      else if (field === 'full_name') errors.full_name = 'Укажите имя (не короче двух символов)'
    }
    return
  }
  errors.general = typeof detail === 'string' ? detail : 'Не удалось зарегистрироваться. Попробуйте ещё раз.'
}

async function submit() {
  clearErrors()
  pending.value = true
  try {
    user.value = await $fetch<User>('/bff/register', {
      method: 'POST',
      body: { full_name: fullName.value, email: email.value, password: password.value },
    })
    await navigateTo(next.value)
  }
  catch (cause) {
    handleError(cause)
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>
    <label class="field">
      <span>Имя</span>
      <input v-model.trim="fullName" autocomplete="name" required minlength="2" maxlength="200">
      <small v-if="errors.full_name" class="form__error">{{ errors.full_name }}</small>
    </label>
    <label class="field">
      <span>Email</span>
      <input v-model.trim="email" type="email" autocomplete="email" required>
      <small v-if="errors.email" class="form__error">{{ errors.email }}</small>
    </label>
    <label class="field">
      <span>Пароль</span>
      <input v-model="password" type="password" autocomplete="new-password" required minlength="15">
      <small class="form__hint">Не короче 15 символов.</small>
      <small v-if="errors.password" class="form__error">{{ errors.password }}</small>
    </label>
    <p v-if="errors.general" class="form__error" role="alert">{{ errors.general }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}</button>
  </form>
</template>
