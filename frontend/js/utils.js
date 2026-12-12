// 通用工具：提供并发安全的加载层、消息提示、确认弹窗、表单校验与文本格式化
(function () {
    'use strict';

    let loadingCount = 0;
    let loadingElement = null;

    // 创建全局加载遮罩，避免各页面重复编写加载结构
    function ensureLoadingElement() {
        if (loadingElement && document.body.contains(loadingElement)) {
            return loadingElement;
        }
        loadingElement = document.createElement('div');
        loadingElement.className = 'loading-overlay';
        loadingElement.setAttribute('role', 'status');
        loadingElement.setAttribute('aria-live', 'polite');
        loadingElement.innerHTML = '<div class="loading-box"><span class="spinner-border text-primary" aria-hidden="true"></span><span>正在处理，请稍候...</span></div>';
        document.body.appendChild(loadingElement);
        return loadingElement;
    }

    // 每次请求独立计数，只有全部请求完成后才隐藏加载层
    function showLoading() {
        loadingCount += 1;
        ensureLoadingElement().hidden = false;
    }

    // 防止异常场景出现负数计数或加载层无法关闭
    function hideLoading() {
        loadingCount = Math.max(0, loadingCount - 1);
        if (loadingCount === 0 && loadingElement) {
            loadingElement.hidden = true;
        }
    }

    // 使用 Bootstrap Toast 显示不会阻塞操作的全局消息
    function toast(message, type) {
        const toastType = ['success', 'danger', 'warning', 'info'].includes(type) ? type : 'info';
        let container = document.getElementById('globalToastContainer');
        if (!container) {
            container = document.createElement('div');
            container.id = 'globalToastContainer';
            container.className = 'global-toast-container';
            container.setAttribute('aria-live', 'polite');
            container.setAttribute('aria-atomic', 'true');
            document.body.appendChild(container);
        }

        const toastElement = document.createElement('div');
        toastElement.className = `toast align-items-center text-bg-${toastType} border-0`;
        toastElement.setAttribute('role', 'alert');
        toastElement.setAttribute('aria-live', 'assertive');
        toastElement.setAttribute('aria-atomic', 'true');

        const wrapper = document.createElement('div');
        wrapper.className = 'd-flex';
        const body = document.createElement('div');
        body.className = 'toast-body';
        body.textContent = String(message || '操作完成');
        const closeButton = document.createElement('button');
        closeButton.type = 'button';
        closeButton.className = 'btn-close btn-close-white me-2 m-auto';
        closeButton.setAttribute('data-bs-dismiss', 'toast');
        closeButton.setAttribute('aria-label', '关闭');
        wrapper.append(body, closeButton);
        toastElement.appendChild(wrapper);
        container.appendChild(toastElement);

        if (window.bootstrap && bootstrap.Toast) {
            const instance = new bootstrap.Toast(toastElement, { autohide: true, delay: 3000 });
            toastElement.addEventListener('hidden.bs.toast', function () {
                instance.dispose();
                toastElement.remove();
            }, { once: true });
            instance.show();
        } else {
            toastElement.classList.add('show');
            window.setTimeout(function () { toastElement.remove(); }, 3000);
        }
    }

    // 返回 Promise 的 Bootstrap 二次确认框，关闭或取消均返回 false
    function confirmAction(message, options) {
        const config = options || {};
        return new Promise(function (resolve) {
            if (!window.bootstrap || !bootstrap.Modal) {
                resolve(window.confirm(String(message || '确定执行此操作吗？')));
                return;
            }

            const modalElement = document.createElement('div');
            modalElement.className = 'modal fade';
            modalElement.tabIndex = -1;
            modalElement.setAttribute('aria-labelledby', 'globalConfirmTitle');
            modalElement.setAttribute('aria-hidden', 'true');
            modalElement.innerHTML = `
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title" id="globalConfirmTitle">${escapeHtml(config.title || '操作确认')}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="关闭"></button>
                        </div>
                        <div class="modal-body">${escapeHtml(message || '确定执行此操作吗？')}</div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-light" data-bs-dismiss="modal">${escapeHtml(config.cancelText || '取消')}</button>
                            <button type="button" class="btn ${escapeHtml(config.confirmClass || 'btn-danger')}" data-confirm="true">${escapeHtml(config.confirmText || '确认删除')}</button>
                        </div>
                    </div>
                </div>`;
            document.body.appendChild(modalElement);

            const instance = new bootstrap.Modal(modalElement, { backdrop: 'static', keyboard: true });
            let confirmed = false;
            modalElement.querySelector('[data-confirm="true"]').addEventListener('click', function () {
                confirmed = true;
                instance.hide();
            }, { once: true });
            modalElement.addEventListener('hidden.bs.modal', function () {
                resolve(confirmed);
                instance.dispose();
                modalElement.remove();
            }, { once: true });
            instance.show();
        });
    }

    // 触发表单原生 HTML5 校验，并展示 Bootstrap 校验样式
    function validateForm(form) {
        form.classList.add('was-validated');
        if (!form.checkValidity()) {
            form.reportValidity();
            return false;
        }
        return true;
    }

    // 重置表单校验状态，供新增和编辑弹窗复用
    function resetFormValidation(form) {
        form.classList.remove('was-validated');
        Array.from(form.elements).forEach(function (element) {
            if (typeof element.setCustomValidity === 'function') {
                element.setCustomValidity('');
            }
        });
    }

    // 转义动态文本，防止接口数据或用户输入注入 HTML
    function escapeHtml(value) {
        return String(value === null || value === undefined ? '' : value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    // 将后端日期统一格式化为本地中文日期时间
    function formatDate(value) {
        if (!value) {
            return '--';
        }
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) {
            return String(value);
        }
        return date.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        });
    }

    window.Utils = Object.freeze({
        showLoading: showLoading,
        hideLoading: hideLoading,
        toast: toast,
        confirm: confirmAction,
        validateForm: validateForm,
        resetFormValidation: resetFormValidation,
        escapeHtml: escapeHtml,
        formatDate: formatDate
    });
})();
