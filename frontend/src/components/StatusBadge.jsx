import React from 'react'

const STATUS_CONFIG = {
  Healthy:  { bg: 'bg-green-900/40',  border: 'border-green-700',  text: 'text-green-400',  dot: 'bg-green-500',  icon: '🌿' },
  Moderate: { bg: 'bg-yellow-900/40', border: 'border-yellow-700', text: 'text-yellow-400', dot: 'bg-yellow-500', icon: '🍂' },
  Stressed: { bg: 'bg-red-900/40',    border: 'border-red-700',    text: 'text-red-400',    dot: 'bg-red-500',    icon: '🔴' },
}

export default function StatusBadge({ status, ndvi }) {
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG['Moderate']
  return (
    <div className={`flex items-center gap-3 border rounded-xl p-4 ${cfg.bg} ${cfg.border}`}>
      <span className="text-2xl">{cfg.icon}</span>
      <div>
        <div className="text-xs text-forest-400 mb-0.5">Forest Status</div>
        <div className={`text-xl font-display font-bold ${cfg.text}`}>{status}</div>
        <div className="text-xs text-forest-500 mt-0.5">
          NDVI {ndvi?.toFixed(3)} · {status === 'Healthy' ? 'Dense canopy cover' : status === 'Moderate' ? 'Sparse / degraded canopy' : 'Severe degradation'}
        </div>
      </div>
      <div className={`ml-auto w-3 h-3 rounded-full animate-pulse ${cfg.dot}`} />
    </div>
  )
}
