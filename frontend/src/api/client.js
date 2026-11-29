import axios from 'axios'

// In dev Vite proxies /api → localhost:8000. In prod, hit the Render backend directly.
const BASE = import.meta.env.VITE_API_URL || '/api'

const client = axios.create({ baseURL: BASE })

// Inject JWT on every request
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('fg_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ── Auth ──────────────────────────────────────────────────────────────────────
export const registerUser = (name, email, password) =>
  client.post('/register', { name, email, password })

export const loginUser = (email, password) =>
  client.post('/login', { email, password })

// ── Forest Health ─────────────────────────────────────────────────────────────
export const fetchForestHealth = (lat, lon) =>
  client.post('/forest-health', { lat, lon })

// ── Fire Risk ─────────────────────────────────────────────────────────────────
export const fetchFireRisk = (payload) =>
  client.post('/fire-risk', payload)

// ── Carbon & Oxygen ──────────────────────────────────────────────────────────
export const fetchCanopyHeight = (lat, lon) =>
  client.post('/canopy-height', { lat, lon })

export const fetchTreeAnalysis = (height_m, dbh_cm = null) =>
  client.post('/tree-analysis', { height_m, ...(dbh_cm != null ? { dbh_cm } : {}) })

export const fetchOxygenForecast = (payload) =>
  client.post('/oxygen-forecast', payload)

// ── History ───────────────────────────────────────────────────────────────────
export const fetchHistory = () =>
  client.get('/history')
