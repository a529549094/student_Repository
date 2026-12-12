import { createRouter, createWebHistory } from 'vue-router'
import { getCurrentUser } from '../services/auth'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { title: '登录', layout: 'auth' }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('../views/RegisterView.vue'),
    meta: { title: '注册', layout: 'auth' }
  },
  {
    path: '/',
    component: () => import('../layouts/AppLayout.vue'),
    meta: { requiresAuth: true, layout: 'app' },
    children: [
      { path: '', redirect: { name: 'home' } },
      {
        path: 'home',
        name: 'home',
        component: () => import('../views/HomeView.vue'),
        meta: { title: '首页' }
      },
      {
        path: 'students',
        name: 'students',
        component: () => import('../views/StudentsView.vue'),
        meta: { title: '学生管理' }
      },
      {
        path: 'teachers',
        name: 'teachers',
        component: () => import('../views/TeachersView.vue'),
        meta: { title: '老师管理' }
      }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: { name: 'home' } }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to) => {
  if (to.matched.some((record) => record.meta.requiresAuth) && !getCurrentUser()) {
    return { name: 'login' }
  }
})

router.afterEach((to) => {
  document.title = to.meta.title
    ? `${to.meta.title} - 学生成绩管理系统`
    : '学生成绩管理系统'
  document.body.classList.toggle('auth-page', to.meta.layout === 'auth')
  document.body.classList.toggle('has-sidebar', to.meta.layout === 'app')
})

export default router
