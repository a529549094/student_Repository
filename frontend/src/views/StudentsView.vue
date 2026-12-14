<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Modal } from 'bootstrap'
import DataTransferActions from '../components/DataTransferActions.vue'
import PageHeader from '../components/PageHeader.vue'
import SearchToolbar from '../components/SearchToolbar.vue'
import Api from '../services/api'
import { confirmAction, formatDate, resetFormValidation, toast, validateForm } from '../utils/ui'

const columns = [
  { key: 'id', label: 'ID' },
  { key: 'student_no', label: '学号' },
  { key: 'name', label: '姓名' },
  { key: 'math', label: '数学' },
  { key: 'english', label: '英语' },
  { key: 'chinese', label: '语文' },
  { key: 'total_score', label: '总分' },
  { key: 'created_at', label: '创建时间' }
]
const state = reactive({
  items: [],
  total: 0,
  page: 1,
  pageSize: 10,
  keyword: '',
  sortField: 'id',
  order: 'asc',
  selected: new Set(),
  loading: false,
  loadError: '',
  editingId: null,
  loadingDetail: false,
  submitting: false,
  deleting: false
})
const form = reactive({ student_no: '', name: '', math: '', english: '', chinese: '' })
const searchKeyword = ref('')
const isBatchMode = ref(false)
const modalTitle = ref('新增学生')
const modalElement = ref(null)
const formElement = ref(null)
const studentNoInput = ref(null)
const studentNameInput = ref(null)
const mathInput = ref(null)
const englishInput = ref(null)
const chineseInput = ref(null)
let studentModal = null

const totalPages = computed(() => Math.max(1, Math.ceil(state.total / state.pageSize)))
const currentPage = computed(() => Math.min(state.page, totalPages.value))
const paginationInfo = computed(() => state.total
  ? `共 ${state.total} 条记录，第 ${currentPage.value} / ${totalPages.value} 页`
  : '共 0 条记录')
const paginationItems = computed(() => {
  const pageNumbers = new Set([1, totalPages.value])
  for (let page = Math.max(1, currentPage.value - 2); page <= Math.min(totalPages.value, currentPage.value + 2); page += 1) {
    pageNumbers.add(page)
  }
  const items = []
  let previousPage = 0
  Array.from(pageNumbers).sort((a, b) => a - b).forEach((page) => {
    if (previousPage && page - previousPage > 1) {
      items.push({ key: `ellipsis-${page}`, page: null })
    }
    items.push({ key: `page-${page}`, page })
    previousPage = page
  })
  return items
})
const selectedOnPage = computed(() => state.items.filter((item) => state.selected.has(Number(item.id))).length)
const allSelected = computed(() => state.items.length > 0 && selectedOnPage.value === state.items.length)
const partiallySelected = computed(() => selectedOnPage.value > 0 && selectedOnPage.value < state.items.length)
const emptyMessage = computed(() => state.keyword
  ? '未找到符合条件的学生，请调整关键词后重试'
  : '暂无学生数据，点击“新增学生”开始录入')

function display(value) {
  return value === null || value === undefined || value === '' ? '--' : value
}

function sortIndicator(field) {
  if (state.sortField !== field) {
    return '↕'
  }
  return state.order === 'asc' ? '↑' : '↓'
}

function exitBatchMode() {
  isBatchMode.value = false
  state.selected.clear()
}

async function loadStudents() {
  exitBatchMode()
  if (state.loading) {
    return
  }
  state.loading = true
  state.loadError = ''
  try {
    let data
    while (true) {
      data = await Api.get('/students', {
        params: {
          page: state.page,
          page_size: state.pageSize,
          keyword: state.keyword,
          sort_field: state.sortField,
          order: state.order
        }
      })
      const responseTotal = Math.max(0, Number(data?.total) || 0)
      const lastPage = Math.max(1, Math.ceil(responseTotal / state.pageSize))
      if (responseTotal > 0 && state.page > lastPage) {
        state.page = lastPage
        continue
      }
      if (responseTotal === 0) {
        state.page = 1
      }
      break
    }
    state.items = Array.isArray(data?.items) ? data.items : []
    state.total = Math.max(0, Number(data?.total) || 0)
    state.selected.clear()
  } catch {
    state.items = []
    state.total = 0
    state.selected.clear()
    state.loadError = '学生数据加载失败，请点击“刷新”重试'
  } finally {
    state.loading = false
  }
}

