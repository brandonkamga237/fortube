import { useState, useEffect } from 'react'
import { LoginGate } from './LoginGate'
import { Dashboard } from './Dashboard'

const SESSION_KEY = 'ft_admin_key'

export default function AdminApp() {
  const [adminKey, setAdminKey] = useState<string | null>(
    () => sessionStorage.getItem(SESSION_KEY)
  )

  const handleAuth = (key: string) => {
    sessionStorage.setItem(SESSION_KEY, key)
    setAdminKey(key)
  }

  const handleLogout = () => {
    sessionStorage.removeItem(SESSION_KEY)
    setAdminKey(null)
  }

  if (!adminKey) {
    return <LoginGate onAuth={handleAuth} />
  }

  return <Dashboard adminKey={adminKey} onLogout={handleLogout} />
}
