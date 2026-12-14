<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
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
  { key: 'math', label: '数学', color: '#3b82f6', lightColor: '#60a5fa' },
  { key: 'english', label: '英语', color: '#10b981', lightColor: '#34d399' },
  { key: 'chinese', label: '语文', color: '#f59e0b', lightColor: '#fbbf24' }
]
const gridTicks = [0, 25, 50, 75, 100]
const chartWidth = 640
const chartHeight = 300
const padding = { top: 40, right: 40, bottom: 40, left: 40 }
const plotWidth = chartWidth - padding.left - padding.right
const plotHeight = chartHeight - padding.top - padding.bottom
const baseY = padding.top + plotHeight
const barWidth = 20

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
    const y = baseY - barHeight
    const radius = Math.min(8, barWidth / 2, barHeight)
    const path = [
      `M ${x} ${baseY}`,
      `L ${x} ${y + radius}`,
      `Q ${x} ${y} ${x + radius} ${y}`,
      `L ${x + barWidth - radius} ${y}`,
      `Q ${x + barWidth} ${y} ${x + barWidth} ${y + radius}`,
      `L ${x + barWidth} ${baseY}`,
      'Z'
    ].join(' ')
    return {
      ...subject,
      value,
      path,
      labelX: x + barWidth / 2,
      labelY: y - 10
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
  <main class="app-main home-page container-fluid px-3 px-lg-4 py-4 py-lg-5">
    <PageHeader class="home-header" title="首页概览" subtitle="快速了解整体成绩与基础数据">
      <button type="button" class="btn btn-sm btn-light text-secondary rounded-pill px-3" id="refreshDashboard" :disabled="loading" @click="loadDashboard">
        <span v-if="loading" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
        {{ loading ? '刷新中...' : '刷新统计' }}
      </button>
    </PageHeader>

    <div v-if="errors.length" class="alert alert-danger" id="homeStatus" role="alert">
      {{ errors.join(' ') }}
    </div>

    <section aria-labelledby="scoreStatsTitle">
      <h2 class="section-title" id="scoreStatsTitle">学生成绩统计</h2>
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
            <p class="stat-value" id="passCount">
              <span>{{ formatMetric(stats.passCount) }}</span>
              <span class="metric-unit">人</span>
            </p>
          </article>
        </div>
      </div>
    </section>

    <section class="mb-4" aria-labelledby="chartTitle">
      <h2 class="section-title" id="chartTitle">各科平均分</h2>
      <div class="content-card chart-card p-3 p-lg-4">
        <div class="bar-chart" id="subjectChart" role="img" aria-label="各科平均分柱状图">
          <p v-if="chartFailed" class="chart-empty">柱状图数据暂时无法加载，请点击刷新重试</p>
          <p v-else-if="!students.length" class="chart-empty">暂无成绩数据，新增学生后即可查看各科平均分</p>
          <svg v-else :viewBox="`0 0 ${chartWidth} ${chartHeight}`" role="img" aria-label="数学、英语、语文平均分柱状图">
            <defs>
              <linearGradient v-for="subject in chartSubjects" :id="`chart-gradient-${subject.key}`" :key="subject.key" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" :stop-color="subject.color" />
                <stop offset="100%" :stop-color="subject.lightColor" />
              </linearGradient>
            </defs>
            <g v-for="tick in gridTicks" :key="tick">
              <line :x1="padding.left" :y1="tickY(tick)" :x2="chartWidth - padding.right" :y2="tickY(tick)" stroke="#f1f5f9" stroke-width="1" stroke-dasharray="4 6" />
              <text :x="padding.left - 10" :y="tickY(tick) + 4" text-anchor="end" font-size="12" fill="#94a3b8">{{ tick }}</text>
            </g>
            <g v-for="bar in chartBars" :key="bar.key">
              <path :d="bar.path" :fill="`url(#chart-gradient-${bar.key})`">
                <title>{{ bar.label }}平均分 {{ bar.value.toFixed(2) }}</title>
              </path>
              <text :x="bar.labelX" :y="bar.labelY" text-anchor="middle" font-size="12" font-weight="600" :fill="bar.color">{{ bar.value.toFixed(2) }}</text>
              <text :x="bar.labelX" :y="baseY + 24" text-anchor="middle" font-size="12" fill="#94a3b8">{{ bar.label }}</text>
            </g>
          </svg>
        </div>
        <p class="chart-hint" id="chartHint">{{ chartHint }}</p>
      </div>
    </section>

    <section aria-labelledby="overviewTitle">
      <h2 class="section-title" id="overviewTitle">简单概览</h2>
      <div class="row g-3 g-lg-4">
        <div class="col-md-6">
          <article class="overview-card overview-student d-flex align-items-center justify-content-between">
            <div class="overview-content">
              <span class="overview-label">学生总数</span>
              <p class="overview-value" id="studentTotal">
                <span>{{ formatMetric(stats.studentTotal) }}</span>
                <span class="metric-unit">名</span>
              </p>
            </div>
            <RouterLink to="/students" class="btn btn-sm overview-action">管理学生</RouterLink>
          </article>
        </div>
        <div class="col-md-6">
          <article class="overview-card overview-teacher d-flex align-items-center justify-content-between">
            <div class="overview-content">
              <span class="overview-label">老师总数</span>
              <p class="overview-value" id="teacherTotal">
                <span>{{ formatMetric(teacherTotal) }}</span>
                <span class="metric-unit">名</span>
              </p>
            </div>
            <RouterLink to="/teachers" class="btn btn-sm overview-action">管理老师</RouterLink>
          </article>
        </div>
      </div>
    </section>
  </main>
</template>

<style scoped>
.home-page {
    overflow-x: hidden;
    overflow-y: auto;
    height: 100vh;
    height: 100dvh;
    min-height: 100vh;
    background: linear-gradient(135deg, #f0fdf4 0%, #eff6ff 55%, #f5f3ff 100%);
    letter-spacing: 0.5px;
    scroll-behavior: smooth;
    -webkit-overflow-scrolling: touch;
}

.home-header {
    margin-bottom: 2.5rem;
    padding: 0 0.25rem;
    border-bottom: 0;
    background: transparent;
}

.home-header :deep(.page-title) {
    color: #0f172a;
    font-size: 28px;
    font-weight: 700;
    letter-spacing: 0.5px;
}

.home-header :deep(.page-subtitle) {
    color: #94a3b8;
    font-size: 0.95rem;
}

.stat-card,
.overview-card,
.content-card {
    border: 0;
    border-radius: 16px;
    background: #ffffff;
    box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.08);
}

.chart-card {
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.8);
    background: linear-gradient(135deg, #f8fafc 0%, #eff6ff 100%);
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.04);
}