function searchStudents() {
  state.keyword = searchKeyword.value.trim()
  state.page = 1
  state.selected.clear()
  loadStudents()
}

function resetSearch() {
  searchKeyword.value = ''
  state.keyword = ''
  state.page = 1
  state.pageSize = 10
  state.sortField = 'id'
  state.order = 'asc'
  state.selected.clear()
  loadStudents()
}

function changePageSize() {
  state.page = 1
  state.selected.clear()
  loadStudents()
}

function changeSort(field) {
  if (state.sortField === field) {
    state.order = state.order === 'asc' ? 'desc' : 'asc'
  } else {
    state.sortField = field
    state.order = 'asc'
  }
  state.page = 1
  state.selected.clear()
  loadStudents()
}

function goToPage(page) {
  if (!Number.isInteger(page) || page < 1 || page > totalPages.value || page === state.page) {
    return
  }
  state.page = page
  state.selected.clear()
  loadStudents()
}

function toggleSelected(id, checked) {
  if (checked) {
    state.selected.add(id)
  } else {
    state.selected.delete(id)
  }
}

function toggleSelectAll(checked) {
  state.items.forEach((item) => {
    toggleSelected(Number(item.id), checked)
  })
}

function handleImported() {
  state.page = 1
  state.selected.clear()
  loadStudents()
}

function resetStudentForm() {
  Object.assign(form, { student_no: '', name: '', math: '', english: '', chinese: '' })
  resetFormValidation(formElement.value)
  state.editingId = null
  state.loadingDetail = false
}

function openCreateModal() {
  resetStudentForm()
  modalTitle.value = '新增学生'
  studentModal.show()
}

async function openEditModal(id) {
  resetStudentForm()
  state.editingId = id
  state.loadingDetail = true
  modalTitle.value = '编辑学生'
  studentModal.show()
  try {
    const student = await Api.get(`/students/${id}`)
    if (state.editingId !== id) {
      return
    }
    form.student_no = student.student_no || ''
    form.name = student.name || ''
    form.math = student.math ?? ''
    form.english = student.english ?? ''
    form.chinese = student.chinese ?? ''
  } catch {
    if (state.editingId === id) {
      studentModal.hide()
      state.editingId = null
    }
  } finally {
    if (state.editingId === id) {
      state.loadingDetail = false
    }
  }
}

function validateStudentForm() {
  ;[
    [studentNoInput.value, form.student_no],
    [studentNameInput.value, form.name]
  ].forEach(([input, value]) => {
    input.setCustomValidity(value.trim() ? '' : '此字段不能为空或仅包含空格')
  })
  ;[
    [mathInput.value, form.math],
    [englishInput.value, form.english],
    [chineseInput.value, form.chinese]
  ].forEach(([input, value]) => {
    const number = Number(value)
    const valid = String(value).trim() !== '' && Number.isFinite(number) && number >= 0 && number <= 100
    input.setCustomValidity(valid ? '' : '成绩必须是 0 至 100 之间的数字')
  })
  if (!validateForm(formElement.value)) {
    return null
  }
  return {
    student_no: form.student_no.trim(),
    name: form.name.trim(),
    math: Number(form.math),
    english: Number(form.english),
    chinese: Number(form.chinese)
  }
}

function validateInput(event) {
  const input = event.target
  if (typeof input.setCustomValidity !== 'function') {
    return
  }
  const isBlank = input.required && !String(input.value).trim()
  input.setCustomValidity(isBlank ? '此字段不能为空或仅包含空格' : '')
}

async function submitStudentForm() {
  if (state.submitting || state.loadingDetail) {
    return
  }
  const payload = validateStudentForm()
  if (!payload) {
    return
  }
  const editingId = state.editingId
  const isEdit = editingId !== null
  state.submitting = true
  try {
    if (isEdit) {
      await Api.put(`/students/${editingId}`, payload)
    } else {
      await Api.post('/students', payload)
    }
    studentModal.hide()
    toast(isEdit ? '学生信息更新成功' : '学生新增成功', 'success')
    state.selected.clear()
    if (!isEdit) {
      state.page = 1
    }
    await loadStudents()
  } catch {
    // 请求错误已由响应拦截器提示，保留表单方便用户修正后重试
  } finally {
    state.submitting = false
  }
}

