// Axios 请求封装：统一接口地址、并发加载状态、业务错误与网络错误提示
(function () {
    'use strict';

    const instance = axios.create({
        baseURL: 'http://127.0.0.1:8000/api',
        timeout: 15000,
        headers: {
            'Content-Type': 'application/json'
        }
    });

    // 请求发出时开启全局加载，拦截器内不处理页面业务状态
    instance.interceptors.request.use(function (config) {
        Utils.showLoading();
        return config;
    }, function (error) {
        // 此请求尚未进入 onFulfilled，不扣减其他并发请求的加载计数
        Utils.toast('请求未能发出，请稍后重试', 'danger');
        return Promise.reject(error);
    });

    // 响应统一解包 data，业务非 200 与 HTTP、网络异常均只在这里提示
    instance.interceptors.response.use(function (response) {
        Utils.hideLoading();
        const body = response.data;
        if (body && body.code === 200) {
            return body.data;
        }
        const message = body && body.message ? body.message : '服务器返回了无法识别的响应';
        const businessError = new Error(message);
        businessError.code = body && body.code !== undefined ? body.code : response.status;
        businessError.response = response;
        Utils.toast(message, 'danger');
        return Promise.reject(businessError);
    }, function (error) {
        Utils.hideLoading();
        const body = error.response && error.response.data;
        let message = body && body.message;
        if (!message) {
            message = error.response
                ? `请求失败（HTTP ${error.response.status}）`
                : '网络连接失败，请检查后端服务或网络状态';
        }
        Utils.toast(message, 'danger');
        return Promise.reject(error);
    });

    window.Api = Object.freeze({
        request: function (config) { return instance.request(config); },
        get: function (url, config) { return instance.get(url, config); },
        post: function (url, data, config) { return instance.post(url, data, config); },
        put: function (url, data, config) { return instance.put(url, data, config); },
        delete: function (url, config) { return instance.delete(url, config); }
    });
})();
