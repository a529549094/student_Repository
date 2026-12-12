<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import Api from '../services/api'

const loading = ref(false)
const errors = ref([])
const teacherTotal = ref(null)
const students = ref([])
const studentRecordsTotal = ref(0)
const chartFailed = ref(false)
const stats = reactive({
  averageScore: null,
  highestScore: null,
  lowestScore: null,
  passCount: null,
  studentTotal: null
})

const chartSubjects = [
  { key: 'math', label: '数学', color: '#3157d5' },
  { key: 'english', label: '英语', color: '#178268' },
  { key: 'chinese', label: '语文', color: '#b97812' }
]
const gridTicks = [0, 25, 50, 75, 100]
const chartWidth = 640
const chartHeight = 300
const padding = { top: 24, right: 24, bottom: 44, left: 48 }
const plotWidth = chartWidth - padding.left - padding.right
const plotHeight = chartHeight - padding.top - padding.bottom
const baseY = padding.top + plotHeight
const barWidth = 80

const chartBars = computed(() => {
  if (!students.value.length) {
    return []
  }
  const slot = plotWidth / chartSubjects.length
  return chartSubjects.map((subject, index) => {
    const sum = students.value.reduce((total, student) => {
      const score = Number(student[subject.key])
      return total + (Number.isFinite(score) ? score : 0)
    }, 0)
    const value = Math.min(100, Math.max(0, sum / students.value.length))
    const barHeight = (value / 100) * plotHeight
    const x = padding.left + slot * index + (slot - barWidth) / 2
    return {
      ...subject,
      value,
      x,
      y: baseY - barHeight,
      barHeight,
      labelX: x + barWidth / 2
    }
  })
})

const chartHint = computed(() => {
  if (chartFailed.value || !students.value.length) {
    return ''
  }
  return studentRecordsTotal.value > students.value.length
    ? `各科平均分基于前 ${students.value.length} 条学生记录计算，共 ${studentRecordsTotal.value} 条`
    : `各科平均分基于 ${students.value.length} 名学生计算`
})

function tickY(tick) {
  return baseY - (tick / 100) * plotHeight
}

function formatMetric(value, isScore = false) {
  if (value === null || value === undefined || value === '') {
    return '--'
  }
  const number = Number(value)
  if (!Number.isFinite(number)) {
    return '--'
  }
  return isScore ? String(Number(number.toFixed(2))) : String(Math.trunc(number))
}

function resetStudentStats() {
  Object.keys(stats).forEach((key) => {
    stats[key] = null
  })
}

async function loadDashboard() {
  if (loading.value) {
    return
  }
  loading.value = true
  errors.value = []
  chartFailed.value = false

  const results = await Promise.allSettled([
    Api.get('/students/stats'),
    Api.get('/teachers', { params: { page: 1, page_size: 1 } }),
    Api.get('/students', { params: { page: 1, page_size: 100, sort_field: 'id', order: 'asc' } })
  ])
  const [statsResult, teachersResult, studentsResult] = results
  const nextErrors = []

  if (statsResult.status === 'fulfilled') {
    const data = statsResult.value || {}
    stats.averageScore = data.average_score
    stats.highestScore = data.highest_score
    stats.lowestScore = data.lowest_score
    stats.passCount = data.pass_count
    stats.studentTotal = data.total_students
  } else {
    resetStudentStats()
    nextErrors.push('学生统计数据暂时无法加载，请点击刷新重试。')
  }

  if (teachersResult.status === 'fulfilled') {
    teacherTotal.value = teachersResult.value?.total ?? null
  } else {
    teacherTotal.value = null
    nextErrors.push('老师总数暂时无法加载，请点击刷新重试。')
  }

  if (studentsResult.status === 'fulfilled') {
    const data = studentsResult.value || {}
    students.value = Array.isArray(data.items) ? data.items : []
    studentRecordsTotal.value = Math.max(students.value.length, Number(data.total) || 0)
  } else {
    students.value = []
    studentRecordsTotal.value = 0
    chartFailed.value = true
    nextErrors.push('各科平均分图表暂时无法加载。')
  }

  errors.value = nextErrors
  loading.value = false
}

onMounted(loadDashboard)
</script>