function prepareAfterDelete(ids) {
  const deletedIds = new Set(ids.map(Number))
  const remaining = state.items.filter((item) => !deletedIds.has(Number(item.id))).length
  if (remaining === 0 && state.page > 1) {
    state.page -= 1
  }
  state.selected.clear()
}

async function deleteStudent(id) {
  if (state.deleting) {
    return
  }
  const student = state.items.find((item) => Number(item.id) === id)
  state.deleting = true
  try {
    const confirmed = await confirmAction(`确定删除学生“${student ? student.name : id}”吗？此操作不可恢复。`, {
      title: '删除学生',
      confirmText: '确认删除'
    })
    if (!confirmed) {
      return
    }
    await Api.delete(`/students/${id}`)
    toast('学生删除成功', 'success')
    prepareAfterDelete([id])
    await loadStudents()
  } catch {
    // 请求错误已由响应拦截器统一提示
  } finally {
    state.deleting = false
  }
}

function handleBatchDeleteClick() {
  if (!isBatchMode.value) {
    state.selected.clear()
    isBatchMode.value = true
    return
  }
  batchDeleteStudents()
}

async function batchDeleteStudents() {
  if (!isBatchMode.value || state.deleting || state.selected.size === 0) {
    return
  }
  const ids = Array.from(state.selected)
  state.deleting = true
  try {
    const confirmed = await confirmAction(`已选择 ${ids.length} 项，确定要删除选中的学生吗？此操作不可恢复。`, {
      title: '批量删除学生',
      confirmText: '确认删除'
    })
    if (!confirmed) {
      exitBatchMode()
      return
    }
    await Api.delete('/students/batch', { data: { ids } })
    toast(`已删除 ${ids.length} 名学生`, 'success')
    prepareAfterDelete(ids)
    await loadStudents()
  } catch {
    // 请求错误已由响应拦截器统一提示
  } finally {
    state.deleting = false
  }
}

onMounted(() => {
  studentModal = new Modal(modalElement.value)
  loadStudents()
})

onBeforeUnmount(() => {
  studentModal?.dispose()
})
</script>

