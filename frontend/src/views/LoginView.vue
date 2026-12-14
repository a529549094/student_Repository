<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import AuthCard from '../components/AuthCard.vue'
import Api from '../services/api'
import { saveCurrentUser } from '../services/auth'
import { toast } from '../utils/ui'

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
  formElement.value.classList.add('was-validated')
  if (!formElement.value.checkValidity()) {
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
  <AuthCard
    class="login-page"
    title-id="loginTitle"
    title="学生成绩管理系统"
    subtitle="登录后管理学生成绩与教师信息"
  >
    <form ref="formElement" class="login-form" id="loginForm" novalidate @submit.prevent="submitLogin">
      <div class="mb-3">
        <label for="loginUsername" class="form-label">用户名</label>
        <input
          ref="usernameInput"
          v-model="credentials.username"
          type="text"
          class="form-control login-input"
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
          class="form-control login-input"
          id="loginPassword"
          name="password"
          placeholder="请输入密码"
          autocomplete="current-password"
          maxlength="72"
          required
        >
        <div class="invalid-feedback">请输入密码</div>
      </div>
      <button type="submit" class="btn btn-primary login-submit w-100" id="loginSubmit" :disabled="submitting">
        <span v-if="submitting" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
        {{ submitting ? '登录中...' : '登录' }}
      </button>
    </form>
    <template #footer>
      还没有账号？<RouterLink to="/register" class="register-link fw-semibold">立即注册</RouterLink>
    </template>
  </AuthCard>
</template>

<style scoped>
.login-page {
    max-width: none;
    background: #f3f4f6;
}

.login-page :deep(.auth-card) {
    max-width: 460px;
    padding: 2.5rem 3rem;
    border-radius: 16px;
    box-shadow: 0 20px 45px rgba(15, 23, 42, 0.08), 0 3px 10px rgba(15, 23, 42, 0.04);
}

.login-page :deep(.auth-card > header) {
    margin-bottom: 2rem;
}

.login-page :deep(.auth-brand) {
    background: #3b82f6;
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.login-page :deep(.auth-card h1) {
    color: #0f172a;
    font-weight: 700;
    letter-spacing: -0.02em;
}

.login-page :deep(.auth-subtitle) {
    color: #94a3b8;
    font-size: 0.9rem;
}

.login-input {
    height: 46px;
    padding: 0.65rem 0.9rem;
    border-radius: 8px;
    font-size: 0.9375rem;
}

.login-input:focus:not(:disabled) {
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
}

.login-form .invalid-feedback {
    margin-top: 0.4rem;
    color: #dc2626;
    font-size: 0.8125rem;
}

.was-validated .login-input:invalid,
.login-input.is-invalid {
    padding-right: 0.9rem;
    border-color: #ef4444;
    background-image: none;
}

.was-validated .login-input:invalid:focus,
.login-input.is-invalid:focus {
    border-color: #ef4444;
    box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.14);
}

.login-submit {
    height: 46px;
    border-radius: 8px;
    transition: all 0.2s;
}

.login-submit:hover:not(:disabled) {
    background: #2563eb;
    box-shadow: 0 6px 14px rgba(59, 130, 246, 0.2);
    transform: translateY(-1px);
}

.login-submit:active:not(:disabled) {
    box-shadow: none;
    transform: translateY(1px);
}

.login-submit:disabled {
    transform: none;
}

.register-link {
    color: #3b82f6;
    text-decoration: none;
    text-underline-offset: 3px;
}

.register-link:hover {
    color: #2563eb;
    text-decoration: underline;
}

@media (max-width: 575.98px) {
    .login-page :deep(.auth-card) {
        padding: 2rem 1.5rem;
    }
}
</style>
