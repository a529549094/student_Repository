<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import Api from '../services/api'
import { saveCurrentUser } from '../services/auth'
import { toast, validateForm } from '../utils/ui'

const router = useRouter()
const formElement = ref(null)
const usernameInput = ref(null)
const submitting = ref(false)
const credentials = reactive({ username: '', password: '' })

async function submitLogin() {
  if (submitting.value) {
    return
  }
  usernameInput.value.setCustomValidity(credentials.username.trim() ? '' : '请输入用户名')
  if (!validateForm(formElement.value)) {
    return
  }

  submitting.value = true
  try {
    const user = await Api.post('/auth/login', {
      username: credentials.username.trim(),
      password: credentials.password
    })
    saveCurrentUser(user)
    toast('登录成功，欢迎回来', 'success')
    await router.push({ name: 'home' })
  } catch {
    // 请求错误已由响应拦截器统一提示
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="container min-vh-100 d-flex align-items-center justify-content-center py-4">
    <section class="auth-card" aria-labelledby="loginTitle">
      <div class="text-center mb-4">
        <div class="auth-brand" aria-hidden="true">绩</div>
        <h1 class="h3 fw-bold mb-2" id="loginTitle">学生成绩管理系统</h1>
        <p class="text-secondary mb-0">登录后管理学生成绩与教师信息</p>
      </div>
      <form ref="formElement" id="loginForm" novalidate @submit.prevent="submitLogin">
        <div class="mb-3">
          <label for="loginUsername" class="form-label">用户名</label>
          <input
            ref="usernameInput"
            v-model="credentials.username"
            type="text"
            class="form-control form-control-lg"
            id="loginUsername"
            name="username"
            placeholder="请输入用户名"
            autocomplete="username"
            maxlength="50"
            required
            @input="usernameInput.setCustomValidity('')"
          >
          <div class="invalid-feedback">请输入用户名</div>
        </div>
        <div class="mb-4">
          <label for="loginPassword" class="form-label">密码</label>
          <input
            v-model="credentials.password"
            type="password"
            class="form-control form-control-lg"
            id="loginPassword"
            name="password"
            placeholder="请输入密码"
            autocomplete="current-password"
            maxlength="72"
            required
          >
          <div class="invalid-feedback">请输入密码</div>
        </div>
        <button type="submit" class="btn btn-primary btn-lg w-100" id="loginSubmit" :disabled="submitting">
          <span v-if="submitting" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
          {{ submitting ? '登录中...' : '登录' }}
        </button>
      </form>
      <p class="text-center text-secondary mt-4 mb-0">
        还没有账号？<RouterLink to="/register" class="text-decoration-none fw-semibold">立即注册</RouterLink>
      </p>
    </section>
  </main>
</template>
