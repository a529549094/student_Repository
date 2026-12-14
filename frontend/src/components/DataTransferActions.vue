<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { Modal } from 'bootstrap'
import Api from '../services/api'
import { toast } from '../utils/ui'

const MAX_FILE_SIZE = 5 * 1024 * 1024
const ACCEPTED_EXTENSIONS = ['xlsx', 'xls', 'csv']

const props = defineProps({
  resource: { type: String, required: true },
  label: { type: String, required: true },
  filters: { type: Object, default: () => ({}) }
})
const emit = defineEmits(['imported'])

const modalElement = ref(null)
const fileInput = ref(null)
const exportFormat = ref('xlsx')
const state = reactive({
  selectedFile: null,
  fileError: '',
  importing: false,
  exporting: false,
  downloadingTemplate: false,
  result: null
})
let importModal = null

const basePath = computed(() => `/${props.resource}`)
const busy = computed(() => state.importing || state.exporting || state.downloadingTemplate)

function timestamp() {
  const now = new Date()
  const pad = (value) => String(value).padStart(2, '0')
  return `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}_${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}`
}

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

function saveResponse(response, fallbackFilename) {
  const disposition = response.headers['content-disposition'] || ''
  const utf8Filename = disposition.match(/filename\*=UTF-8''([^;]+)/i)
  let filename = fallbackFilename
  if (utf8Filename) {
    try {
      filename = decodeURIComponent(utf8Filename[1])
    } catch {
      // 使用按模块和时间生成的备用文件名
    }
  }
  saveBlob(response.data, filename)
}

function validateFile(file) {
  if (!file) {
    return '请选择需要导入的文件'
  }
  const extension = file.name.includes('.') ? file.name.split('.').pop().toLowerCase() : ''
  if (!ACCEPTED_EXTENSIONS.includes(extension)) {
    return '文件格式不支持，请选择 .xlsx、.xls 或 .csv 文件'
  }
  if (file.size === 0) {
    return '上传文件为空，请选择包含数据的文件'
  }
  if (file.size > MAX_FILE_SIZE) {
    return '文件大小不能超过 5MB，请拆分文件后分批导入'
  }
  return ''
}

function openImport() {
  if (busy.value) {
    return
  }
  state.selectedFile = null
  state.fileError = ''
  state.result = null
  if (fileInput.value) {
    fileInput.value.value = ''
  }
  importModal.show()
}

function selectFile(event) {
  state.selectedFile = event.target.files?.[0] || null
  state.fileError = validateFile(state.selectedFile)
  state.result = null
}

async function downloadTemplate() {
  if (state.downloadingTemplate || state.importing) {
    return
  }
  state.downloadingTemplate = true
  try {
    const response = await Api.get(`${basePath.value}/import/template`, {
      responseType: 'blob',
      timeout: 60000
    })
    saveResponse(response, `${props.label}导入模板.xlsx`)
  } catch {
    // 文件响应中的 JSON 错误已由响应拦截器解析并提示
  } finally {
    state.downloadingTemplate = false
  }
}

async function submitImport() {
  if (state.importing) {
    return
  }
  state.fileError = validateFile(state.selectedFile)
  if (state.fileError) {
    fileInput.value?.focus()
    return
  }

  const formData = new FormData()
  formData.append('file', state.selectedFile)
  state.importing = true
  state.result = null
  try {
    const data = await Api.post(`${basePath.value}/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000
    })
    state.result = {
      successCount: Number(data?.success_count) || 0,
      failureCount: Number(data?.failure_count) || 0,
      errors: Array.isArray(data?.errors) ? data.errors : []
    }
    const message = `导入完成：成功 ${state.result.successCount} 条，失败 ${state.result.failureCount} 条`
    toast(message, state.result.failureCount ? 'warning' : 'success')
    if (state.result.successCount > 0) {
      emit('imported')
    }
    state.selectedFile = null
    if (fileInput.value) {
      fileInput.value.value = ''
    }
  } catch {
    // 请求错误已由响应拦截器统一提示，保留已选文件便于修正后重试
  } finally {
    state.importing = false
  }
}

async function exportData() {
  if (state.exporting) {
    return
  }
  state.exporting = true
  try {
    const response = await Api.get(`${basePath.value}/export`, {
      params: { ...props.filters, format: exportFormat.value },
      responseType: 'blob',
      timeout: 60000
    })
    saveResponse(response, `${props.label}列表_${timestamp()}.${exportFormat.value}`)
    toast(`${props.label}列表导出成功`, 'success')
  } catch {
    // 请求错误已由响应拦截器统一提示
  } finally {
    state.exporting = false
  }
}

function downloadFailures() {
  if (!state.result?.errors.length) {
    return
  }
  const escapeCell = (value) => `"${String(value ?? '').replace(/"/g, '""')}"`
  const rows = [
    ['行号', '字段', '错误原因'],
    ...state.result.errors.map((error) => [error.row, error.field, error.reason])
  ]
  const content = `\ufeff${rows.map((row) => row.map(escapeCell).join(',')).join('\r\n')}`
  saveBlob(
    new Blob([content], { type: 'text/csv;charset=utf-8' }),
    `${props.label}导入失败明细_${timestamp()}.csv`
  )
}

