import React, { useState, useCallback, useEffect } from 'react'
import { fetchTreeAnalysis, fetchOxygenForecast, fetchCanopyHeight } from '../api/client'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Legend,
} from 'recharts'
import { TreePine, Wind, AlertTriangle, Info, Satellite } from 'lucide-react'

const DEFAULTS = {
  height_m: 15, dbh_cm: '',
  area_ha: 500, trees_per_ha: 400, pop_height: 15,
  population: 100000, pop_growth: 0.012, loss_rate: 0.02, years: 20,
}

export default function CarbonOxygen({ healthData, selectedPos }) {
  const [vals, setVals] = useState(DEFAULTS)
  const [lossRateFromNdvi, setLossRateFromNdvi] = useState(false)

  // Satellite canopy height state
  const [heightLoading, setHeightLoading] = useState(false)
  const [heightSource, setHeightSource]   = useState('')
  const [heightError, setHeightError]     = useState('')

  // Tree analysis
  const [tree, setTree]       = useState(null)
  const [treeLoading, setTL]  = useState(false)
  const [treeError, setTE]    = useState('')

  // Forecast
  const [forecast, setForecast]   = useState(null)
  const [fcLoading, setFL]        = useState(false)
  const [fcError, setFE]          = useState('')

  // Pre-fill loss_rate when forest-health analysis completes for the selected point
  useEffect(() => {
    if (healthData && typeof healthData.annual_loss_rate === 'number') {
      setVals(v => ({ ...v, loss_rate: healthData.annual_loss_rate }))
      setLossRateFromNdvi(true)
    }
  }, [healthData])

  // Clear satellite height source badge when map selection changes
  useEffect(() => {
    setHeightSource('')
    setHeightError('')
  }, [selectedPos])

  const set = (k) => (e) => {
    if (k === 'loss_rate') setLossRateFromNdvi(false)
    setVals(v => ({ ...v, [k]: e.target.value }))
  }

  const handleSatelliteHeight = useCallback(async () => {
    if (!selectedPos) return
    setHeightError('')
    setHeightLoading(true)
    try {
      const { data } = await fetchCanopyHeight(selectedPos.lat, selectedPos.lng)
      setVals(v => ({ ...v, height_m: data.height_m, pop_height: data.height_m }))
      setHeightSource(data.source)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'API unreachable'
      setHeightError(typeof msg === 'string' ? msg : JSON.stringify(msg))
    } finally {
      setHeightLoading(false)
    }
  }, [selectedPos])

  const submitTree = useCallback(async (e) => {
    e.preventDefault()
    setTE(''); setTL(true); setTree(null)
    try {
      const payload = { height_m: parseFloat(vals.height_m) }
      if (vals.dbh_cm) payload.dbh_cm = parseFloat(vals.dbh_cm)
      const { data } = await fetchTreeAnalysis(payload.height_m, payload.dbh_cm || null)
      setTree(data)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'API unreachable'
      setTE(typeof msg === 'string' ? msg : JSON.stringify(msg))
    } finally { setTL(false) }
  }, [vals])

  const submitForecast = useCallback(async (e) => {
    e.preventDefault()
    setFE(''); setFL(true); setForecast(null)
    try {
      const { data } = await fetchOxygenForecast({
        area_ha:      parseFloat(vals.area_ha),
        trees_per_ha: parseFloat(vals.trees_per_ha),
        height_m:     parseFloat(vals.pop_height),
        population:   parseFloat(vals.population),
        pop_growth:   parseFloat(vals.pop_growth),
        loss_rate:    parseFloat(vals.loss_rate),
        years:        parseInt(vals.years, 10),
      })
      setForecast(data)
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'API unreachable'
      setFE(typeof msg === 'string' ? msg : JSON.stringify(msg))
    } finally { setFL(false) }
  }, [vals])

  const field = (key, label, unit, props = {}, badge = null) => (
    <div key={key}>
      <label className="flex items-center justify-between text-xs text-forest-400 mb-1">
        <span>
          {label} {unit && <span className="text-forest-600">({unit})</span>}
        </span>
        {badge && <span className="text-[11px] text-forest-300 bg-forest-800/80 px-1.5 py-0.5 rounded">{badge}</span>}
      </label>
      <input
        type="number" step="any" value={vals[key]} onChange={set(key)}
        className="w-full bg-forest-800 border border-forest-700 rounded-lg px-3 py-2 text-forest-100 text-sm focus:outline-none focus:ring-2 focus:ring-earth-500"
        {...props}
      />
    </div>
  )

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null
    return (
      <div className="bg-forest-800 border border-forest-600 rounded-lg p-2 text-xs text-forest-200 shadow-lg">
        <div className="font-semibold mb-1">Year {label}</div>
        {payload.map((p, i) => (
          <div key={i} style={{ color: p.color }}>
            {p.name}: {p.value.toLocaleString(undefined, { maximumFractionDigits: 1 })} t
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* ── Tree Analysis Form ── */}
      <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5">
        <div className="flex items-center gap-2 mb-4">
          <TreePine size={16} className="text-forest-400" />
          <h2 className="font-display text-forest-200 font-semibold">Tree Carbon & Oxygen</h2>
        </div>
        <form onSubmit={submitTree} className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <button
              type="button"
              onClick={handleSatelliteHeight}
              disabled={!selectedPos || heightLoading}
              className="inline-flex items-center gap-1.5 text-xs bg-earth-700/70 hover:bg-earth-600/80 disabled:opacity-40 text-earth-100 px-3 py-1.5 rounded-lg border border-earth-600/60 transition-colors"
            >
              <Satellite size={14} />
              {heightLoading ? 'Fetching canopy height…' : 'Use satellite height for selected point'}
            </button>
            {heightSource && (
              <span className="text-xs text-forest-400">
                Source: {heightSource === 'GEE' ? 'Google Earth Engine (ETH Canopy Height 2020)' : 'synthetic'}
              </span>
            )}
          </div>
          {heightError && <ErrorBox msg={heightError} />}
          <div className="grid grid-cols-2 gap-3">
            {field('height_m', 'Tree Height', 'm', { min: 0.1, max: 120, required: true })}
            {field('dbh_cm', 'DBH (optional)', 'cm', { min: 0 })}
          </div>
          <button type="submit" disabled={treeLoading}
            className="w-full bg-forest-600 hover:bg-forest-500 disabled:opacity-50 text-forest-50 font-semibold py-2.5 rounded-lg transition-colors text-sm">
            {treeLoading ? 'Calculating…' : 'Analyse Tree'}
          </button>
        </form>
        {treeError && <ErrorBox msg={treeError} />}

        {tree && (
          <div className="mt-4 space-y-3">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <Card label="Height" value={`${tree.height_m} m`} />
              <Card label="Estimated Age" value={`${tree.age_years} yr`} />
              <Card label="DBH" value={`${tree.dbh_cm} cm`} />
              <Card label="Biomass" value={`${tree.biomass_kg.toFixed(1)} kg`} />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <Card label="CO₂ Stored" value={`${tree.co2_stored_kg.toFixed(1)} kg`} accent="text-blue-400" />
              <Card label="O₂ Equivalent" value={`${tree.o2_equivalent_kg.toFixed(1)} kg`} accent="text-cyan-400" />
              <Card label="CO₂ Absorbed/yr" value={`${tree.co2_absorbed_kg_yr.toFixed(2)} kg`} accent="text-blue-300" />
              <Card label="O₂ Produced/yr" value={`${tree.o2_produced_kg_yr.toFixed(2)} kg`} accent="text-cyan-300" />
            </div>
          </div>
        )}
      </div>

      {/* ── O₂ Forecast Form ── */}
      <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5">
        <div className="flex items-center gap-2 mb-4">
          <Wind size={16} className="text-cyan-400" />
          <h2 className="font-display text-forest-200 font-semibold">O₂ Supply vs Demand Forecast</h2>
        </div>
        <form onSubmit={submitForecast} className="space-y-3">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {field('area_ha', 'Forest Area', 'ha', { min: 1, required: true })}
            {field('trees_per_ha', 'Trees/ha', '', { min: 1, required: true })}
            {field('pop_height', 'Avg Tree Height', 'm', { min: 0.1, max: 120, required: true })}
            {field('population', 'Population', '', { min: 1, required: true })}
            {field('pop_growth', 'Pop Growth Rate', '/yr', { min: 0, max: 0.2, step: 0.001 })}
            {field('loss_rate', 'Forest Loss Rate', '/yr', { min: 0, max: 1, step: 0.001 }, lossRateFromNdvi ? 'from NDVI trend' : null)}
          </div>
          <div className="grid grid-cols-2 gap-3">
            {field('years', 'Forecast Years', '', { min: 1, max: 100 })}
            <div className="flex items-end">
              <button type="submit" disabled={fcLoading}
                className="w-full bg-cyan-700 hover:bg-cyan-600 disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">
                {fcLoading ? 'Forecasting…' : 'Run Forecast'}
              </button>
            </div>
          </div>
        </form>
        {fcError && <ErrorBox msg={fcError} />}
      </div>

      {/* ── Forecast Results ── */}
      {forecast && (
        <div className="bg-forest-900/60 border border-forest-800 rounded-2xl p-5 space-y-4">
          <h2 className="font-display text-forest-200 font-semibold text-sm">
            O₂ Supply vs Demand ({forecast.series[0]?.year}–{forecast.series.at(-1)?.year})
          </h2>

          {forecast.deficit_year && (
            <div className="flex items-start gap-2 bg-red-900/40 border border-red-700 rounded-lg p-3 text-sm text-red-300">
              <AlertTriangle size={16} className="mt-0.5 shrink-0" />
              <span>
                <strong>O₂ shortage begins in {forecast.deficit_year}</strong> — demand exceeds forest supply.
                Plant more trees or reduce deforestation rate.
              </span>
            </div>
          )}

          {!forecast.deficit_year && (
            <div className="flex items-start gap-2 bg-green-900/40 border border-green-700 rounded-lg p-3 text-sm text-green-300">
              <TreePine size={16} className="mt-0.5 shrink-0" />
              <span>O₂ supply exceeds demand throughout the forecast period. The forest is sufficient.</span>
            </div>
          )}

          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={forecast.series} margin={{ top: 5, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e3a21" />
              <XAxis dataKey="year" tick={{ fill: '#6b8f6e', fontSize: 11 }} />
              <YAxis tick={{ fill: '#6b8f6e', fontSize: 11 }} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ fontSize: 11, color: '#6b8f6e' }} />
              {forecast.deficit_year && (
                <ReferenceLine
                  x={forecast.deficit_year}
                  stroke="#ef4444"
                  strokeDasharray="4 4"
                  label={{ value: 'Shortage', fill: '#ef4444', fontSize: 10, position: 'top' }}
                />
              )}
              <Line type="monotone" dataKey="o2_supply_t" name="O₂ Supply" stroke="#22d3ee" strokeWidth={2.5}
                dot={{ r: 3, fill: '#22d3ee' }} />
              <Line type="monotone" dataKey="o2_demand_t" name="O₂ Demand" stroke="#f97316" strokeWidth={2.5}
                dot={{ r: 3, fill: '#f97316' }} />
            </LineChart>
          </ResponsiveContainer>

          <div className="flex items-start gap-2 text-xs text-forest-600">
            <Info size={12} className="mt-0.5 shrink-0" />
            <span>{forecast.note}</span>
          </div>
        </div>
      )}
    </div>
  )
}

function Card({ label, value, accent = 'text-forest-200' }) {
  return (
    <div className="bg-forest-800/50 rounded-xl p-3">
      <div className="text-xs text-forest-500 mb-1">{label}</div>
      <div className={`text-sm font-semibold ${accent}`}>{value}</div>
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
