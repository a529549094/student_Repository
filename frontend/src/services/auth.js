const USER_STORAGE_KEY = 'student_management_user'

export function getCurrentUser() {
  const rawUser = localStorage.getItem(USER_STORAGE_KEY)
  if (!rawUser) {
    return null
  }
  try {
    return JSON.parse(rawUser)
  } catch {
    localStorage.removeItem(USER_STORAGE_KEY)
    return null
  }
}

export function saveCurrentUser(user) {
  localStorage.setItem(USER_STORAGE_KEY, JSON.stringify({
    id: user.id,
    username: user.username,
    created_at: user.created_at
  }))
}

export function clearCurrentUser() {
  localStorage.removeItem(USER_STORAGE_KEY)
}