onMounted(() => {
  importModal = new Modal(modalElement.value)
})

onBeforeUnmount(() => {
  importModal?.dispose()
})
</script>

<template>
  <div class="data-transfer-actions d-flex flex-wrap align-items-center gap-2">
    <button type="button" class="btn btn-light text-secondary btn-sm" :id="`import-${resource}`" :disabled="busy" @click="openImport">
      导入文件
    </button>
    <label class="visually-hidden" :for="`export-format-${resource}`">导出格式</label>
    <select v-model="exportFormat" class="form-select form-select-sm export-format-select" :id="`export-format-${resource}`" :disabled="busy" aria-label="导出格式">
      <option value="xlsx">Excel (.xlsx)</option>
      <option value="csv">CSV (.csv)</option>
    </select>
    <button type="button" class="btn btn-light text-secondary btn-sm" :id="`export-${resource}`" :disabled="busy" @click="exportData">
      <span v-if="state.exporting" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
      {{ state.exporting ? '导出中...' : '导出' }}
    </button>
  </div>

  <div ref="modalElement" class="modal fade" :id="`import-modal-${resource}`" tabindex="-1" :aria-labelledby="`import-title-${resource}`" aria-hidden="true">
    <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
      <div class="modal-content">
        <div class="modal-header">
          <h2 class="modal-title" :id="`import-title-${resource}`">导入{{ label }}</h2>
          <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="关闭" :disabled="state.importing"></button>
        </div>
        <div class="modal-body">
          <div class="alert alert-light border small">
            支持 Excel（.xlsx / .xls）和 CSV（.csv），文件不超过 5MB，单次最多导入 1000 条。合法数据会正常新增，错误数据不会导入。
          </div>
          <button type="button" class="btn btn-outline-primary btn-sm mb-3" :id="`download-template-${resource}`" :disabled="state.importing || state.downloadingTemplate" @click="downloadTemplate">
            <span v-if="state.downloadingTemplate" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
            {{ state.downloadingTemplate ? '下载中...' : '下载导入模板' }}
          </button>
          <div>
            <label class="form-label" :for="`import-file-${resource}`">选择导入文件 <span class="text-danger">*</span></label>
            <input ref="fileInput" class="form-control" :class="{ 'is-invalid': state.fileError }" :id="`import-file-${resource}`" type="file" accept=".xlsx,.xls,.csv" :disabled="state.importing" required @change="selectFile">
            <div class="form-text">Excel 模板请在“导入数据”工作表填写；“填写示例”和“字段说明”工作表不会被导入。</div>
            <div v-if="state.fileError" class="invalid-feedback d-block" role="alert">{{ state.fileError }}</div>
          </div>

          <div v-if="state.result" class="mt-4">
            <div class="alert" :class="state.result.failureCount ? 'alert-warning' : 'alert-success'" role="status">
              导入完成：成功 <strong>{{ state.result.successCount }}</strong> 条，失败 <strong>{{ state.result.failureCount }}</strong> 条。
              <span v-if="state.result.successCount">列表已自动刷新。</span>
            </div>
            <template v-if="state.result.errors.length">
              <div class="d-flex align-items-center justify-content-between gap-2 mb-2">
                <h3 class="fs-6 mb-0">失败明细</h3>
                <button type="button" class="btn btn-outline-secondary btn-sm" @click="downloadFailures">下载失败明细</button>
              </div>
              <div class="table-responsive import-errors">
                <table class="table table-sm table-striped align-middle mb-0">
                  <thead>
                    <tr><th scope="col">行号</th><th scope="col">字段</th><th scope="col">错误原因</th></tr>
                  </thead>
                  <tbody>
                    <tr v-for="error in state.result.errors" :key="`${error.row}-${error.field}`">
                      <td>{{ error.row }}</td>
                      <td>{{ error.field }}</td>
                      <td>{{ error.reason }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </template>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-light" data-bs-dismiss="modal" :disabled="state.importing">关闭</button>
          <button type="button" class="btn btn-primary" :id="`submit-import-${resource}`" :disabled="state.importing || Boolean(state.selectedFile && state.fileError)" @click="submitImport">
            <span v-if="state.importing" class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
            {{ state.importing ? '导入中...' : '开始导入' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.data-transfer-actions .btn,
.export-format-select {
    height: 32px;
    min-height: 32px;
}

.data-transfer-actions .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding-top: 0;
    padding-bottom: 0;
    border-color: transparent;
    box-shadow: none;
}

.data-transfer-actions .btn-light {
    color: #475569 !important;
    background: #f1f5f9;
}

.data-transfer-actions .btn-light:hover:not(:disabled) {
    color: #1e293b !important;
    background: #e2e8f0;
}

.export-format-select {
    width: 136px;
    min-width: 136px;
    padding: 0 1.9rem 0 0.65rem;
    background-position: right 0.55rem center;
    font-size: 0.8125rem;
    line-height: 1.5;
}

.import-errors {
    max-height: 260px;
    overflow-y: auto;
}
</style>
