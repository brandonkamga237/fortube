import { useState, useEffect, useCallback } from 'react'
import { motion } from 'framer-motion'
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'
import { format, parseISO } from 'date-fns'

interface Props {
  adminKey: string
  onLogout: () => void
}

type Section = 'overview' | 'activity' | 'countries'

interface Overview {
  totalDownloads: number
  successRate: number
  downloadsToday: number
  uniqueIpsToday: number
  statusBreakdown: Record<string, number>
}

interface DailyPoint { date: string; count: number }
interface CountryRow { country: string; count: number }
interface RecentRow {
  taskId: string
  videoUrl: string
  country: string
  city: string
  status: string
  createdAt: string
}

const STATUS_COLORS: Record<string, string> = {
  success: '#22c55e',
  failed: '#ef4444',
  cancelled: '#71717a',
  pending: '#FF6B35',
}

function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="bg-[#111]/60 border border-white/[0.05] rounded-2xl p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-widest mb-2">{label}</p>
      <p className="text-2xl font-bold text-white tabular-nums">{value}</p>
      {sub && <p className="text-xs text-zinc-600 mt-1">{sub}</p>}
    </div>
  )
}

const NAV: { id: Section; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'activity', label: 'Activity' },
  { id: 'countries', label: 'Countries' },
]

