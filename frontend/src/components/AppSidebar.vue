<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { clearCurrentUser, getCurrentUser } from '../services/auth'

const route = useRoute()
const router = useRouter()
const user = getCurrentUser()
const isOpen = ref(false)
const links = [
  {
    name: 'home',
    label: '首页',
    iconPaths: [
      'M3 10.5 12 3l9 7.5',
      'M5 9.5V21h14V9.5',
      'M9 21v-7h6v7'
    ]
  },
  {
    name: 'students',
    label: '学生数据统计',
    iconPaths: [
      'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2',
      'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
      'M22 21v-2a4 4 0 0 0-3-3.87',
      'M16 3.13a4 4 0 0 1 0 7.75'
    ]
  },
  {
    name: 'teachers',
    label: '老师数据统计',
    iconPaths: [
      'M22 10 12 5 2 10l10 5 10-5Z',
      'M6 12v5c0 1.7 2.7 3 6 3s6-1.3 6-3v-5',
      'M22 10v6'
    ]
  }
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
          :class="`sidebar-link-${link.name}`"
          active-class="active"
          :to="{ name: link.name }"
          @click="close"
        >
          <svg
            class="sidebar-link-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path v-for="path in link.iconPaths" :key="path" :d="path" />
          </svg>
          <span>{{ link.label }}</span>
        </RouterLink>
      </nav>
      <div class="sidebar-footer">
        <p class="sidebar-user">当前用户：<strong>{{ user?.username }}</strong></p>
        <button type="button" class="btn btn-light text-secondary btn-sm w-100" @click="logout">退出登录</button>
      </div>
    </aside>
    <div v-if="isOpen" class="sidebar-backdrop" @click="close"></div>
  </div>
</template>

<style scoped>
.app-sidebar {
    border-right: 1px solid rgba(15, 23, 42, 0.05);
    background: rgba(255, 255, 255, 0.72);
    box-shadow: none;
    -webkit-backdrop-filter: blur(12px);
    backdrop-filter: blur(12px);
}

.sidebar-brand {
    margin-bottom: 1rem;
    padding: 0 0.5rem 1rem;
    border-bottom: 0;
    color: #334155;
    font-size: 1.2rem;
    font-weight: 600;
    line-height: 1.4;
    letter-spacing: 0.02em;
}

.sidebar-brand:hover {
    color: #2563eb;
}

.sidebar-nav {
    gap: 0;
}

.sidebar-link {
    position: relative;
    display: flex;
    align-self: flex-start;
    align-items: center;
    gap: 0.75rem;
    max-width: calc(100% - 8px);
    margin: 4px;
    padding: 0.7rem 0.85rem 0.7rem 1rem;
    border-radius: 8px;
    color: #475569;
    font-size: 0.925rem;
    font-weight: 500;
    line-height: 1.4;
    white-space: nowrap;
    transition: color 0.18s ease, background-color 0.18s ease;
}

.sidebar-link + .sidebar-link {
    margin-top: 0;
}

.sidebar-link:last-child {
    margin-bottom: 4px;
}

.sidebar-link:hover {
    color: #3b82f6;
    background: rgba(241, 245, 249, 0.72);
}

.sidebar-link.active,
.sidebar-link.active:hover {
    color: #3b82f6;
    background: rgba(219, 234, 254, 0.55);
    font-weight: 600;
}

.sidebar-link.active::before {
    position: absolute;
    top: 50%;
    left: 0;
    width: 3px;
    height: 24px;
    border-radius: 0 3px 3px 0;
    background: #3b82f6;
    content: "";
    transform: translateY(-50%);
}

.sidebar-link-icon {
    flex: 0 0 auto;
    width: 20px;
    height: 20px;
    transition: color 0.18s ease;
}

.sidebar-link-home .sidebar-link-icon {
    color: #3b82f6;
}

.sidebar-link-students .sidebar-link-icon {
    color: #10b981;
}

.sidebar-link-teachers .sidebar-link-icon {
    color: #8b5cf6;
}

.sidebar-link:hover .sidebar-link-icon,
.sidebar-link.active .sidebar-link-icon {
    color: #3b82f6;
}

.sidebar-footer {
    padding: 1rem 4px 0;
    border-top: 0;
}

.sidebar-footer .btn-light {
    border-color: transparent;
    color: #475569 !important;
    background: #f1f5f9 !important;
    box-shadow: none;
}

.sidebar-footer .btn-light:hover {
    color: #1e293b !important;
    background: #e2e8f0 !important;
}

@media (max-width: 991.98px) {
    .sidebar-brand {
        padding-left: 3.75rem;
        font-size: 1.15rem;
    }
}
</style>
