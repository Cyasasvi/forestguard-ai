import React, { useState } from 'react'

const DEFAULTS = { temp: 32, humidity: 45, wind: 25, rain: 20, slope: 10 }

export default function WeatherForm({ onSubmit, loading, disabled }) {
  const [vals, setVals] = useState(DEFAULTS)

  const field = (key, label, unit, min, max) => (
    <div key={key}>
      <label className="block text-xs text-forest-400 mb-1">
        {label} <span className="text-forest-600">({unit})</span>
      </label>
      <input
        type="number" min={min} max={max} step="any"
        value={vals[key]}
        onChange={e => setVals(v => ({ ...v, [key]: parseFloat(e.target.value) || 0 }))}
        className="w-full bg-forest-800 border border-forest-700 rounded-lg px-3 py-2 text-forest-100 text-sm focus:outline-none focus:ring-2 focus:ring-earth-500"
        disabled={disabled}
      />
    </div>
  )

  return (
    <form
      onSubmit={e => { e.preventDefault(); onSubmit(vals) }}
      className="space-y-3"
    >
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
        {field('temp',     'Temperature', '°C',    -50, 70)}
        {field('humidity', 'Humidity',    '%',      0, 100)}
        {field('wind',     'Wind Speed',  'km/h',   0, 200)}
        {field('rain',     'Rainfall',    'mm/mo',  0, 1000)}
        {field('slope',    'Slope',       '°',      0, 90)}
      </div>
      <button
        type="submit"
        disabled={disabled || loading}
        className="mt-1 w-full bg-earth-600 hover:bg-earth-500 disabled:opacity-50 text-earth-50 font-semibold py-2.5 rounded-lg transition-colors text-sm"
      >
        {loading ? 'Calculating…' : disabled ? 'Select a location first' : 'Predict Fire Risk'}
      </button>
    </form>
  )
}
