import axios from 'axios'
import { hideLoading, showLoading, toast } from '../utils/ui'

const instance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json'
  }
})

instance.interceptors.request.use((config) => {
  showLoading()
  return config
}, (error) => {
  toast('请求未能发出，请稍后重试', 'danger')
  return Promise.reject(error)
})

instance.interceptors.response.use((response) => {
  hideLoading()
  if (response.config.responseType === 'blob') {
    return response
  }
  const body = response.data
  if (body && body.code === 200) {
    return body.data
  }
  const message = body?.message || '服务器返回了无法识别的响应'
  const businessError = new Error(message)
  businessError.code = body?.code ?? response.status
  businessError.response = response
  toast(message, 'danger')
  return Promise.reject(businessError)
}, async (error) => {
  hideLoading()
  let body = error.response?.data
  if (typeof Blob !== 'undefined' && body instanceof Blob) {
    try {
      body = JSON.parse(await body.text())
    } catch {
      body = null
    }
  }
  const message = body?.message || (error.response
    ? `请求失败（HTTP ${error.response.status}）`
    : '网络连接失败，请检查后端服务或网络状态')
  toast(message, 'danger')
  return Promise.reject(error)
})

export default Object.freeze({
  request: (config) => instance.request(config),
  get: (url, config) => instance.get(url, config),
  post: (url, data, config) => instance.post(url, data, config),
  put: (url, data, config) => instance.put(url, data, config),
  delete: (url, config) => instance.delete(url, config)
})
