// 认证与公共导航：处理登录注册、本地用户状态、路由守卫和退出登录
(function () {
    'use strict';

    const USER_STORAGE_KEY = 'student_management_user';
    const protectedPages = ['home', 'students', 'teachers'];

    // 从本地存储读取当前用户，损坏数据会被安全清理
    function getCurrentUser() {
        const rawUser = localStorage.getItem(USER_STORAGE_KEY);
        if (!rawUser) {
            return null;
        }
        try {
            return JSON.parse(rawUser);
        } catch (error) {
            localStorage.removeItem(USER_STORAGE_KEY);
            return null;
        }
    }

    // 保存接口返回的用户信息，不在本地保存密码
    function saveCurrentUser(user) {
        localStorage.setItem(USER_STORAGE_KEY, JSON.stringify({
            id: user.id,
            username: user.username,
            created_at: user.created_at
        }));
    }

    // 受保护页面无登录用户时立即返回登录页
    function requireAuth() {
        const user = getCurrentUser();
        if (!user) {
            window.location.replace('index.html');
            return null;
        }
        return user;
    }

    // 清除用户状态并退出到登录页
    function logout() {
        localStorage.removeItem(USER_STORAGE_KEY);
        window.location.href = 'index.html';
    }

    // 根据当前页面动态生成左侧导航，避免 HTML 中复制导航代码
    function renderSidebar(user) {
        const container = document.getElementById('appSidebar');
        if (!container || !user) {
            return;
        }
        const currentPage = document.body.dataset.page;
        const links = [
            { page: 'home', href: 'home.html', label: '首页' },
            { page: 'students', href: 'students.html', label: '学生数据统计' },
            { page: 'teachers', href: 'teachers.html', label: '老师数据统计' }
        ];
        const navItems = links.map(function (link) {
            const active = currentPage === link.page;
            return `<a class="sidebar-link${active ? ' active' : ''}" href="${link.href}"${active ? ' aria-current="page"' : ''}>${link.label}</a>`;
        }).join('');

        container.innerHTML = `
            <button type="button" class="sidebar-toggle d-lg-none" id="sidebarToggle" aria-label="打开导航" aria-expanded="false" aria-controls="appSidebarPanel">☰</button>
            <aside class="app-sidebar" id="appSidebarPanel" aria-label="主导航">
                <a class="sidebar-brand" href="home.html">成绩管理系统</a>
                <nav class="sidebar-nav">${navItems}</nav>
                <div class="sidebar-footer">
                    <p class="sidebar-user">当前用户：<strong>${Utils.escapeHtml(user.username)}</strong></p>
                    <button type="button" class="btn btn-outline-danger btn-sm w-100" id="logoutButton">退出登录</button>
                </div>
            </aside>
            <div class="sidebar-backdrop" id="sidebarBackdrop" hidden></div>`;

        container.querySelector('#logoutButton').addEventListener('click', logout);
        // 由脚本标记布局状态，登录/注册页不受侧边栏 Flex 布局影响
        document.body.classList.add('has-sidebar');
        bindSidebarToggle(container);
    }

    // 移动端抽屉：同步遮罩、aria-expanded 与 body 状态类
    function bindSidebarToggle(container) {
        const toggle = container.querySelector('#sidebarToggle');
        const backdrop = container.querySelector('#sidebarBackdrop');

        function close() {
            document.body.classList.remove('sidebar-open');
            toggle.setAttribute('aria-expanded', 'false');
            backdrop.hidden = true;
        }

        function open() {
            document.body.classList.add('sidebar-open');
            toggle.setAttribute('aria-expanded', 'true');
            backdrop.hidden = false;
        }

        toggle.addEventListener('click', function () {
            if (document.body.classList.contains('sidebar-open')) {
                close();
            } else {
                open();
            }
        });
        backdrop.addEventListener('click', close);
    }

    // 切换认证按钮的提交状态，防止连续点击产生重复请求
    function setSubmitting(button, submitting, text) {
        button.disabled = submitting;
        if (submitting) {
            button.dataset.originalText = button.textContent;
            button.innerHTML = `<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>${text}`;
        } else {
            button.textContent = button.dataset.originalText || '提交';
            delete button.dataset.originalText;
        }
    }

    // 绑定登录表单，成功提示后保存用户并进入首页
    function bindLoginForm() {
        const form = document.getElementById('loginForm');
        if (!form) {
            return;
        }
        const usernameInput = document.getElementById('loginUsername');
        const passwordInput = document.getElementById('loginPassword');
        const submitButton = document.getElementById('loginSubmit');
        let submitting = false;

        usernameInput.addEventListener('input', function () { usernameInput.setCustomValidity(''); });
        form.addEventListener('submit', async function (event) {
            event.preventDefault();
            if (submitting) {
                return;
            }
            usernameInput.setCustomValidity(usernameInput.value.trim() ? '' : '请输入用户名');
            if (!Utils.validateForm(form)) {
                return;
            }
            submitting = true;
            setSubmitting(submitButton, true, '登录中...');
            try {
                const user = await Api.post('/auth/login', {
                    username: usernameInput.value.trim(),
                    password: passwordInput.value
                });
                saveCurrentUser(user);
                Utils.toast('登录成功，欢迎回来', 'success');
                window.setTimeout(function () { window.location.href = 'home.html'; }, 500);
            } catch (error) {
                // 错误消息已由响应拦截器统一提示
            } finally {
                submitting = false;
                setSubmitting(submitButton, false);
            }
        });
    }

    // 绑定注册表单，校验两次密码后提交并返回登录页
    function bindRegisterForm() {
        const form = document.getElementById('registerForm');
        if (!form) {
            return;
        }
        const usernameInput = document.getElementById('registerUsername');
        const passwordInput = document.getElementById('registerPassword');
        const confirmInput = document.getElementById('registerConfirmPassword');
        const submitButton = document.getElementById('registerSubmit');
        let submitting = false;

        usernameInput.addEventListener('input', function () { usernameInput.setCustomValidity(''); });
        passwordInput.addEventListener('input', function () { confirmInput.setCustomValidity(''); });
        confirmInput.addEventListener('input', function () { confirmInput.setCustomValidity(''); });
        form.addEventListener('submit', async function (event) {
            event.preventDefault();
            if (submitting) {
                return;
            }
            usernameInput.setCustomValidity(usernameInput.value.trim() ? '' : '请输入用户名');
            confirmInput.setCustomValidity(passwordInput.value === confirmInput.value ? '' : '两次输入的密码不一致');
            if (!Utils.validateForm(form)) {
                return;
            }
            submitting = true;
            setSubmitting(submitButton, true, '注册中...');
            try {
                await Api.post('/auth/register', {
                    username: usernameInput.value.trim(),
                    password: passwordInput.value
                });
                Utils.toast('注册成功，请使用新账号登录', 'success');
                window.setTimeout(function () { window.location.href = 'index.html'; }, 500);
            } catch (error) {
                // 错误消息已由响应拦截器统一提示
            } finally {
                submitting = false;
                setSubmitting(submitButton, false);
            }
        });
    }

    // 按页面类型初始化认证表单或导航守卫
    function initialize() {
        const page = document.body.dataset.page;
        if (protectedPages.includes(page)) {
            const user = requireAuth();
            if (user) {
                renderSidebar(user);
            }
        } else if (page === 'login') {
            bindLoginForm();
        } else if (page === 'register') {
            bindRegisterForm();
        }
    }

    window.Auth = Object.freeze({
        getCurrentUser: getCurrentUser,
        requireAuth: requireAuth,
        logout: logout,
        renderSidebar: renderSidebar
    });

    document.addEventListener('DOMContentLoaded', initialize);
})();
