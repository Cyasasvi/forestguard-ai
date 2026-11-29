import React, { createContext, useContext, useState, useEffect } from 'react'
import { loginUser, registerUser } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('fg_token')
    const email = localStorage.getItem('fg_email')
    if (token) setUser({ token, email })
    setLoading(false)
  }, [])

  const login = async (email, password) => {
    const { data } = await loginUser(email, password)
    localStorage.setItem('fg_token', data.access_token)
    localStorage.setItem('fg_email', email)
    setUser({ token: data.access_token, email })
    return data
  }

  const register = async (name, email, password) => {
    const { data } = await registerUser(name, email, password)
    localStorage.setItem('fg_token', data.access_token)
    localStorage.setItem('fg_email', email)
    setUser({ token: data.access_token, email })
    return data
  }

  const logout = () => {
    localStorage.removeItem('fg_token')
    localStorage.removeItem('fg_email')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