.chart-hint {
    margin: 12px 0 0;
    color: #94a3b8;
    font-size: 0.75rem;
    letter-spacing: 0.2px;
    text-align: right;
}

.stat-card {
    --stat-color: #3b82f6;
    --stat-soft: #dbeafe;
    --stat-glow: #eff6ff;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
    box-shadow: 0 16px 34px -12px rgba(0, 0, 0, 0.12);
    transform: translateY(-3px);
}

.stat-card.stat-success {
    --stat-color: #10b981;
    --stat-soft: #d1fae5;
    --stat-glow: #ecfdf5;
}

.stat-card.stat-warning {
    --stat-color: #f59e0b;
    --stat-soft: #fef3c7;
    --stat-glow: #fffbeb;
}

.stat-card.stat-info {
    --stat-color: #06b6d4;
    --stat-soft: #cffafe;
    --stat-glow: #ecfeff;
}

.stat-card::after {
    right: -28px;
    bottom: -42px;
    display: block;
    width: 132px;
    height: 132px;
    background: linear-gradient(135deg, var(--stat-glow), var(--stat-soft));
    opacity: 0.9;
}

.stat-label {
    margin-bottom: 0.5rem;
    color: #64748b;
    letter-spacing: 0.5px;
}

.stat-value {
    display: flex;
    align-items: baseline;
    gap: 0.35rem;
    color: var(--stat-color);
    font-size: 2rem;
    font-weight: 700;
    line-height: 1.2;
    letter-spacing: -0.02em;
}

.metric-unit {
    color: #94a3b8;
    font-size: 0.875rem;
    font-weight: 500;
    letter-spacing: 0;
}

.overview-card {
    min-height: 156px;
    padding: 1.75rem;
    overflow: hidden;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.04);
}

.overview-card.overview-student {
    background: linear-gradient(135deg, #ffffff 25%, #eff6ff 100%);
}

.overview-card.overview-teacher {
    background: linear-gradient(135deg, #ffffff 25%, #f0fdf4 100%);
}

.overview-content {
    display: flex;
    align-self: stretch;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
}

.overview-label {
    color: #64748b;
    font-size: 0.95rem;
    font-weight: 600;
}

.overview-value {
    display: flex;
    align-items: baseline;
    gap: 0.35rem;
    margin: 0;
    font-size: 2rem;
    font-weight: 700;
    line-height: 1.2;
    letter-spacing: -0.02em;
}

.overview-student .overview-value {
    color: #3b82f6;
}

.overview-teacher .overview-value {
    color: #10b981;
}

.overview-action {
    flex: 0 0 auto;
    padding: 8px 20px;
    border: 0;
    border-radius: 50px;
    color: #2563eb;
    background: #eff6ff;
    font-weight: 600;
    transition: color 0.2s ease, background-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}

.overview-action:hover {
    color: #1d4ed2;
    background: #dbeafe;
    box-shadow: 0 6px 14px rgba(59, 130, 246, 0.14);
    transform: translateY(-2px);
}

.overview-action:active {
    transform: translateY(0);
}

@media (max-width: 575.98px) {
    .overview-card {
        min-height: 140px;
        padding: 1.25rem;
    }

    .overview-action {
        padding: 8px 14px;
    }
}

.home-page .btn-light {
    background: rgba(255, 255, 255, 0.72);
}

.home-page .btn-light:hover:not(:disabled) {
    color: #1e293b;
    background: #ffffff;
}
</style>
