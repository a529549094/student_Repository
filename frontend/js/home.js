// 首页统计逻辑：并行读取学生成绩统计和教师总数，并展示独立失败状态
(function () {
    'use strict';

    let loading = false;

    // 将统计数字写回卡片，空值与非法数字使用占位符
    function setMetric(elementId, value, isScore) {
        const element = document.getElementById(elementId);
        if (value === null || value === undefined || value === '') {
            element.textContent = '--';
            return;
        }
        const number = Number(value);
        if (!Number.isFinite(number)) {
            element.textContent = '--';
            return;
        }
        element.textContent = isScore ? String(Number(number.toFixed(2))) : String(Math.trunc(number));
    }

    // 柱状图展示的科目及各科配色，分数区间固定为 0~100
    const CHART_SUBJECTS = [
        { key: 'math', label: '数学', color: '#3157d5' },
        { key: 'english', label: '英语', color: '#178268' },
        { key: 'chinese', label: '语文', color: '#b97812' }
    ];

    // 使用原生 SVG 绘制各科平均分柱状图，不引入额外图表库
    function renderSubjectChart(students, total) {
        const container = document.getElementById('subjectChart');
        const hint = document.getElementById('chartHint');
        if (!container || !hint) {
            return;
        }
        if (!students.length) {
            container.innerHTML = '<p class="chart-empty">暂无成绩数据，新增学生后即可查看各科平均分</p>';
            hint.textContent = '';
            return;
        }

        const width = 640;
        const height = 300;
        const padding = { top: 24, right: 24, bottom: 44, left: 48 };
        const plotWidth = width - padding.left - padding.right;
        const plotHeight = height - padding.top - padding.bottom;
        const baseY = padding.top + plotHeight;
        const barWidth = 80;
        const slot = plotWidth / CHART_SUBJECTS.length;

        // 先按字段求和再取平均，缺失或非法分数按 0 处理并限制在 0~100
        const values = CHART_SUBJECTS.map(function (subject) {
            const sum = students.reduce(function (acc, student) {
                const score = Number(student[subject.key]);
                return acc + (Number.isFinite(score) ? score : 0);
            }, 0);
            return Math.min(100, Math.max(0, sum / students.length));
        });

        const grid = [0, 25, 50, 75, 100].map(function (tick) {
            const y = baseY - (tick / 100) * plotHeight;
            return `<line x1="${padding.left}" y1="${y}" x2="${width - padding.right}" y2="${y}" stroke="#e2e7f0" stroke-width="1"></line>`
                + `<text x="${padding.left - 10}" y="${y + 4}" text-anchor="end" font-size="12" fill="#697386">${tick}</text>`;
        }).join('');

        const bars = CHART_SUBJECTS.map(function (subject, index) {
            const value = values[index];
            const barHeight = (value / 100) * plotHeight;
            const x = padding.left + slot * index + (slot - barWidth) / 2;
            const y = baseY - barHeight;
            return `<rect x="${x}" y="${y}" width="${barWidth}" height="${barHeight}" rx="6" fill="${subject.color}">`
                + `<title>${subject.label}平均分 ${value.toFixed(2)}</title></rect>`
                + `<text x="${x + barWidth / 2}" y="${y - 10}" text-anchor="middle" font-size="13" font-weight="600" fill="#26324b">${value.toFixed(2)}</text>`
                + `<text x="${x + barWidth / 2}" y="${baseY + 24}" text-anchor="middle" font-size="13" fill="#536078">${subject.label}</text>`;
        }).join('');

        container.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="数学、英语、语文平均分柱状图">
            ${grid}
            <line x1="${padding.left}" y1="${baseY}" x2="${width - padding.right}" y2="${baseY}" stroke="#9aa4b6" stroke-width="1"></line>
            ${bars}
        </svg>`;
        hint.textContent = total > students.length
            ? `各科平均分基于前 ${students.length} 条学生记录计算，共 ${total} 条`
            : `各科平均分基于 ${students.length} 名学生计算`;
    }

    // 清空学生统计卡片，供接口失败时明确显示不可用状态
    function resetStudentStats() {
        ['averageScore', 'highestScore', 'lowestScore', 'passCount', 'studentTotal'].forEach(function (id) {
            document.getElementById(id).textContent = '--';
        });
    }

    // 加载首页所有数据，单个接口失败不会影响另一个接口的结果展示
    async function loadDashboard() {
        if (loading || !Auth.getCurrentUser()) {
            return;
        }
        loading = true;
        const refreshButton = document.getElementById('refreshDashboard');
        const statusElement = document.getElementById('homeStatus');
        refreshButton.disabled = true;
        refreshButton.textContent = '刷新中...';
        statusElement.classList.add('d-none');

        const results = await Promise.allSettled([
            Api.get('/students/stats'),
            Api.get('/teachers', { params: { page: 1, page_size: 1 } }),
            Api.get('/students', { params: { page: 1, page_size: 100, sort_field: 'id', order: 'asc' } })
        ]);
        const statsResult = results[0];
        const teachersResult = results[1];
        const studentsResult = results[2];
        const errors = [];

        if (statsResult.status === 'fulfilled') {
            const stats = statsResult.value || {};
            setMetric('averageScore', stats.average_score, true);
            setMetric('highestScore', stats.highest_score, true);
            setMetric('lowestScore', stats.lowest_score, true);
            setMetric('passCount', stats.pass_count, false);
            setMetric('studentTotal', stats.total_students, false);
        } else {
            resetStudentStats();
            errors.push('学生统计数据暂时无法加载，请点击刷新重试。');
        }

        if (teachersResult.status === 'fulfilled') {
            setMetric('teacherTotal', teachersResult.value && teachersResult.value.total, false);
        } else {
            setMetric('teacherTotal', null, false);
            errors.push('老师总数暂时无法加载，请点击刷新重试。');
        }

        if (studentsResult.status === 'fulfilled') {
            const studentData = studentsResult.value || {};
            const items = Array.isArray(studentData.items) ? studentData.items : [];
            renderSubjectChart(items, Math.max(items.length, Number(studentData.total) || 0));
        } else {
            document.getElementById('subjectChart').innerHTML = '<p class="chart-empty">柱状图数据暂时无法加载，请点击刷新重试</p>';
            document.getElementById('chartHint').textContent = '';
            errors.push('各科平均分图表暂时无法加载。');
        }

        if (errors.length) {
            statusElement.textContent = errors.join(' ');
            statusElement.classList.remove('d-none');
        }
        refreshButton.disabled = false;
        refreshButton.textContent = '刷新统计';
        loading = false;
    }

    // 首页只绑定一次刷新事件，避免重复请求
    function initialize() {
        if (!Auth.getCurrentUser()) {
            return;
        }
        document.getElementById('refreshDashboard').addEventListener('click', loadDashboard);
        loadDashboard();
    }

    document.addEventListener('DOMContentLoaded', initialize);
})();
