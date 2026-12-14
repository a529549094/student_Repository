import { Modal, Toast } from 'bootstrap'

let loadingCount = 0
let loadingElement = null

function ensureLoadingElement() {
  if (loadingElement && document.body.contains(loadingElement)) {
    return loadingElement
  }
  loadingElement = document.createElement('div')
  loadingElement.className = 'loading-overlay'
  loadingElement.setAttribute('role', 'status')
  loadingElement.setAttribute('aria-live', 'polite')
  loadingElement.innerHTML = '<div class="loading-box"><span class="spinner-border text-primary" aria-hidden="true"></span><span>正在处理，请稍候...</span></div>'
  document.body.appendChild(loadingElement)
  return loadingElement
}

export function showLoading() {
  loadingCount += 1
  ensureLoadingElement().hidden = false
}

export function hideLoading() {
  loadingCount = Math.max(0, loadingCount - 1)
  if (loadingCount === 0 && loadingElement) {
    loadingElement.hidden = true
  }
}

export function toast(message, type = 'info') {
  const toastType = ['success', 'danger', 'warning', 'info'].includes(type) ? type : 'info'
  let container = document.getElementById('globalToastContainer')
  if (!container) {
    container = document.createElement('div')
    container.id = 'globalToastContainer'
    container.className = 'global-toast-container'
    container.setAttribute('aria-live', 'polite')
    container.setAttribute('aria-atomic', 'true')
    document.body.appendChild(container)
  }

  const toastElement = document.createElement('div')
  toastElement.className = `toast app-toast app-toast-${toastType} fade`
  toastElement.setAttribute('role', 'alert')
  toastElement.setAttribute('aria-live', 'assertive')
  toastElement.setAttribute('aria-atomic', 'true')

  const wrapper = document.createElement('div')
  wrapper.className = 'd-flex align-items-center'
  const icon = document.createElement('span')
  icon.className = 'toast-icon'
  icon.setAttribute('aria-hidden', 'true')
  icon.textContent = { success: '✓', danger: '!', warning: '!', info: 'i' }[toastType]
  const body = document.createElement('div')
  body.className = 'toast-body'
  body.textContent = String(message || '操作完成')
  const closeButton = document.createElement('button')
  closeButton.type = 'button'
  closeButton.className = 'btn-close flex-shrink-0'
  closeButton.setAttribute('data-bs-dismiss', 'toast')
  closeButton.setAttribute('aria-label', '关闭')
  wrapper.append(icon, body, closeButton)
  toastElement.appendChild(wrapper)
  container.appendChild(toastElement)

  const instance = new Toast(toastElement, { autohide: true, delay: 3000 })
  toastElement.addEventListener('hidden.bs.toast', () => {
    instance.dispose()
    toastElement.remove()
  }, { once: true })
  instance.show()
}

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

export function confirmAction(message, options = {}) {
  return new Promise((resolve) => {
    const modalElement = document.createElement('div')
    modalElement.className = 'modal fade confirm-modal'
    modalElement.tabIndex = -1
    modalElement.setAttribute('aria-labelledby', 'globalConfirmTitle')
    modalElement.setAttribute('aria-hidden', 'true')
    modalElement.innerHTML = `
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title" id="globalConfirmTitle">${escapeHtml(options.title || '操作确认')}</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="关闭"></button>
          </div>
          <div class="modal-body">
            <div class="confirm-body-content">
              <span class="confirm-warning-icon" aria-hidden="true">!</span>
              <p class="confirm-message">${escapeHtml(message || '确定执行此操作吗？')}</p>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-light" data-bs-dismiss="modal">${escapeHtml(options.cancelText || '取消')}</button>
            <button type="button" class="btn ${escapeHtml(options.confirmClass || 'btn-danger')}" data-confirm="true">${escapeHtml(options.confirmText || '确认删除')}</button>
          </div>
        </div>
      </div>`
    document.body.appendChild(modalElement)

    const instance = new Modal(modalElement, { backdrop: 'static', keyboard: true })
    let confirmed = false
    modalElement.querySelector('[data-confirm="true"]').addEventListener('click', () => {
      confirmed = true
      instance.hide()
    }, { once: true })
    modalElement.addEventListener('hidden.bs.modal', () => {
      resolve(confirmed)
      instance.dispose()
      modalElement.remove()
    }, { once: true })
    instance.show()
  })
}

export function validateForm(form) {
  form.classList.add('was-validated')
  if (!form.checkValidity()) {
    form.reportValidity()
    return false
  }
  return true
}

export function resetFormValidation(form) {
  form.classList.remove('was-validated')
  Array.from(form.elements).forEach((element) => {
    if (typeof element.setCustomValidity === 'function') {
      element.setCustomValidity('')
    }
  })
}

export function formatDate(value) {
  if (!value) {
    return '--'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return String(value)
  }
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  })
}
