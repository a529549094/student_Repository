<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import Api from '../services/api'
import { toast, validateForm } from '../utils/ui'

const router = useRouter()
const formElement = ref(null)
const usernameInput = ref(null)
const confirmInput = ref(null)
const submitting = ref(false)
const form = reactive({ username: '', password: '', confirmPassword: '' })

async function submitRegister() {
  if (submitting.value) {
    return
  }
  usernameInput.value.setCustomValidity(form.username.trim() ? '' : '请输入用户名')
  confirmInput.value.setCustomValidity(form.password === form.confirmPassword ? '' : '两次输入的密码不一致')
  if (!validateForm(formElement.value)) {
    return
  }

  submitting.value = true
  try {
    await Api.post('/auth/register', {
      username: form.username.trim(),
      password: form.password
    })
    toast('注册成功，请使用新账号登录', 'success')
    await router.push({ name: 'login' })
  } catch {
    // 请求错误已由响应拦截器统一提示
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="container min-vh-100 d-flex align-items-center justify-content-center py-4">
    <section class="auth-card" aria-labelledby="registerTitle">
      <div class="text-center mb-4">
        <div class="auth-brand" aria-hidden="true">绩</div>
        <h1 class="h3 fw-bold mb-2" id="registerTitle">创建新账号</h1>
        <p class="text-secondary mb-0">注册后即可使用成绩管理功能</p>
      </div>
      <form ref="formElement" id="registerForm" novalidate @submit.prevent="submitRegister">
        <div class="mb-3">
          <label for="registerUsername" class="form-label">用户名</label>
          <input
            ref="usernameInput"
            v-model="form.username"
            type="text"
            class="form-control form-control-lg"
            id="registerUsername"
            name="username"
            placeholder="请输入用户名"
            autocomplete="username"
            maxlength="50"
            required
            @input="usernameInput.setCustomValidity('')"
          >
          <div class="invalid-feedback">请输入用户名</div>
        </div>
        <div class="mb-3">
          <label for="registerPassword" class="form-label">密码</label>
          <input
            v-model="form.password"
            type="password"
            class="form-control form-control-lg"
            id="registerPassword"
            name="password"
            placeholder="请输入密码"
            autocomplete="new-password"
            maxlength="72"
            required
            @input="confirmInput.setCustomValidity('')"
          >
          <div class="invalid-feedback">请输入密码</div>
        </div>
        <div class="mb-4">
          <label for="registerConfirmPassword" class="form-label">确认密码</label>
          <input
            ref="confirmInput"
            v-model="form.confirmPassword"
            type="password"
            class="form-control form-control-lg"
            id="registerConfirmPassword"
            name="confirmPassword"
            placeholder="请再次输入密码"
            autocomplete="new-password"
            maxlength="72"
            required
            @input="confirmInput.setCustomValidity('')"
          >
          <div class="invalid-feedback">两次输入的密码必须一致</div>
        </div>
        <button type="submit" class="btn btn-primary btn-lg w-100" id="registerSubmit" :disabled="submitting">
          <span v-if="submitting" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
          {{ submitting ? '注册中...' : '注册' }}
        </button>
      </form>
      <p class="text-center text-secondary mt-4 mb-0">
        已有账号？<RouterLink to="/login" class="text-decoration-none fw-semibold">返回登录</RouterLink>
      </p>
    </section>
  </main>
</template>
