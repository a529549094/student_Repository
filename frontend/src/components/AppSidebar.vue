<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { clearCurrentUser, getCurrentUser } from '../services/auth'

const route = useRoute()
const router = useRouter()
const user = getCurrentUser()
const isOpen = ref(false)
const links = [
  { name: 'home', label: '首页' },
  { name: 'students', label: '学生数据统计' },
  { name: 'teachers', label: '老师数据统计' }
]

function close() {
  isOpen.value = false
}

function logout() {
  clearCurrentUser()
  router.push({ name: 'login' })
}

watch(() => route.fullPath, close)
</script>

<template>
  <div class="sidebar-container" :class="{ 'sidebar-open': isOpen }">
    <button
      type="button"
      class="sidebar-toggle d-lg-none"
      aria-label="打开导航"
      :aria-expanded="isOpen"
      aria-controls="appSidebarPanel"
      @click="isOpen = !isOpen"
    >
      ☰
    </button>
    <aside class="app-sidebar" id="appSidebarPanel" aria-label="主导航">
      <RouterLink class="sidebar-brand" :to="{ name: 'home' }">成绩管理系统</RouterLink>
      <nav class="sidebar-nav">
        <RouterLink
          v-for="link in links"
          :key="link.name"
          class="sidebar-link"
          active-class="active"
          :to="{ name: link.name }"
          @click="close"
        >
          {{ link.label }}
        </RouterLink>
      </nav>
      <div class="sidebar-footer">
        <p class="sidebar-user">当前用户：<strong>{{ user?.username }}</strong></p>
        <button type="button" class="btn btn-outline-danger btn-sm w-100" @click="logout">退出登录</button>
      </div>
    </aside>
    <div v-if="isOpen" class="sidebar-backdrop" @click="close"></div>
  </div>
</template>