export function Dashboard({ adminKey, onLogout }: Props) {
  const [section, setSection] = useState<Section>('overview')
  const [overview, setOverview] = useState<Overview | null>(null)
  const [daily, setDaily] = useState<DailyPoint[]>([])
  const [countries, setCountries] = useState<CountryRow[]>([])
  const [recent, setRecent] = useState<RecentRow[]>([])
  const [loading, setLoading] = useState(true)

  const headers = { 'X-Admin-Key': adminKey }

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [ovRes, dayRes, cntRes, recRes] = await Promise.all([
        fetch('/api/admin/overview', { headers }),
        fetch('/api/admin/daily?days=14', { headers }),
        fetch('/api/admin/countries', { headers }),
        fetch('/api/admin/recent', { headers }),
      ])
      setOverview(await ovRes.json())
      setDaily(await dayRes.json())
      setCountries(await cntRes.json())
      setRecent(await recRes.json())
    } catch {}
    setLoading(false)
  }, [adminKey])

  useEffect(() => { load() }, [load])

  const pieData = overview
    ? Object.entries(overview.statusBreakdown).map(([name, value]) => ({ name, value }))
    : []

  return (
    <div className="min-h-screen bg-[#080808] text-white flex">
      {/* Sidebar */}
      <aside className="w-56 shrink-0 border-r border-white/[0.05] flex flex-col">
        {/* Brand */}
        <div className="h-14 flex items-center gap-2.5 px-5 border-b border-white/[0.05]">
          <svg width="22" height="22" viewBox="0 0 28 28" fill="none">
            <rect width="28" height="28" rx="7" fill="#FF4500" />
            <path d="M11 9.5L19 14L11 18.5V9.5Z" fill="white" />
          </svg>
          <span className="text-sm font-semibold tracking-tight">
            For<span className="text-[#FF4500]">Tube</span>
          </span>
          <span className="ml-auto text-[10px] text-zinc-600 border border-white/[0.08] rounded px-1.5 py-0.5 tracking-widest">
            ADMIN
          </span>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 space-y-0.5">
          {NAV.map(({ id, label }) => (
            <button
              key={id}
              onClick={() => setSection(id)}
              className={[
                'w-full text-left px-3 py-2.5 rounded-xl text-sm font-medium transition-all',
                section === id
                  ? 'bg-white/[0.06] text-white'
                  : 'text-zinc-500 hover:text-zinc-300 hover:bg-white/[0.03]',
              ].join(' ')}
            >
              {label}
            </button>
          ))}
        </nav>

        {/* Logout */}
        <div className="px-3 py-4 border-t border-white/[0.05]">
          <button
            onClick={onLogout}
            className="w-full text-left px-3 py-2.5 rounded-xl text-sm text-zinc-600 hover:text-zinc-400 transition-colors"
          >
            Sign out
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        {/* Top bar */}
        <div className="h-14 border-b border-white/[0.05] flex items-center justify-between px-8">
          <h1 className="text-sm font-medium text-white capitalize">{section}</h1>
          <button
            onClick={load}
            className="text-xs text-zinc-500 hover:text-zinc-300 transition-colors"
          >
            Refresh
          </button>
        </div>

        <div className="p-8">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="w-6 h-6 border-2 border-[#FF4500] border-t-transparent rounded-full animate-spin" />
            </div>
          ) : (
            <motion.div
              key={section}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25 }}
            >
              {/* Overview */}
              {section === 'overview' && overview && (
                <div className="space-y-8">
                  {/* KPI cards */}
                  <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
                    <StatCard label="Total Downloads" value={overview.totalDownloads.toLocaleString()} />
                    <StatCard label="Success Rate" value={`${overview.successRate}%`} />
                    <StatCard label="Downloads Today" value={overview.downloadsToday.toLocaleString()} />
                    <StatCard label="Unique Visitors Today" value={overview.uniqueIpsToday.toLocaleString()} />
                  </div>

                  {/* Area chart + Pie side by side */}
                  <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                    {/* Downloads per day */}
                    <div className="xl:col-span-2 bg-[#111]/60 border border-white/[0.05] rounded-2xl p-6">
                      <h2 className="text-xs uppercase tracking-widest text-zinc-500 mb-6">
                        Downloads — Last 14 Days
                      </h2>
                      {daily.length > 0 ? (
                        <ResponsiveContainer width="100%" height={200}>
                          <AreaChart data={daily} margin={{ top: 0, right: 0, left: -24, bottom: 0 }}>
                            <defs>
                              <linearGradient id="grad" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="0%" stopColor="#FF4500" stopOpacity={0.25} />
                                <stop offset="100%" stopColor="#FF4500" stopOpacity={0} />
                              </linearGradient>
                            </defs>
                            <XAxis
                              dataKey="date"
                              tick={{ fontSize: 11, fill: '#52525b' }}
                              tickFormatter={(v) => {
                                try { return format(parseISO(v), 'MMM d') } catch { return v }
                              }}
                              axisLine={false}
                              tickLine={false}
                            />
                            <YAxis
                              tick={{ fontSize: 11, fill: '#52525b' }}
                              axisLine={false}
                              tickLine={false}
                              allowDecimals={false}
                            />
                            <Tooltip
                              contentStyle={{
                                background: '#111',
                                border: '1px solid rgba(255,255,255,0.08)',
                                borderRadius: 12,
                                fontSize: 12,
                                color: '#fff',
                              }}
                              labelFormatter={(v) => {
                                try { return format(parseISO(v as string), 'MMMM d, yyyy') } catch { return v }
                              }}
                              formatter={(v: number) => [v, 'Downloads']}
                              cursor={{ stroke: 'rgba(255,255,255,0.08)' }}
                            />
                            <Area
                              type="monotone"
                              dataKey="count"
                              stroke="#FF4500"
                              strokeWidth={2}
                              fill="url(#grad)"
                              dot={false}
                              activeDot={{ r: 4, fill: '#FF4500' }}
                            />
                          </AreaChart>
                        </ResponsiveContainer>
                      ) : (
                        <div className="h-[200px] flex items-center justify-center text-zinc-600 text-sm">
                          No data yet
                        </div>
                      )}
                    </div>

                    {/* Status breakdown pie */}
                    <div className="bg-[#111]/60 border border-white/[0.05] rounded-2xl p-6">
                      <h2 className="text-xs uppercase tracking-widest text-zinc-500 mb-6">
                        Status Breakdown
                      </h2>
                      {pieData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={200}>
                          <PieChart>
                            <Pie
                              data={pieData}
                              cx="50%"
                              cy="50%"
                              innerRadius={50}
                              outerRadius={75}
                              paddingAngle={3}
                              dataKey="value"
                            >
                              {pieData.map((entry) => (
                                <Cell
                                  key={entry.name}
                                  fill={STATUS_COLORS[entry.name] ?? '#52525b'}
                                />
                              ))}
                            </Pie>
                            <Tooltip
                              contentStyle={{
                                background: '#111',
                                border: '1px solid rgba(255,255,255,0.08)',
                                borderRadius: 12,
                                fontSize: 12,
                                color: '#fff',
                              }}
                              formatter={(v: number, name: string) => [v, name]}
                            />
                            <Legend
                              iconType="circle"
                              iconSize={8}
                              wrapperStyle={{ fontSize: 11, color: '#71717a' }}
                            />
                          </PieChart>
                        </ResponsiveContainer>
                      ) : (
                        <div className="h-[200px] flex items-center justify-center text-zinc-600 text-sm">
                          No data yet
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* Activity */}
              {section === 'activity' && (
                <div className="space-y-6">
                  <div className="bg-[#111]/60 border border-white/[0.05] rounded-2xl overflow-hidden">
                    <div className="px-6 py-4 border-b border-white/[0.05]">
                      <h2 className="text-xs uppercase tracking-widest text-zinc-500">Recent Downloads</h2>
                    </div>
                    {recent.length === 0 ? (
                      <div className="p-8 text-center text-zinc-600 text-sm">No activity yet</div>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="text-xs text-zinc-600 uppercase tracking-widest border-b border-white/[0.04]">
                              <th className="text-left px-6 py-3 font-medium">Time</th>
                              <th className="text-left px-6 py-3 font-medium">Video URL</th>
                              <th className="text-left px-6 py-3 font-medium">Location</th>
                              <th className="text-left px-6 py-3 font-medium">Status</th>
                            </tr>
                          </thead>
                          <tbody>
                            {recent.map((row) => (
                              <tr
                                key={row.taskId}
                                className="border-b border-white/[0.03] hover:bg-white/[0.02] transition-colors"
                              >
                                <td className="px-6 py-3.5 text-zinc-500 tabular-nums whitespace-nowrap text-xs">
                                  {row.createdAt
                                    ? (() => {
                                        try { return format(new Date(row.createdAt), 'MMM d, HH:mm') }
                                        catch { return row.createdAt }
                                      })()
                                    : '—'}
                                </td>
                                <td className="px-6 py-3.5 text-zinc-400 max-w-[240px] truncate text-xs font-mono">
                                  {row.videoUrl || '—'}
                                </td>
                                <td className="px-6 py-3.5 text-zinc-400 text-xs">
                                  {row.city && row.city !== 'Unknown' ? `${row.city}, ` : ''}{row.country}
                                </td>
                                <td className="px-6 py-3.5">
                                  <span
                                    className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium"
                                    style={{
                                      color: STATUS_COLORS[row.status] ?? '#71717a',
                                      background: `${STATUS_COLORS[row.status] ?? '#71717a'}18`,
                                    }}
                                  >
                                    {row.status}
                                  </span>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Countries */}
              {section === 'countries' && (
                <div className="space-y-6">
                  <div className="bg-[#111]/60 border border-white/[0.05] rounded-2xl overflow-hidden">
                    <div className="px-6 py-4 border-b border-white/[0.05]">
                      <h2 className="text-xs uppercase tracking-widest text-zinc-500">Downloads by Country</h2>
                    </div>
                    {countries.length === 0 ? (
                      <div className="p-8 text-center text-zinc-600 text-sm">No country data yet</div>
                    ) : (
                      <div className="p-6 space-y-3">
                        {(() => {
                          const max = countries[0]?.count || 1
                          return countries.map((row, i) => (
                            <div key={row.country} className="flex items-center gap-4">
                              <span className="w-5 text-xs text-zinc-600 tabular-nums text-right shrink-0">
                                {i + 1}
                              </span>
                              <span className="w-36 text-sm text-zinc-300 truncate shrink-0">
                                {row.country}
                              </span>
                              <div className="flex-1 h-1.5 bg-white/[0.05] rounded-full overflow-hidden">
                                <div
                                  className="h-full rounded-full bg-gradient-to-r from-[#FF4500] to-[#FF6B35]"
                                  style={{ width: `${(row.count / max) * 100}%` }}
                                />
                              </div>
                              <span className="w-10 text-xs text-zinc-500 tabular-nums text-right shrink-0">
                                {row.count}
                              </span>
                            </div>
                          ))
                        })()}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </div>
      </main>
    </div>
  )
}
