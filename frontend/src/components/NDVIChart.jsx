import React from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts'

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-forest-800 border border-forest-600 rounded-lg p-2 text-xs text-forest-200 shadow-lg">
      <div className="font-semibold mb-1">{label}</div>
      <div>NDVI: <span className="text-forest-300">{payload[0].value.toFixed(4)}</span></div>
    </div>
  )
}

export default function NDVIChart({ data }) {
  if (!data?.length) return null

  const chartData = data.map(d => ({ year: String(d.year), ndvi: d.ndvi }))

  return (
    <ResponsiveContainer width="100%" height={180}>
      <LineChart data={chartData} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1e3a21" />
        <XAxis
          dataKey="year"
          tick={{ fill: '#6b8f6e', fontSize: 11 }}
          axisLine={{ stroke: '#2d5a30' }}
        />
        <YAxis
          domain={[0, 1]}
          tick={{ fill: '#6b8f6e', fontSize: 11 }}
          axisLine={{ stroke: '#2d5a30' }}
        />
        <Tooltip content={<CustomTooltip />} />
        <ReferenceLine y={0.55} stroke="#4ca64f" strokeDasharray="4 4" label={{ value: 'Healthy', fill: '#4ca64f', fontSize: 10 }} />
        <ReferenceLine y={0.35} stroke="#d8a04a" strokeDasharray="4 4" label={{ value: 'Stressed', fill: '#d8a04a', fontSize: 10 }} />
        <Line
          type="monotone"
          dataKey="ndvi"
          stroke="#4ca64f"
          strokeWidth={2.5}
          dot={{ r: 4, fill: '#4ca64f', stroke: '#1e6b22', strokeWidth: 2 }}
          activeDot={{ r: 6, fill: '#7ec480' }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
