import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../components/AuthContext'
import { Leaf, TreePine, AlertCircle } from 'lucide-react'

export default function AuthPage() {
  const { login, register } = useAuth()
  const navigate = useNavigate()

  const [mode, setMode]       = useState('login')   // 'login' | 'register'
  const [name, setName]       = useState('')
  const [email, setEmail]     = useState('')
  const [password, setPass]   = useState('')
  const [error, setError]     = useState('')
  const [loading, setLoading] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (mode === 'register') {
        await register(name, email, password)
      } else {
        await login(email, password)
      }
      navigate('/dashboard')
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Something went wrong'
      setError(Array.isArray(msg) ? msg.map(m => m.msg).join(', ') : String(msg))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-forest-950 via-forest-900 to-earth-900 px-4">
      {/* Logo */}
      <div className="flex items-center gap-3 mb-8">
        <div className="bg-forest-600 p-3 rounded-full">
          <TreePine className="text-forest-50" size={32} />
        </div>
        <div>
          <h1 className="text-3xl font-display font-bold text-forest-100 leading-tight">
            ForestGuard AI
          </h1>
          <p className="text-sm text-forest-400">Satellite Forest Monitoring</p>
        </div>
      </div>

      {/* Card */}
      <div className="w-full max-w-sm bg-forest-900/70 border border-forest-700 rounded-2xl p-8 shadow-2xl backdrop-blur">
        <h2 className="text-xl font-display font-semibold text-forest-100 mb-6 text-center">
          {mode === 'login' ? 'Sign In' : 'Create Account'}
        </h2>

        <form onSubmit={submit} className="space-y-4">
          {mode === 'register' && (
            <div>
              <label className="block text-xs text-forest-400 mb-1">Full Name</label>
              <input
                type="text" required value={name} onChange={e => setName(e.target.value)}
                placeholder="Jane Ranger"
                className="w-full bg-forest-800 border border-forest-600 rounded-lg px-4 py-2.5 text-forest-100 placeholder-forest-500 focus:outline-none focus:ring-2 focus:ring-forest-500 text-sm"
              />
            </div>
          )}
          <div>
            <label className="block text-xs text-forest-400 mb-1">Email</label>
            <input
              type="email" required value={email} onChange={e => setEmail(e.target.value)}
              placeholder="ranger@forest.gov"
              className="w-full bg-forest-800 border border-forest-600 rounded-lg px-4 py-2.5 text-forest-100 placeholder-forest-500 focus:outline-none focus:ring-2 focus:ring-forest-500 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-forest-400 mb-1">Password</label>
            <input
              type="password" required value={password} onChange={e => setPass(e.target.value)}
              placeholder="••••••••"
              className="w-full bg-forest-800 border border-forest-600 rounded-lg px-4 py-2.5 text-forest-100 placeholder-forest-500 focus:outline-none focus:ring-2 focus:ring-forest-500 text-sm"
            />
          </div>

          {error && (
            <div className="flex items-start gap-2 bg-red-900/40 border border-red-700 rounded-lg p-3 text-sm text-red-300">
              <AlertCircle size={16} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit" disabled={loading}
            className="w-full bg-forest-600 hover:bg-forest-500 disabled:opacity-50 text-forest-50 font-semibold py-2.5 rounded-lg transition-colors text-sm"
          >
            {loading ? 'Please wait…' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <p className="mt-5 text-center text-sm text-forest-500">
          {mode === 'login' ? "Don't have an account? " : 'Already have an account? '}
          <button
            onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}
            className="text-forest-300 hover:text-forest-100 font-medium"
          >
            {mode === 'login' ? 'Register' : 'Sign In'}
          </button>
        </p>
      </div>

      <p className="mt-6 text-xs text-forest-700 text-center">
        Demo mode: no GEE credentials needed — synthetic NDVI data shown.
      </p>
    </div>
  )
}
