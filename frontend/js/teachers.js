// 老师管理逻辑：实现查询、分页、排序、选择、增删改及空页修正
(function () {
    'use strict';

    const sortFields = new Set(['id', 'teacher_no', 'name', 'subject', 'phone', 'created_at']);
    const state = {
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
    };
    const elements = {};
    let teacherModal = null;

    // 缓存页面元素，所有事件仅在初始化时绑定一次
    function cacheElements() {
        elements.searchForm = document.getElementById('teacherSearchForm');
        elements.keyword = document.getElementById('teacherKeyword');
        elements.resetSearch = document.getElementById('resetTeacherSearch');
        elements.pageSize = document.getElementById('teacherPageSize');
        elements.refresh = document.getElementById('refreshTeachers');
        elements.add = document.getElementById('addTeacher');
        elements.tableHead = document.getElementById('teacherTableHead');
        elements.tableBody = document.getElementById('teacherTableBody');
        elements.selectAll = document.getElementById('selectAllTeachers');
        elements.selectedInfo = document.getElementById('teacherSelectedInfo');
        elements.batchDelete = document.getElementById('batchDeleteTeachers');
        elements.pagination = document.getElementById('teacherPagination');
        elements.paginationInfo = document.getElementById('teacherPaginationInfo');
        elements.modal = document.getElementById('teacherModal');
        elements.modalTitle = document.getElementById('teacherModalTitle');
        elements.form = document.getElementById('teacherForm');
        elements.save = document.getElementById('saveTeacher');
        elements.teacherNo = document.getElementById('teacherNo');
        elements.teacherName = document.getElementById('teacherName');
        elements.subject = document.getElementById('teacherSubject');
        elements.phone = document.getElementById('teacherPhone');
    }

    // 安全输出接口字段，所有插值均经过 HTML 转义
    function display(value) {
        return Utils.escapeHtml(value === null || value === undefined || value === '' ? '--' : value);
    }

    // 显示加载、空数据或请求失败等表格状态
    function showTableMessage(message, isError) {
        elements.tableBody.innerHTML = '';
        const row = document.createElement('tr');
        const cell = document.createElement('td');
        cell.colSpan = 8;
        cell.className = `empty-cell${isError ? ' text-danger' : ''}`;
        cell.textContent = message;
        row.appendChild(cell);
        elements.tableBody.appendChild(row);
    }

    // 渲染老师数据行及行内编辑、删除按钮
    function renderTable() {
        if (state.loadError) {
            showTableMessage(state.loadError, true);
            return;
        }
        if (!state.items.length) {
            const message = state.keyword
                ? '未找到符合条件的老师，请调整关键词后重试'
                : '暂无老师数据，点击“新增老师”开始录入';
            showTableMessage(message, false);
            return;
        }
        elements.tableBody.innerHTML = state.items.map(function (teacher) {
            const id = Number(teacher.id);
            const checked = state.selected.has(id) ? ' checked' : '';
            return `
                <tr>
                    <td class="text-center"><input class="form-check-input teacher-row-check" type="checkbox" data-id="${id}" aria-label="选择老师 ${display(teacher.name)}"${checked}></td>
                    <td>${display(teacher.id)}</td>
                    <td>${display(teacher.teacher_no)}</td>
                    <td class="fw-medium">${display(teacher.name)}</td>
                    <td>${display(teacher.subject)}</td>
                    <td>${display(teacher.phone)}</td>
                    <td>${display(Utils.formatDate(teacher.created_at))}</td>
                    <td>
                        <div class="action-buttons">
                            <button type="button" class="btn btn-sm btn-outline-primary" data-action="edit" data-id="${id}">编辑</button>
                            <button type="button" class="btn btn-sm btn-outline-danger" data-action="delete" data-id="${id}">删除</button>
                        </div>
                    </td>
                </tr>`;
        }).join('');
    }

    // 更新表头排序方向、颜色和屏幕阅读器状态
    function renderSorting() {
        elements.tableHead.querySelectorAll('[data-sort-field]').forEach(function (button) {
            const field = button.dataset.sortField;
            const active = field === state.sortField;
            button.classList.toggle('active', active);
            button.querySelector('.sort-indicator').textContent = active ? (state.order === 'asc' ? '↑' : '↓') : '↕';
            const heading = button.closest('th');
            if (active) {
                heading.setAttribute('aria-sort', state.order === 'asc' ? 'ascending' : 'descending');
            } else {
                heading.removeAttribute('aria-sort');
            }
        });
    }

    // 构造紧凑页码，始终提供上一页、下一页和首尾页
    function renderPagination() {
        const totalPages = Math.max(1, Math.ceil(state.total / state.pageSize));
        const currentPage = Math.min(state.page, totalPages);
        const parts = [];
        parts.push(`<li class="page-item${currentPage <= 1 ? ' disabled' : ''}"><button type="button" class="page-link" data-page="${currentPage - 1}" aria-label="上一页"${currentPage <= 1 ? ' disabled' : ''}>上一页</button></li>`);

        const pageNumbers = new Set([1, totalPages]);
        for (let page = Math.max(1, currentPage - 2); page <= Math.min(totalPages, currentPage + 2); page += 1) {
            pageNumbers.add(page);
        }
        let previousPage = 0;
        Array.from(pageNumbers).sort(function (a, b) { return a - b; }).forEach(function (page) {
            if (previousPage && page - previousPage > 1) {
                parts.push('<li class="page-item disabled"><span class="page-link">…</span></li>');
            }
            const active = page === currentPage;
            parts.push(`<li class="page-item${active ? ' active' : ''}"><button type="button" class="page-link" data-page="${page}"${active ? ' aria-current="page"' : ''}>${page}</button></li>`);
            previousPage = page;
        });
        parts.push(`<li class="page-item${currentPage >= totalPages ? ' disabled' : ''}"><button type="button" class="page-link" data-page="${currentPage + 1}" aria-label="下一页"${currentPage >= totalPages ? ' disabled' : ''}>下一页</button></li>`);
        elements.pagination.innerHTML = parts.join('');
        elements.paginationInfo.textContent = state.total
            ? `共 ${state.total} 条记录，第 ${currentPage} / ${totalPages} 页`
            : '共 0 条记录';
    }

    // 同步当前页全选、半选状态和批量删除可用状态
    function updateSelectionUI() {
        const pageIds = state.items.map(function (item) { return Number(item.id); });
        const selectedOnPage = pageIds.filter(function (id) { return state.selected.has(id); }).length;
        elements.selectAll.disabled = pageIds.length === 0;
        elements.selectAll.checked = pageIds.length > 0 && selectedOnPage === pageIds.length;
        elements.selectAll.indeterminate = selectedOnPage > 0 && selectedOnPage < pageIds.length;
        elements.selectedInfo.textContent = `已选择 ${state.selected.size} 项`;
        elements.batchDelete.disabled = state.selected.size === 0;
    }

    function renderAll() {
        renderTable();
        renderSorting();
        renderPagination();
        updateSelectionUI();
    }

    // 从接口读取列表，若末页被删空则自动请求新的最后一页
    async function loadTeachers() {
        if (state.loading) {
            return;
        }
        state.loading = true;
        state.loadError = '';
        if (!state.items.length) {
            showTableMessage('正在加载老师数据...', false);
        }
        try {
            let data;
            while (true) {
                data = await Api.get('/teachers', {
                    params: {
                        page: state.page,
                        page_size: state.pageSize,
                        keyword: state.keyword,
                        sort_field: state.sortField,
                        order: state.order
                    }
                });
                const responseTotal = Math.max(0, Number(data && data.total) || 0);
                const lastPage = Math.max(1, Math.ceil(responseTotal / state.pageSize));
                if (responseTotal > 0 && state.page > lastPage) {
                    state.page = lastPage;
                    continue;
                }
                if (responseTotal === 0) {
                    state.page = 1;
                }
                break;
            }
            state.items = data && Array.isArray(data.items) ? data.items : [];
            state.total = Math.max(0, Number(data && data.total) || 0);
            state.selected.clear();
        } catch (error) {
            state.items = [];
            state.total = 0;
            state.selected.clear();
            state.loadError = '老师数据加载失败，请点击“刷新”重试';
        } finally {
            state.loading = false;
            renderAll();
        }
    }

    // 重置复用弹窗，避免上一次的编辑值和校验状态残留
    function resetTeacherForm() {
        elements.form.reset();
        Utils.resetFormValidation(elements.form);
        state.editingId = null;
        state.loadingDetail = false;
        elements.save.disabled = false;
    }

    // 打开新增老师弹窗
    function openCreateModal() {
        resetTeacherForm();
        elements.modalTitle.textContent = '新增老师';
        teacherModal.show();
    }

    // 编辑前按 ID 获取老师详情并填充表单
    async function openEditModal(id) {
        resetTeacherForm();
        state.editingId = id;
        state.loadingDetail = true;
        elements.modalTitle.textContent = '编辑老师';
        elements.save.disabled = true;
        teacherModal.show();
        try {
            const teacher = await Api.get(`/teachers/${id}`);
            if (state.editingId !== id) {
                return;
            }
            elements.teacherNo.value = teacher.teacher_no || '';
            elements.teacherName.value = teacher.name || '';
            elements.subject.value = teacher.subject || '';
            elements.phone.value = teacher.phone || '';
        } catch (error) {
            if (state.editingId === id) {
                teacherModal.hide();
                state.editingId = null;
            }
        } finally {
            if (state.editingId === id) {
                state.loadingDetail = false;
                elements.save.disabled = false;
            }
        }
    }

    // 校验必填字段，可选字段留空时按 null 提交
    function validateTeacherForm() {
        [elements.teacherNo, elements.teacherName].forEach(function (input) {
            input.setCustomValidity(input.value.trim() ? '' : '此字段不能为空或仅包含空格');
        });
        if (!Utils.validateForm(elements.form)) {
            return null;
        }
        return {
            teacher_no: elements.teacherNo.value.trim(),
            name: elements.teacherName.value.trim(),
            subject: elements.subject.value.trim() || null,
            phone: elements.phone.value.trim() || null
        };
    }

    function setFormSubmitting(submitting) {
        elements.save.disabled = submitting;
        elements.save.innerHTML = submitting
            ? '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>保存中...'
            : '保存';
    }

    // 新增与编辑共用一个提交入口，成功后关闭弹窗并刷新列表
    async function submitTeacherForm(event) {
        event.preventDefault();
        if (state.submitting || state.loadingDetail) {
            return;
        }
        const payload = validateTeacherForm();
        if (!payload) {
            return;
        }
        const editingId = state.editingId;
        const isEdit = editingId !== null;
        state.submitting = true;
        setFormSubmitting(true);
        try {
            if (isEdit) {
                await Api.put(`/teachers/${editingId}`, payload);
            } else {
                await Api.post('/teachers', payload);
            }
            teacherModal.hide();
            Utils.toast(isEdit ? '老师信息更新成功' : '老师新增成功', 'success');
            state.selected.clear();
            if (!isEdit) {
                state.page = 1;
            }
            await loadTeachers();
        } catch (error) {
            // 请求错误已由拦截器提示，保留表单方便用户修正后重试
        } finally {
            state.submitting = false;
            setFormSubmitting(false);
        }
    }

    // 删除后提前修正空页，并清理已无效的选中状态
    function prepareAfterDelete(ids) {
        const deletedIds = new Set(ids.map(Number));
        const remaining = state.items.filter(function (item) { return !deletedIds.has(Number(item.id)); }).length;
        if (remaining === 0 && state.page > 1) {
            state.page -= 1;
        }
        state.selected.clear();
    }

    // 单条删除需要二次确认，成功后处理末页和选中状态
    async function deleteTeacher(id) {
        if (state.deleting) {
            return;
        }
        const teacher = state.items.find(function (item) { return Number(item.id) === id; });
        state.deleting = true;
        try {
            const confirmed = await Utils.confirm(`确定删除老师“${teacher ? teacher.name : id}”吗？此操作不可恢复。`, {
                title: '删除老师',
                confirmText: '确认删除'
            });
            if (!confirmed) {
                return;
            }
            await Api.delete(`/teachers/${id}`);
            Utils.toast('老师删除成功', 'success');
            prepareAfterDelete([id]);
            await loadTeachers();
        } catch (error) {
            // 请求错误已由拦截器统一提示
        } finally {
            state.deleting = false;
        }
    }

    // 批量删除当前已选老师，接口 body 严格使用 ids 数组
    async function batchDeleteTeachers() {
        if (state.deleting || state.selected.size === 0) {
            return;
        }
        const ids = Array.from(state.selected);
        state.deleting = true;
        try {
            const confirmed = await Utils.confirm(`确定删除选中的 ${ids.length} 名老师吗？此操作不可恢复。`, {
                title: '批量删除老师',
                confirmText: '确认删除'
            });
            if (!confirmed) {
                return;
            }
            await Api.delete('/teachers/batch', { data: { ids: ids } });
            Utils.toast(`已删除 ${ids.length} 名老师`, 'success');
            prepareAfterDelete(ids);
            await loadTeachers();
        } catch (error) {
            // 请求错误已由拦截器统一提示
        } finally {
            state.deleting = false;
        }
    }

    // 集中绑定搜索、排序、分页、表格选择和弹窗提交事件
    function bindEvents() {
        elements.searchForm.addEventListener('submit', function (event) {
            event.preventDefault();
            state.keyword = elements.keyword.value.trim();
            state.page = 1;
            state.selected.clear();
            loadTeachers();
        });
        elements.resetSearch.addEventListener('click', function () {
            elements.keyword.value = '';
            state.keyword = '';
            state.page = 1;
            state.pageSize = 10;
            state.sortField = 'id';
            state.order = 'asc';
            state.selected.clear();
            elements.pageSize.value = '10';
            loadTeachers();
        });
        elements.pageSize.addEventListener('change', function () {
            state.pageSize = Number(elements.pageSize.value);
            state.page = 1;
            state.selected.clear();
            loadTeachers();
        });
        elements.refresh.addEventListener('click', loadTeachers);
        elements.add.addEventListener('click', openCreateModal);
        elements.batchDelete.addEventListener('click', batchDeleteTeachers);
        elements.form.addEventListener('submit', submitTeacherForm);
        elements.form.addEventListener('input', function (event) {
            if (typeof event.target.setCustomValidity === 'function') {
                event.target.setCustomValidity('');
            }
        });
        elements.tableHead.addEventListener('click', function (event) {
            const button = event.target.closest('[data-sort-field]');
            if (!button) {
                return;
            }
            const field = button.dataset.sortField;
            if (!sortFields.has(field)) {
                return;
            }
            if (state.sortField === field) {
                state.order = state.order === 'asc' ? 'desc' : 'asc';
            } else {
                state.sortField = field;
                state.order = 'asc';
            }
            state.page = 1;
            state.selected.clear();
            loadTeachers();
        });
        elements.pagination.addEventListener('click', function (event) {
            const button = event.target.closest('button[data-page]');
            if (!button || button.disabled) {
                return;
            }
            const page = Number(button.dataset.page);
            const totalPages = Math.max(1, Math.ceil(state.total / state.pageSize));
            if (!Number.isInteger(page) || page < 1 || page > totalPages || page === state.page) {
                return;
            }
            state.page = page;
            state.selected.clear();
            loadTeachers();
        });
        elements.selectAll.addEventListener('change', function () {
            state.items.forEach(function (item) {
                const id = Number(item.id);
                if (elements.selectAll.checked) {
                    state.selected.add(id);
                } else {
                    state.selected.delete(id);
                }
            });
            elements.tableBody.querySelectorAll('.teacher-row-check').forEach(function (checkbox) {
                checkbox.checked = elements.selectAll.checked;
            });
            updateSelectionUI();
        });
        elements.tableBody.addEventListener('change', function (event) {
            const checkbox = event.target.closest('.teacher-row-check');
            if (!checkbox) {
                return;
            }
            const id = Number(checkbox.dataset.id);
            if (checkbox.checked) {
                state.selected.add(id);
            } else {
                state.selected.delete(id);
            }
            updateSelectionUI();
        });
        elements.tableBody.addEventListener('click', function (event) {
            const button = event.target.closest('button[data-action]');
            if (!button) {
                return;
            }
            const id = Number(button.dataset.id);
            if (button.dataset.action === 'edit') {
                openEditModal(id);
            } else if (button.dataset.action === 'delete') {
                deleteTeacher(id);
            }
        });
    }

    function initialize() {
        if (!Auth.getCurrentUser()) {
            return;
        }
        cacheElements();
        teacherModal = new bootstrap.Modal(elements.modal);
        bindEvents();
        renderSorting();
        loadTeachers();
    }

    document.addEventListener('DOMContentLoaded', initialize);
})();