<template>
  <main class="app-main data-page">
    <PageHeader
      class="data-header"
      title="学生数据统计"
    />

    <section class="content-card data-card" aria-label="学生成绩列表">
      <SearchToolbar
        class="data-toolbar"
        v-model="searchKeyword"
        id-prefix="student"
        entity-name="学生"
        placeholder="搜索学号或姓名"
        @search="searchStudents"
        @reset="resetSearch"
        @refresh="loadStudents"
      >
        <button type="button" class="btn btn-primary btn-sm primary-action px-4 py-2" id="addStudent" @click="openCreateModal">新增学生</button>
        <DataTransferActions
          resource="students"
          label="学生"
          :filters="{ keyword: state.keyword, sort_field: state.sortField, order: state.order }"
          @imported="handleImported"
        />
        <button
          type="button"
          class="btn btn-light btn-sm batch-delete-button"
          :class="{ 'text-danger': isBatchMode && state.selected.size > 0 }"
          id="batchDeleteStudents"
          :disabled="state.deleting || (isBatchMode && state.selected.size === 0)"
          :title="isBatchMode ? '删除选中的学生' : '进入批量选择模式'"
          @click="handleBatchDeleteClick"
        >{{ isBatchMode && state.selected.size > 0 ? '批量删除' : '批量操作' }}</button>
        <button v-if="isBatchMode" type="button" class="btn btn-light text-secondary btn-sm" :disabled="state.deleting" @click="exitBatchMode">取消</button>
      </SearchToolbar>

      <div class="table-responsive">
        <table class="table data-table student-table align-middle" :class="{ 'batch-mode': isBatchMode }" id="studentTable">
          <thead id="studentTableHead">
            <tr>
              <th v-if="isBatchMode" scope="col" class="text-center">
                <input
                  class="form-check-input"
                  type="checkbox"
                  id="selectAllStudents"
                  aria-label="选择当前页全部学生"
                  :checked="allSelected"
                  :indeterminate="partiallySelected"
                  :disabled="state.items.length === 0"
                  @change="toggleSelectAll($event.target.checked)"
                >
              </th>
              <th
                v-for="column in columns"
                :key="column.key"
                scope="col"
                :aria-sort="state.sortField === column.key ? (state.order === 'asc' ? 'ascending' : 'descending') : undefined"
              >
                <button type="button" class="sort-button" :class="{ active: state.sortField === column.key }" @click="changeSort(column.key)">
                  {{ column.label }}<span class="sort-indicator" aria-hidden="true">{{ sortIndicator(column.key) }}</span>
                </button>
              </th>
              <th scope="col">操作</th>
            </tr>
          </thead>
          <tbody id="studentTableBody">
            <tr v-if="state.loadError">
              <td :colspan="isBatchMode ? 10 : 9" class="empty-cell text-danger">{{ state.loadError }}</td>
            </tr>
            <tr v-else-if="state.loading && state.items.length === 0">
              <td :colspan="isBatchMode ? 10 : 9" class="empty-cell">正在加载学生数据...</td>
            </tr>
            <tr v-else-if="state.items.length === 0">
              <td :colspan="isBatchMode ? 10 : 9" class="empty-cell">{{ emptyMessage }}</td>
            </tr>
            <template v-else>
              <tr v-for="student in state.items" :key="student.id">
                <td v-if="isBatchMode" class="text-center">
                  <input
                    class="form-check-input student-row-check"
                    type="checkbox"
                    :aria-label="`选择学生 ${display(student.name)}`"
                    :checked="state.selected.has(Number(student.id))"
                    @change="toggleSelected(Number(student.id), $event.target.checked)"
                  >
                </td>
                <td>{{ display(student.id) }}</td>
                <td>{{ display(student.student_no) }}</td>
                <td>{{ display(student.name) }}</td>
                <td>{{ display(student.math) }}</td>
                <td>{{ display(student.english) }}</td>
                <td>{{ display(student.chinese) }}</td>
                <td class="fw-semibold text-primary">{{ display(student.total_score) }}</td>
                <td>{{ formatDate(student.created_at) }}</td>
                <td>
                  <div class="action-buttons">
                    <button type="button" class="btn btn-sm action-link action-edit" @click="openEditModal(Number(student.id))">编辑</button>
                    <button type="button" class="btn btn-sm action-link action-delete" @click="deleteStudent(Number(student.id))">删除</button>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <div class="table-footer">
        <div class="pagination-summary" id="studentPaginationInfo">{{ paginationInfo }}</div>
        <div class="table-footer-right">
          <nav aria-label="学生列表分页">
            <ul class="pagination pagination-sm" id="studentPagination">
              <li class="page-item" :class="{ disabled: currentPage <= 1 }">
                <button type="button" class="page-link" aria-label="上一页" :disabled="currentPage <= 1" @click="goToPage(currentPage - 1)">上一页</button>
              </li>
              <li
                v-for="item in paginationItems"
                :key="item.key"
                class="page-item"
                :class="{ disabled: item.page === null, active: item.page === currentPage }"
              >
                <span v-if="item.page === null" class="page-link">…</span>
                <button v-else type="button" class="page-link" :aria-current="item.page === currentPage ? 'page' : undefined" @click="goToPage(item.page)">{{ item.page }}</button>
              </li>
              <li class="page-item" :class="{ disabled: currentPage >= totalPages }">
                <button type="button" class="page-link" aria-label="下一页" :disabled="currentPage >= totalPages" @click="goToPage(currentPage + 1)">下一页</button>
              </li>
            </ul>
          </nav>
          <label for="studentPageSize" class="visually-hidden">每页条数</label>
          <select v-model.number="state.pageSize" class="form-select form-select-sm page-size-select" id="studentPageSize" aria-label="每页条数" @change="changePageSize">
            <option :value="5">5 条/页</option>
            <option :value="10">10 条/页</option>
            <option :value="20">20 条/页</option>
            <option :value="50">50 条/页</option>
          </select>
        </div>
      </div>
    </section>
  </main>

  <div ref="modalElement" class="modal fade" id="studentModal" tabindex="-1" aria-labelledby="studentModalTitle" aria-hidden="true">
    <div class="modal-dialog modal-dialog-centered modal-lg">
      <form ref="formElement" class="modal-content" id="studentForm" novalidate @submit.prevent="submitStudentForm" @input="validateInput">
        <div class="modal-header">
          <h2 class="modal-title" id="studentModalTitle">{{ modalTitle }}</h2>
          <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="关闭"></button>
        </div>
        <div class="modal-body">
          <div class="row g-3">
            <div class="col-md-6">
              <label for="studentNo" class="form-label">学号 <span class="text-danger">*</span></label>
              <input ref="studentNoInput" v-model="form.student_no" type="text" class="form-control" id="studentNo" name="student_no" placeholder="请输入学号" maxlength="20" required>
              <div class="invalid-feedback">请输入学号</div>
            </div>
            <div class="col-md-6">
              <label for="studentName" class="form-label">姓名 <span class="text-danger">*</span></label>
              <input ref="studentNameInput" v-model="form.name" type="text" class="form-control" id="studentName" name="name" placeholder="请输入姓名" maxlength="50" required>
              <div class="invalid-feedback">请输入姓名</div>
            </div>
            <div class="col-md-4">
              <label for="mathScore" class="form-label">数学成绩 <span class="text-danger">*</span></label>
              <input ref="mathInput" v-model="form.math" type="number" class="form-control" id="mathScore" name="math" placeholder="请输入数学成绩" min="0" max="100" step="0.01" required>
              <div class="invalid-feedback">请输入 0 至 100 之间的成绩</div>
            </div>
            <div class="col-md-4">
              <label for="englishScore" class="form-label">英语成绩 <span class="text-danger">*</span></label>
              <input ref="englishInput" v-model="form.english" type="number" class="form-control" id="englishScore" name="english" placeholder="请输入英语成绩" min="0" max="100" step="0.01" required>
              <div class="invalid-feedback">请输入 0 至 100 之间的成绩</div>
            </div>
            <div class="col-md-4">
              <label for="chineseScore" class="form-label">语文成绩 <span class="text-danger">*</span></label>
              <input ref="chineseInput" v-model="form.chinese" type="number" class="form-control" id="chineseScore" name="chinese" placeholder="请输入语文成绩" min="0" max="100" step="0.01" required>
              <div class="invalid-feedback">请输入 0 至 100 之间的成绩</div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-light" data-bs-dismiss="modal">取消</button>
          <button type="submit" class="btn btn-primary" id="saveStudent" :disabled="state.submitting || state.loadingDetail">
            <span v-if="state.submitting" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
            {{ state.submitting ? '保存中...' : '保存' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.data-page {
    display: flex;
    overflow: hidden;
    flex-direction: column;
    height: 100vh;
    height: 100dvh;
    min-height: 0;
    margin: 0;
    padding: 0 !important;
    background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
    letter-spacing: 0.5px;
}

.data-header {
    flex-shrink: 0;
    margin: 0 0 24px;
    padding: 20px 48px 0;
    border-bottom: 0;
    background: transparent;
}

.data-header :deep(.page-title) {
    margin: 0;
    padding-left: 12px;
    border-left: 4px solid #3b82f6;
    color: #334155;
    font-size: 1.35rem;
    font-weight: 600;
    line-height: 1.4;
    letter-spacing: 0.01em;
}

.data-card {
    display: flex;
    overflow: hidden;
    flex: 1 1 auto;
    flex-direction: column;
    width: auto;
    height: auto;
    min-height: 0;
    margin: 0 24px 24px;
    padding: 24px 24px 0;
    border: 0;
    border-radius: 16px;
    background: #ffffff;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03);
}

.data-toolbar {
    flex-shrink: 0;
    margin: 0 0 20px !important;
    padding: 0;
    border-bottom: 0;
    background: #ffffff;
}

.data-card .table-responsive {
    flex: 1 1 0%;
    width: 100%;
    height: 100%;
    min-height: 0;
    margin: 0;
    padding: 0;
    overflow-x: auto;
    overflow-y: auto;
    border: 0;
    border-radius: 0;
}

.data-card :deep(.btn) {
    border-radius: 50px;
}

.primary-action.btn-primary {
    border-color: #2563eb;
    background: #2563eb;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
}

.primary-action.btn-primary:hover {
    border-color: #1d4ed2;
    background: #1d4ed2;
}

.data-card :deep(.form-control),
.data-card :deep(.form-select) {
    border-radius: 12px;
}

.data-card .btn-light {
    border-color: transparent;
    box-shadow: none;
}

.data-card .btn-light.text-secondary {
    color: #475569 !important;
    background: #f1f5f9;
}

.data-card .btn-light.text-secondary:hover {
    color: #1e293b !important;
    background: #e2e8f0;
}

.data-card .btn-light.text-danger {
    color: #b91c1c !important;
    background: #f1f5f9;
}

.data-card .btn-light.text-danger:hover:not(:disabled) {
    color: #991b1b !important;
    background: #fef2f2;
}

.data-card .btn-light.text-danger:disabled {
    color: #cbd5e1 !important;
    background: #f8fafc;
}

.batch-delete-button {
    color: #475569;
    background: #f1f5f9;
}

.batch-delete-button:hover:not(:disabled) {
    color: #b91c1c;
    background: #fef2f2;
}

.batch-delete-button:disabled {
    color: #94a3b8;
    background: #f1f5f9;
}

.data-table {
    width: 100%;
    height: auto;
    margin: 0;
    border: 0;
}

.student-table:not(.batch-mode) th:not(:last-child),
.student-table:not(.batch-mode) td:not(:last-child):not(.empty-cell) {
    text-align: left;
}

.data-table th:first-child,
.data-table td:first-child {
    padding-left: 24px;
}

.data-table th:last-child,
.data-table td:last-child {
    width: 110px;
    min-width: 100px;
    padding-right: 24px;
    text-align: right;
}

.data-table thead {
    position: sticky;
    top: 0;
    z-index: 10;
    background: #f8fafc;
}

.data-table thead th {
    padding: 0.85rem 1rem;
    border-bottom: 1px solid #f1f5f9;
    color: #1e293b;
    background: #f8fafc;
    font-size: 14px;
    font-weight: 600;
}

.data-table .sort-button {
    color: #1e293b;
    font-weight: 600;
}

.data-table tbody td {
    padding: 14px 16px;
    border-bottom: 1px solid #f1f5f9;
    color: #64748b;
    font-size: 13px;
    font-weight: 400;
}

.data-table tbody tr:hover > * {
    background: #f8fbff;
}

.data-table tbody tr:last-child td {
    border-bottom: 0;
}

.table-footer {
    display: flex;
    flex-shrink: 0;
    align-items: center;
    justify-content: space-between;
    width: 100%;
    height: 40px;
    margin: auto 0 0;
    padding: 0 24px;
    border-top: 1px solid #e2e8f0;
    background: #ffffff;
}

.table-footer-right {
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.table-footer .pagination {
    margin: 0;
}

.data-card .page-link {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 32px;
    border-radius: 50px;
}

.table-footer .page-size-select {
    height: 32px;
    min-height: 32px;
    padding-top: 0;
    padding-bottom: 0;
}

.action-buttons {
    display: inline-flex;
    justify-content: flex-end;
    width: 100%;
    gap: 0.75rem;
}

.action-buttons .action-link {
    padding: 0.25rem 0;
    border: 0;
    border-radius: 0;
    background: transparent;
    box-shadow: none;
    font-size: 0.8125rem;
    font-weight: 500;
    text-decoration: none;
}

.action-buttons .action-edit {
    color: #3b82f6;
}

.action-buttons .action-delete {
    color: #ef4444;
}

.action-buttons .action-edit:hover {
    color: #2563eb;
}

.action-buttons .action-delete:hover {
    color: #dc2626;
}

.action-buttons .action-link:hover {
    background: transparent;
    text-decoration: underline;
    text-underline-offset: 3px;
}

@media (max-width: 767.98px) {
    .table-footer {
        flex-wrap: nowrap;
        flex-direction: row;
        align-items: center;
        gap: 8px;
    }

    .table-footer-right {
        flex-wrap: nowrap;
        justify-content: flex-end;
        width: auto;
        margin-left: auto;
    }
}

@media (max-width: 991.98px) {
    .data-header {
        padding: 72px 40px 0;
    }

    .data-card {
        margin: 0 16px 16px;
        padding: 24px 24px 0;
    }
}
</style>
