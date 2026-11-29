import React, { useState, useCallback } from 'react'
import { useAuth } from '../components/AuthContext'
import { fetchForestHealth, fetchFireRisk } from '../api/client'
import ForestMap from '../components/ForestMap'
import NDVIChart from '../components/NDVIChart'
import WeatherForm from '../components/WeatherForm'
import StatusBadge from '../components/StatusBadge'
import CarbonOxygen from '../components/CarbonOxygen'
import { TreePine, LogOut, Flame, Leaf, AlertTriangle, Info } from 'lucide-react'

export default function Dashboard() {
  const { user, logout } = useAuth()

  // Map selection
  const [selectedPos, setSelectedPos] = useState(null)   // { lat, lng }

  // Forest health state
  const [healthData, setHealthData]   = useState(null)
  const [healthLoading, setHL]        = useState(false)
  const [healthError, setHE]          = useState('')

  // Fire risk state
  const [riskData, setRiskData]       = useState(null)
  const [riskLoading, setRL]          = useState(false)
  const [riskError, setRE]            = useState('')

  // ── Handle map click ───────────────────────────────────────────────────────
  const handleMapClick = useCallback(async (pos) => {
    setSelectedPos(pos)
    setHE('')
    setHL(true)
    setHealthData(null)
    setRiskData(null)
    try {
      const { data } = await fetchForestHealth(pos.lat, pos.lng)
      setHealthData(data)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'API unreachable'
      setHE(typeof msg === 'string' ? msg : JSON.stringify(msg))
    } finally {
      setHL(false)
    }
  }, [])

  // ── Handle weather form submit ─────────────────────────────────────────────
  const handleWeatherSubmit = useCallback(async (weather) => {
    if (!selectedPos) return
    setRE('')
    setRL(true)
    try {
      const payload = { lat: selectedPos.lat, lon: selectedPos.lng, ...weather }
      const { data } = await fetchFireRisk(payload)
      setRiskData(data)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'API unreachable'
      setRE(typeof msg === 'string' ? msg : JSON.stringify(msg))
    } finally {
      setRL(false)
    }
  }, [selectedPos])

  const riskColour = {
    Low:    'text-green-400  bg-green-900/40  border-green-700',
    Medium: 'text-yellow-400 bg-yellow-900/40 border-yellow-700',
    High:   'text-red-400    bg-red-900/40    border-red-700',
  }

  return (
    <div className="min-h-screen bg-forest-950 flex flex-col">
      {/* ── Navbar ── */}
      <nav className="bg-forest-900/80 border-b border-forest-800 px-4 md:px-8 py-3 flex items-center justify-between backdrop-blur sticky top-0 z-50">
        <div className="flex items-center gap-2">
          <TreePine className="text-forest-400" size={24} />
          <span className="font-display text-lg font-semibold text-forest-100">ForestGuard AI</span>
        </div>
        <div className="flex items-center gap-4 text-sm">
          <span className="text-forest-400 hidden sm:block">{user?.email}</span>
          <button onClick={logout} className="flex items-center gap-1 text-forest-400 hover:text-forest-200">
            <LogOut size={16} /> <span className="hidden sm:block">Logout</span>
          </button>
        </div>
      </nav>

      <div className="flex-1 p-4 md:p-6 max-w-7xl mx-auto w-full grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* ── Left Column: Map + Weather + Carbon & Oxygen ── */}
        <div className="xl:col-span-2 space-y-5">
          {/* Map */}
          <div className="bg-forest-900/60 border border-forest-800 rounded-2xl overflow-hidden">
            <div className="px-4 pt-4 pb-2 flex items-center gap-2">
              <Leaf size={16} className="text-forest-400" />
              <h2 className="font-display text-forest-200 font-semibold">Select Location</h2>
              <span className="text-xs text-forest-500 ml-auto">Click anywhere on the map</span>
            </div>
            <div className="h-72 md:h-96">
              <ForestMap onLocationSelect={handleMapClick} selectedPos={selectedPos} />
            </div>
            {selectedPos && (
              <div className="px-4 py-2 text-xs text-forest-400 border-t border-forest-800">
                📍 {selectedPos.lat.toFixed(5)}, {selectedPos.lng.toFixed(5)}
              </div>
            )}
          </div>

          {/* Weather Form */}
          <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-4">
              <Flame size={16} className="text-earth-400" />
              <h2 className="font-display text-forest-200 font-semibold">Fire Risk Inputs</h2>
            </div>
            <WeatherForm
              onSubmit={handleWeatherSubmit}
              loading={riskLoading}
              disabled={!selectedPos}
            />
            {riskError && <ErrorBox msg={riskError} />}
          </div>

          {/* Carbon & Oxygen Section */}
          <CarbonOxygen healthData={healthData} selectedPos={selectedPos} />
        </div>

        {/* ── Right Column: Results ── */}
        <div className="space-y-5">
          {/* Forest Health */}
          <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5">
            <h2 className="font-display text-forest-200 font-semibold mb-4 flex items-center gap-2">
              <Leaf size={16} className="text-forest-400" /> Forest Health
            </h2>

            {healthLoading && <Skeleton />}
            {healthError   && <ErrorBox msg={healthError} />}
            {!healthLoading && !healthData && !healthError && (
              <p className="text-sm text-forest-500 text-center py-6">Click the map to analyse a location.</p>
            )}

            {healthData && (
              <div className="space-y-4">
                <StatusBadge status={healthData.status} ndvi={healthData.latest_ndvi} />

                <div className="grid grid-cols-2 gap-3 text-sm">
                  <MetricCard label="Latest NDVI" value={healthData.latest_ndvi.toFixed(3)} />
                  <MetricCard label="Change (2018→)" value={
                    (healthData.ndvi_change_2018 >= 0 ? '+' : '') + healthData.ndvi_change_2018.toFixed(3)
                  } accent={healthData.ndvi_change_2018 < 0 ? 'text-red-400' : 'text-green-400'} />
                </div>

                {healthData.deforestation_alert && (
                  <div className="flex items-start gap-2 bg-orange-900/40 border border-orange-700 rounded-lg p-3 text-sm text-orange-300">
                    <AlertTriangle size={16} className="mt-0.5 shrink-0" />
                    <span>Deforestation alert – significant NDVI decline detected.</span>
                  </div>
                )}

                <div className="text-xs text-forest-600 flex items-center gap-1">
                  <Info size={12} />
                  Source: {healthData.source === 'GEE' ? 'Google Earth Engine (live)' : 'Synthetic demo data'}
                </div>
              </div>
            )}
          </div>

          {/* NDVI Chart */}
          {healthData && (
            <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5">
              <h2 className="font-display text-forest-200 font-semibold mb-3 text-sm">NDVI Trend 2018–2026</h2>
              <NDVIChart data={healthData.ndvi_series} />
            </div>
          )}

          {/* Fire Risk */}
          <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5">
            <h2 className="font-display text-forest-200 font-semibold mb-4 flex items-center gap-2">
              <Flame size={16} className="text-earth-400" /> Fire Risk Assessment
            </h2>

            {riskLoading && <Skeleton />}
            {riskError   && <ErrorBox msg={riskError} />}
            {!riskLoading && !riskData && !riskError && (
              <p className="text-sm text-forest-500 text-center py-4">Fill weather inputs above to predict fire risk.</p>
            )}

            {riskData && (
              <div className="space-y-4">
                {/* Risk badge */}
                <div className={`flex items-center justify-between border rounded-xl p-4 ${riskColour[riskData.level]}`}>
                  <div>
                    <div className="text-xs opacity-70 mb-0.5">Risk Level</div>
                    <div className="text-2xl font-display font-bold">{riskData.level}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs opacity-70 mb-0.5">Probability</div>
                    <div className="text-2xl font-bold">{(riskData.risk_probability * 100).toFixed(1)}%</div>
                  </div>
                </div>

                {/* Probability bar */}
                <div className="bg-forest-800 rounded-full h-2.5">
                  <div
                    className={`h-2.5 rounded-full transition-all ${
                      riskData.level === 'High' ? 'bg-red-500' :
                      riskData.level === 'Medium' ? 'bg-yellow-500' : 'bg-green-500'
                    }`}
                    style={{ width: `${riskData.risk_probability * 100}%` }}
                  />
                </div>

                {/* Recommendations */}
                <div>
                  <div className="text-xs text-forest-500 mb-2 uppercase tracking-wider">Conservation Recommendations</div>
                  <ul className="space-y-1.5">
                    {riskData.recommendations.map((r, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-forest-300">
                        <span className="text-forest-500 mt-0.5">▸</span>
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="text-xs text-forest-600">Model: {riskData.model_used}</div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function MetricCard({ label, value, accent = 'text-forest-200' }) {
  return (
    <div className="bg-forest-800/50 rounded-xl p-3">
      <div className="text-xs text-forest-500 mb-1">{label}</div>
      <div className={`text-lg font-semibold ${accent}`}>{value}</div>
    </div>
  )
}

function Skeleton() {
  return (
    <div className="space-y-3 animate-pulse">
      {[1,2,3].map(i => (
        <div key={i} className="bg-forest-800 rounded-lg h-10" />
      ))}
    </div>
  )
}

function ErrorBox({ msg }) {
  return (
    <div className="flex items-start gap-2 bg-red-900/40 border border-red-700 rounded-lg p-3 text-sm text-red-300 mt-2">
      <AlertTriangle size={16} className="mt-0.5 shrink-0" />
      <span>{msg}</span>
    </div>
  )
}