<template>
  <main class="app-main container-fluid px-3 px-lg-4 py-4 py-lg-5">
    <header class="page-header">
      <div>
        <h1 class="page-title">首页概览</h1>
        <p class="page-subtitle">快速了解整体成绩与基础数据</p>
      </div>
      <button type="button" class="btn btn-outline-primary" id="refreshDashboard" :disabled="loading" @click="loadDashboard">
        {{ loading ? '刷新中...' : '刷新统计' }}
      </button>
    </header>

    <div v-if="errors.length" class="alert alert-danger" id="homeStatus" role="alert">
      {{ errors.join(' ') }}
    </div>

    <section aria-labelledby="scoreStatsTitle">
      <h2 class="h5 fw-semibold mb-3" id="scoreStatsTitle">学生成绩统计</h2>
      <div class="row g-3 g-lg-4 mb-4">
        <div class="col-6 col-lg-3">
          <article class="stat-card">
            <p class="stat-label">平均分</p>
            <p class="stat-value" id="averageScore">{{ formatMetric(stats.averageScore, true) }}</p>
          </article>
        </div>
        <div class="col-6 col-lg-3">
          <article class="stat-card stat-success">
            <p class="stat-label">最高分</p>
            <p class="stat-value" id="highestScore">{{ formatMetric(stats.highestScore, true) }}</p>
          </article>
        </div>
        <div class="col-6 col-lg-3">
          <article class="stat-card stat-warning">
            <p class="stat-label">最低分</p>
            <p class="stat-value" id="lowestScore">{{ formatMetric(stats.lowestScore, true) }}</p>
          </article>
        </div>
        <div class="col-6 col-lg-3">
          <article class="stat-card stat-info">
            <p class="stat-label">及格人数</p>
            <p class="stat-value" id="passCount">{{ formatMetric(stats.passCount) }}</p>
          </article>
        </div>
      </div>
    </section>

    <section class="mb-4" aria-labelledby="chartTitle">
      <h2 class="h5 fw-semibold mb-3" id="chartTitle">各科平均分</h2>
      <div class="content-card p-3 p-lg-4">
        <div class="bar-chart" id="subjectChart" role="img" aria-label="各科平均分柱状图">
          <p v-if="chartFailed" class="chart-empty">柱状图数据暂时无法加载，请点击刷新重试</p>
          <p v-else-if="!students.length" class="chart-empty">暂无成绩数据，新增学生后即可查看各科平均分</p>
          <svg v-else :viewBox="`0 0 ${chartWidth} ${chartHeight}`" role="img" aria-label="数学、英语、语文平均分柱状图">
            <g v-for="tick in gridTicks" :key="tick">
              <line :x1="padding.left" :y1="tickY(tick)" :x2="chartWidth - padding.right" :y2="tickY(tick)" stroke="#e2e7f0" stroke-width="1" />
              <text :x="padding.left - 10" :y="tickY(tick) + 4" text-anchor="end" font-size="12" fill="#697386">{{ tick }}</text>
            </g>
            <line :x1="padding.left" :y1="baseY" :x2="chartWidth - padding.right" :y2="baseY" stroke="#9aa4b6" stroke-width="1" />
            <g v-for="bar in chartBars" :key="bar.key">
              <rect :x="bar.x" :y="bar.y" :width="barWidth" :height="bar.barHeight" rx="6" :fill="bar.color">
                <title>{{ bar.label }}平均分 {{ bar.value.toFixed(2) }}</title>
              </rect>
              <text :x="bar.labelX" :y="bar.y - 10" text-anchor="middle" font-size="13" font-weight="600" fill="#26324b">{{ bar.value.toFixed(2) }}</text>
              <text :x="bar.labelX" :y="baseY + 24" text-anchor="middle" font-size="13" fill="#536078">{{ bar.label }}</text>
            </g>
          </svg>
        </div>
        <p class="chart-hint" id="chartHint">{{ chartHint }}</p>
      </div>
    </section>

    <section aria-labelledby="overviewTitle">
      <h2 class="h5 fw-semibold mb-3" id="overviewTitle">简单概览</h2>
      <div class="row g-3 g-lg-4">
        <div class="col-md-6">
          <article class="overview-card d-flex align-items-center justify-content-between">
            <div>
              <span class="text-secondary">学生总数</span>
              <p class="overview-value text-primary" id="studentTotal">{{ formatMetric(stats.studentTotal) }}</p>
            </div>
            <RouterLink to="/students" class="btn btn-sm btn-outline-primary">管理学生</RouterLink>
          </article>
        </div>
        <div class="col-md-6">
          <article class="overview-card d-flex align-items-center justify-content-between">
            <div>
              <span class="text-secondary">老师总数</span>
              <p class="overview-value text-success" id="teacherTotal">{{ formatMetric(teacherTotal) }}</p>
            </div>
            <RouterLink to="/teachers" class="btn btn-sm btn-outline-success">管理老师</RouterLink>
          </article>
        </div>
      </div>
    </section>
  </main>
</template>
