import { useState, useEffect } from 'react'
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceArea,
  LabelList,
} from 'recharts'
import './App.css'

const API_URL = 'http://127.0.0.1:8000'
const CITIES = ['Lahore', 'Islamabad', 'Rawalpindi', 'Sialkot', 'Karachi']

// Approximate city centres, used only for the Open-Meteo requests
const CITY_COORDS = {
  Lahore: [31.5204, 74.3587],
  Islamabad: [33.6844, 73.0479],
  Rawalpindi: [33.5651, 73.0169],
  Sialkot: [32.4945, 74.5229],
  Karachi: [24.8607, 67.0011],
}

const MODEL_NAMES = {
  linear: 'Linear Regression',
  forest: 'Random Forest',
  boosting: 'Gradient Boosting',
}

// Rows of the "Current air quality" panel. `key` = field name in the API response.
const POLLUTANTS = [
  { label: 'PM2.5', key: 'current_pm2_5', icon: 'pm25', color: '#1c7bd0' },
  { label: 'PM10', key: 'current_pm10', icon: 'pm10', color: '#5b6fd6' },
  { label: 'CO', key: 'current_carbon_monoxide', icon: 'cloud', color: '#14a3a8' },
  { label: 'NO₂', key: 'current_nitrogen_dioxide', icon: 'lungs', color: '#2e9e6b' },
  { label: 'SO₂', key: 'current_sulphur_dioxide', icon: 'flask', color: '#e0922b' },
  { label: 'O₃', key: 'current_ozone', icon: 'wind', color: '#8e44ad' },
]

// Bars of the "Pollutant levels" chart. `field` = Open-Meteo hourly variable.
const POLLUTANT_BARS = [
  { name: 'PM2.5', field: 'pm2_5', color: '#1c7bd0' },
  { name: 'PM10', field: 'pm10', color: '#5b6fd6' },
  { name: 'CO', field: 'carbon_monoxide', color: '#14a3a8' },
  { name: 'NO₂', field: 'nitrogen_dioxide', color: '#2e9e6b' },
  { name: 'SO₂', field: 'sulphur_dioxide', color: '#e0922b' },
  { name: 'O₃', field: 'ozone', color: '#8e44ad' },
]

/* ---------- Air quality helpers ---------- */

// PM2.5 categories (µg/m³), US EPA 2024 breakpoints. `range` is the matching AQI range.
// Descriptive labels only, not an official AQI or health warning.
const CATEGORIES = [
  { max: 9.0, label: 'Good', range: '0–50', color: '#2e9e6b' },
  { max: 35.4, label: 'Moderate', range: '51–100', color: '#e0b323' },
  { max: 55.4, label: 'Unhealthy for Sensitive Groups', range: '101–150', color: '#f08a24' },
  { max: 125.4, label: 'Unhealthy', range: '151–200', color: '#e5483f' },
  { max: 225.4, label: 'Very Unhealthy', range: '201–300', color: '#8e44ad' },
  { max: Infinity, label: 'Hazardous', range: '301–500', color: '#7b1e3a' },
]

function getPm25Category(value) {
  return CATEGORIES.find((c) => value <= c.max)
}

// [PM2.5 low, PM2.5 high, AQI low, AQI high]
const AQI_BANDS = [
  [0.0, 9.0, 0, 50],
  [9.1, 35.4, 51, 100],
  [35.5, 55.4, 101, 150],
  [55.5, 125.4, 151, 200],
  [125.5, 225.4, 201, 300],
  [225.5, 325.4, 301, 500],
]

// Estimated AQI from a PM2.5 value (linear interpolation inside a band)
function pm25ToAqi(value) {
  const c = Math.floor(Math.max(0, value) * 10) / 10
  if (c > 325.4) return 500
  const [cLo, cHi, iLo, iHi] = AQI_BANDS.find(([, hi]) => c <= hi)
  return Math.round(((iHi - iLo) / (cHi - cLo)) * (c - cLo) + iLo)
}

// "2026-12-13T09:00:00" -> "13 Dec 2026, 09:00"
function formatTime(timestamp, addHours = 0) {
  const date = new Date(timestamp)
  date.setHours(date.getHours() + addHours)
  return date.toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

// Current hour in Pakistan time, e.g. "2026-12-13T09"
function pakistanNowHour() {
  return new Date()
    .toLocaleString('sv-SE', { timeZone: 'Asia/Karachi' })
    .replace(' ', 'T')
    .slice(0, 13)
}

/* ---------- API helpers ---------- */

function friendlyError(err) {
  if (err instanceof TypeError) {
    return 'Could not reach the server. Check that the backend is running on 127.0.0.1:8000.'
  }
  return err.message
}

async function requestPrediction(city, signal) {
  const response = await fetch(`${API_URL}/predict-by-city`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ city }),
    signal,
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Prediction failed')
  }
  return data
}

// Last 24 hourly PM2.5 readings from Open-Meteo (real data, not invented)
async function requestHistory(city, signal) {
  const [lat, lon] = CITY_COORDS[city]
  const url =
    'https://air-quality-api.open-meteo.com/v1/air-quality' +
    `?latitude=${lat}&longitude=${lon}&hourly=pm2_5` +
    '&past_days=1&forecast_days=1&timezone=Asia%2FKarachi'
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error('Could not load the 24-hour history')
  const data = await response.json()

  const nowHour = pakistanNowHour()

  const points = data.hourly.time
    .map((t, i) => ({ time: t, pm25: data.hourly.pm2_5[i] }))
    .filter((p) => p.pm25 !== null && p.time.slice(0, 13) <= nowHour)
    .slice(-24)
    .map((p) => ({ label: p.time.slice(11, 16), pm25: p.pm25 }))

  if (points.length === 0) throw new Error('No history available for this city')
  return points
}

// The other pollutants for the same hour as the prediction (real Open-Meteo data)
async function requestPollutants(city, timestamp, signal) {
  const [lat, lon] = CITY_COORDS[city]
  const url =
    'https://air-quality-api.open-meteo.com/v1/air-quality' +
    `?latitude=${lat}&longitude=${lon}` +
    '&hourly=carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone' +
    '&past_days=1&forecast_days=1&timezone=Asia%2FKarachi'
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error('Could not load pollutant readings')
  const data = await response.json()

  const i = data.hourly.time.findIndex((t) => t.slice(0, 13) === timestamp.slice(0, 13))
  if (i === -1) throw new Error('No matching hour')
  return {
    current_carbon_monoxide: data.hourly.carbon_monoxide[i],
    current_nitrogen_dioxide: data.hourly.nitrogen_dioxide[i],
    current_sulphur_dioxide: data.hourly.sulphur_dioxide[i],
    current_ozone: data.hourly.ozone[i],
  }
}

// Latest reading of every pollutant for one city (real Open-Meteo data)
async function requestCityPollutants(city, signal) {
  const [lat, lon] = CITY_COORDS[city]
  const fields = POLLUTANT_BARS.map((p) => p.field).join(',')
  const url =
    'https://air-quality-api.open-meteo.com/v1/air-quality' +
    `?latitude=${lat}&longitude=${lon}&hourly=${fields}` +
    '&past_days=1&forecast_days=1&timezone=Asia%2FKarachi'
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error('Could not load pollutant levels')
  const data = await response.json()

  const nowHour = pakistanNowHour()
  const i = data.hourly.time.findIndex((t) => t.slice(0, 13) === nowHour)
  if (i === -1) throw new Error('No reading for the current hour')

  return POLLUTANT_BARS.map((p) => ({
    name: p.name,
    color: p.color,
    value: data.hourly[p.field][i],
  })).filter((r) => r.value !== null && r.value > 0)
}

// Test-set actual vs predicted values, served by the backend
async function requestTestPredictions(signal) {
  const response = await fetch(`${API_URL}/test-predictions`, { signal })
  if (!response.ok) {
    throw new Error(
      'Test-set predictions are not available yet. Add the /test-predictions endpoint to the backend.'
    )
  }
  return response.json()
}

/* ---------- Small components ---------- */

const ICONS = {
  pm25: (
    <>
      <circle cx="12" cy="12" r="3" />
      <circle cx="5" cy="8" r="1" />
      <circle cx="19" cy="8" r="1" />
      <circle cx="6" cy="18" r="1" />
      <circle cx="18" cy="17" r="1" />
    </>
  ),
  pm10: (
    <>
      <circle cx="8" cy="9" r="3" />
      <circle cx="16" cy="14" r="4" />
      <circle cx="7" cy="17" r="1.5" />
    </>
  ),
  cloud: (
    <path d="M6.5 18a4 4 0 0 1-.4-7.98 5.5 5.5 0 0 1 10.6-1.5A4.5 4.5 0 0 1 17.5 18z" />
  ),
  lungs: (
    <>
      <path d="M12 4v8" />
      <path d="M12 8c-2-1-5 1-5 5v4c0 1.5 1 2 2.5 2S12 18 12 16" />
      <path d="M12 8c2-1 5 1 5 5v4c0 1.5-1 2-2.5 2S12 18 12 16" />
    </>
  ),
  flask: (
    <>
      <path d="M9 3h6" />
      <path d="M10 3v6L5 19a1.5 1.5 0 0 0 1.3 2h11.4A1.5 1.5 0 0 0 19 19l-5-10V3" />
      <path d="M7.5 14h9" />
    </>
  ),
  wind: (
    <>
      <path d="M3 8h10a3 3 0 1 0-3-3" />
      <path d="M3 12h14a3 3 0 1 1-3 3" />
      <path d="M3 16h6" />
    </>
  ),
  pin: (
    <>
      <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z" />
      <circle cx="12" cy="10" r="2.5" />
    </>
  ),
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  leaf: (
    <>
      <path d="M5 19c0-9 5-14 15-14 0 10-5 15-14 15" />
      <path d="M5 19l8-8" />
    </>
  ),
  home: (
    <>
      <path d="M3 11l9-8 9 8" />
      <path d="M5 10v10h14V10" />
    </>
  ),
  chart: (
    <>
      <path d="M6 20v-8" />
      <path d="M12 20V4" />
      <path d="M18 20v-5" />
      <path d="M3 20h18" />
    </>
  ),
  target: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="4" />
    </>
  ),
  trend: (
    <>
      <path d="M3 17l6-6 4 4 8-8" />
      <path d="M15 7h6v6" />
    </>
  ),
  compare: (
    <>
      <path d="M4 20V10" />
      <path d="M10 20V4" />
      <path d="M16 20v-8" />
      <path d="M22 20H2" />
    </>
  ),
  layers: (
    <>
      <path d="M12 3l9 5-9 5-9-5z" />
      <path d="M3 13l9 5 9-5" />
    </>
  ),
}

function Icon({ name }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="24"
      height="24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {ICONS[name]}
    </svg>
  )
}

// Card heading with a small coloured icon tile in front of the title
function CardTitle({ icon, color, children }) {
  return (
    <h3 className="card-title with-icon">
      {icon && (
        <span className="title-icon" style={{ color, background: color + '1f' }}>
          <Icon name={icon} />
        </span>
      )}
      {children}
    </h3>
  )
}

// Semicircle AQI gauge with one coloured segment per category
function AqiGauge({ aqi }) {
  const cx = 100, cy = 100, r = 80
  const point = (deg, radius = r) => {
    const rad = (deg * Math.PI) / 180
    return [cx - radius * Math.cos(rad), cy - radius * Math.sin(rad)]
  }
  const bounds = [0, 50, 100, 150, 200, 300, 500]
  const segments = CATEGORIES.map((cat, i) => {
    const [x1, y1] = point((180 * bounds[i]) / 500)
    const [x2, y2] = point((180 * bounds[i + 1]) / 500)
    return { d: `M ${x1} ${y1} A ${r} ${r} 0 0 1 ${x2} ${y2}`, color: cat.color }
  })
  const [nx, ny] = point((180 * Math.min(aqi, 500)) / 500, 62)

  return (
    <svg viewBox="0 0 200 130" className="gauge">
      {segments.map((s, i) => (
        <path key={i} d={s.d} stroke={s.color} strokeWidth="14" fill="none" />
      ))}
      <line x1={cx} y1={cy} x2={nx} y2={ny} stroke="#0b3a5c" strokeWidth="3" strokeLinecap="round" />
      <circle cx={cx} cy={cy} r="6" fill="#0b3a5c" />
      <text x={cx} y="124" textAnchor="middle" className="gauge-num">{aqi}</text>
      <text x="14" y="118" className="gauge-end">0</text>
      <text x="186" y="118" textAnchor="end" className="gauge-end">500</text>
    </svg>
  )
}

function CitySelect({ value, onChange, id }) {
  return (
    <select id={id} value={value} onChange={(e) => onChange(e.target.value)} aria-label="Select city">
      {CITIES.map((c) => (
        <option key={c} value={c}>{c}</option>
      ))}
    </select>
  )
}

function CategoryLegend() {
  return (
    <div className="legend">
      {CATEGORIES.map((c) => (
        <span key={c.label} className="legend-item">
          <i style={{ background: c.color }} /> {c.label}
        </span>
      ))}
    </div>
  )
}

// Card used on the Graphs page: icon + title + subtitle on the left, city dropdown on the right
function GraphCard({ icon, color, title, subtitle, children, selector }) {
  return (
    <section className="card graph-card">
      <div className="card-head">
        <div className="card-head-text">
          <CardTitle icon={icon} color={color}>{title}</CardTitle>
          {subtitle && <p className="muted small graph-sub">{subtitle}</p>}
        </div>
        {selector}
      </div>
      {children}
    </section>
  )
}

/* ---------- Main app ---------- */

function App() {
  const [page, setPage] = useState('home')

  // Home page
  const [city, setCity] = useState('Lahore')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [extra, setExtra] = useState({})

  // Model info (shown on the Home page)
  const [modelInfo, setModelInfo] = useState(null)
  const [modelError, setModelError] = useState('')

  // Graphs page: 24-hour trend
  const [trendCity, setTrendCity] = useState('Lahore')
  const [trend, setTrend] = useState([])
  const [trendLoading, setTrendLoading] = useState(false)
  const [trendError, setTrendError] = useState('')

  // Graphs page: city comparison
  const [compare, setCompare] = useState([])
  const [compareFailed, setCompareFailed] = useState([])
  const [compareLoading, setCompareLoading] = useState(false)

  // Graphs page: actual vs predicted (test set)
  const [avpCity, setAvpCity] = useState('Lahore')
  const [avpData, setAvpData] = useState([])
  const [avpLoading, setAvpLoading] = useState(false)
  const [avpError, setAvpError] = useState('')

  // Graphs page: pollutant levels
  const [pollCity, setPollCity] = useState('Lahore')
  const [pollData, setPollData] = useState([])
  const [pollLoading, setPollLoading] = useState(false)
  const [pollError, setPollError] = useState('')

  // Prediction runs automatically whenever the city changes
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError('')
    requestPrediction(city, controller.signal)
      .then(setResult)
      .catch((err) => {
        if (err.name !== 'AbortError') setError(friendlyError(err))
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [city])

  // Extra pollutants for the predicted city and hour
  useEffect(() => {
    if (!result) return
    const controller = new AbortController()
    setExtra({})
    requestPollutants(result.city, result.timestamp, controller.signal)
      .then(setExtra)
      .catch(() => {})
    return () => controller.abort()
  }, [result])

  // Model info: once, when the app opens
  useEffect(() => {
    fetch(`${API_URL}/model-info`)
      .then((res) => {
        if (!res.ok) throw new Error('Could not load model information')
        return res.json()
      })
      .then(setModelInfo)
      .catch((err) => setModelError(friendlyError(err)))
  }, [])

  // 24-hour trend: when the Graphs page is open and the city changes
  useEffect(() => {
    if (page !== 'graphs') return
    const controller = new AbortController()
    setTrendLoading(true)
    setTrendError('')
    requestHistory(trendCity, controller.signal)
      .then(setTrend)
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setTrend([])
          setTrendError(friendlyError(err))
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setTrendLoading(false)
      })
    return () => controller.abort()
  }, [page, trendCity])

  // City comparison: one prediction per city, each time the Graphs page opens
  useEffect(() => {
    if (page !== 'graphs') return
    const controller = new AbortController()
    setCompareLoading(true)
    Promise.allSettled(CITIES.map((c) => requestPrediction(c, controller.signal))).then(
      (results) => {
        if (controller.signal.aborted) return
        const rows = []
        const failed = []
        results.forEach((r, i) => {
          if (r.status === 'fulfilled') {
            rows.push({
              city: CITIES[i],
              predicted: r.value.predicted_pm2_5_next_1h,
              current: r.value.current_pm2_5,
            })
          } else {
            failed.push(CITIES[i])
          }
        })
        setCompare(rows)
        setCompareFailed(failed)
        setCompareLoading(false)
      }
    )
    return () => controller.abort()
  }, [page])

  // Test-set predictions: each time the Graphs page opens
  useEffect(() => {
    if (page !== 'graphs') return
    const controller = new AbortController()
    setAvpLoading(true)
    setAvpError('')
    requestTestPredictions(controller.signal)
      .then(setAvpData)
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setAvpData([])
          setAvpError(friendlyError(err))
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setAvpLoading(false)
      })
    return () => controller.abort()
  }, [page])

  // Pollutant levels: when the Graphs page is open and the city changes
  useEffect(() => {
    if (page !== 'graphs') return
    const controller = new AbortController()
    setPollLoading(true)
    setPollError('')
    requestCityPollutants(pollCity, controller.signal)
      .then(setPollData)
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setPollData([])
          setPollError(friendlyError(err))
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setPollLoading(false)
      })
    return () => controller.abort()
  }, [page, pollCity])

  // Values worked out from the API response (nothing invented)
  const category = result && getPm25Category(result.predicted_pm2_5_next_1h)
  const aqi = result && pm25ToAqi(result.predicted_pm2_5_next_1h)
  const change = result && result.predicted_pm2_5_next_1h - result.current_pm2_5
  const changePct =
    result && result.current_pm2_5 > 0 ? (change / result.current_pm2_5) * 100 : null
  const barMax = result
    ? Math.max(result.current_pm2_5, result.predicted_pm2_5_next_1h) * 1.15
    : 1

  // Last 72 test hours for the chosen city (all rows if the data has no city field)
  const avpRows = avpData
    .filter((r) => !r.city || r.city === avpCity)
    .slice(-72)
    .map((r, i) => ({
      label: r.timestamp ? String(r.timestamp).slice(5, 16).replace('T', ' ') : String(i + 1),
      actual: Number(Number(r.actual).toFixed(2)),
      predicted: Number(Number(r.predicted).toFixed(2)),
    }))

  const navItems = [
    { id: 'home', icon: 'home', label: 'Home', hover: '#1c7bd0' },
    { id: 'graphs', icon: 'chart', label: 'Graphs', hover: '#14a3a8' },
  ]

  const pageTitles = {
    home: ['Air Quality Prediction', 'Predict next-hour PM2.5 levels using machine learning'],
    graphs: ['Graphs', 'PM2.5 trends, model accuracy and pollutant levels'],
  }

  // Bands drawn behind the trend line (one per category)
  const bands = CATEGORIES.map((c, i) => ({
    y1: i === 0 ? 0 : CATEGORIES[i - 1].max,
    y2: c.max === Infinity ? 100000 : c.max,
    color: c.color,
  }))

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand" title="Air Quality Prediction">
          <Icon name="leaf" />
        </div>
        <nav>
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${page === item.id ? 'active' : ''}`}
              style={{ '--hover': item.hover }}
              onClick={() => setPage(item.id)}
              aria-label={item.label}
            >
              <Icon name={item.icon} />
              <span className="tip">{item.label}</span>
            </button>
          ))}
        </nav>
      </aside>

      <div className="content">
        <header className="topbar">
          <div>
            <h1>{pageTitles[page][0]}</h1>
            <p>{pageTitles[page][1]}</p>
          </div>
          {page === 'home' && loading && (
            <span className="updating"><span className="spinner" /> Updating...</span>
          )}
        </header>

        <main className="main">
          {/* ---------------- HOME ---------------- */}
          {page === 'home' && (
            <div className="home-wrap">
              {error && <div className="error">⚠️ {error}</div>}

              <div className={`home-grid ${loading ? 'is-loading' : ''}`}>
                {/* Select city */}
                <section className="card area-city">
                  <CardTitle icon="pin" color="#1c7bd0">Select City</CardTitle>
                  <CitySelect id="city" value={city} onChange={setCity} />
                </section>

                {/* Current time */}
                <section className="card area-time">
                  <CardTitle icon="clock" color="#14a3a8">Current Time</CardTitle>
                  <p className="time-value">{result ? formatTime(result.timestamp) : '—'}</p>
                  <p className="muted small">Latest hourly reading</p>
                </section>

                {/* Current air quality (all pollutants) */}
                <section className="card area-aq">
                  <CardTitle icon="cloud" color="#1c7bd0">
                    Current Air Quality{result && ` (${result.city})`}
                  </CardTitle>
                  {result ? (
                    <ul className="aq-list">
                      {POLLUTANTS.map((p) => {
                        const value = result[p.key] ?? extra[p.key]
                        return (
                          <li key={p.key}>
                            <span
                              className="aq-icon"
                              style={{ color: p.color, background: p.color + '1f' }}
                            >
                              <Icon name={p.icon} />
                            </span>
                            <span className="aq-name">{p.label}</span>
                            <strong>
                              {value !== undefined && value !== null ? `${value} ${result.unit}` : '—'}
                            </strong>
                          </li>
                        )
                      })}
                    </ul>
                  ) : (
                    <p className="muted">{loading ? 'Loading readings...' : 'No data yet.'}</p>
                  )}
                </section>

                {/* Prediction */}
                <section
                  className="hero-card area-hero"
                  style={{ '--accent': category ? category.color : '#14a3a8' }}
                >
                  <p className="hero-label">
                    <span className="hero-icon"><Icon name="target" /></span>
                    Next-Hour PM2.5 Prediction{result && ` · ${result.city}`}
                  </p>
                  {result ? (
                    <>
                      <div className="hero-row">
                        <p className="hero-value">
                          {result.predicted_pm2_5_next_1h}
                          <span> {result.unit}</span>
                        </p>
                        <span className="badge">{category.label}</span>
                      </div>
                      <p className="hero-sub">
                        Predicted for: {formatTime(result.timestamp, 1)}
                        {changePct !== null && (
                          <> · {change >= 0 ? '▲' : '▼'} {Math.abs(changePct).toFixed(1)}% vs now</>
                        )}
                      </p>
                    </>
                  ) : (
                    <p className="hero-sub">{loading ? 'Fetching prediction...' : 'No data yet.'}</p>
                  )}
                </section>

                {/* AQI gauge */}
                <section className="card area-gauge">
                  <h3 className="card-title center">Air Quality Index (AQI)</h3>
                  {result ? (
                    <>
                      <AqiGauge aqi={aqi} />
                      <p className="gauge-label" style={{ background: category.color }}>
                        {category.label}
                      </p>
                      <ul className="aqi-legend">
                        {CATEGORIES.map((c) => (
                          <li key={c.label} className={c.label === category.label ? 'current' : ''}>
                            <i style={{ background: c.color }} />
                            <span className="lg-name">{c.label}</span>
                            <span className="lg-range">{c.range}</span>
                          </li>
                        ))}
                      </ul>
                    </>
                  ) : (
                    <p className="muted center">{loading ? 'Loading...' : '—'}</p>
                  )}
                </section>

                {/* Current vs predicted */}
                <section className="card area-bars">
                  <CardTitle icon="chart" color="#14a3a8">PM2.5: Current vs Predicted</CardTitle>
                  {result ? (
                    <div className="bars">
                      <div className="bar-row">
                        <span className="bar-name">Current</span>
                        <div className="bar-track">
                          <div
                            className="bar-fill current"
                            style={{ width: `${(result.current_pm2_5 / barMax) * 100}%` }}
                          />
                        </div>
                        <strong>{result.current_pm2_5}</strong>
                      </div>
                      <div className="bar-row">
                        <span className="bar-name">Predicted</span>
                        <div className="bar-track">
                          <div
                            className="bar-fill"
                            style={{
                              width: `${(result.predicted_pm2_5_next_1h / barMax) * 100}%`,
                              background: category.color,
                            }}
                          />
                        </div>
                        <strong>{result.predicted_pm2_5_next_1h}</strong>
                      </div>
                    </div>
                  ) : (
                    <p className="muted">{loading ? 'Loading...' : 'No data yet.'}</p>
                  )}
                </section>

                {/* Model performance */}
                <section className="card area-model">
                  <CardTitle icon="target" color="#2e9e6b">Model Performance</CardTitle>
                  {modelError && <p className="muted">{modelError}</p>}
                  {!modelError && !modelInfo && <p className="muted">Loading...</p>}
                  {modelInfo && (
                    <>
                      <p className="model-name">{MODEL_NAMES[modelInfo.model] || modelInfo.model}</p>
                      <div className="stat-row">
                        <div className="stat"><span>R²</span><strong>{modelInfo.test_metrics.R2.toFixed(3)}</strong></div>
                        <div className="stat"><span>MAE</span><strong>{modelInfo.test_metrics.MAE.toFixed(2)}</strong></div>
                        <div className="stat"><span>RMSE</span><strong>{modelInfo.test_metrics.RMSE.toFixed(2)}</strong></div>
                      </div>
                    </>
                  )}
                </section>
              </div>

              {result && <p className="disclaimer">{result.disclaimer}</p>}
            </div>
          )}

          {/* ---------------- GRAPHS ---------------- */}
          {page === 'graphs' && (
            <div className="graphs-grid">
              {/* 1. Last 24 hours */}
              <GraphCard
                icon="trend"
                color="#1c7bd0"
                title="PM2.5 over the last 24 hours"
                subtitle="Hourly readings, coloured by air quality category"
                selector={<CitySelect id="trend-city" value={trendCity} onChange={setTrendCity} />}
              >
                {trendError && <div className="error">⚠️ {trendError}</div>}
                {trendLoading && <p className="muted">Loading history...</p>}
                {!trendLoading && trend.length > 0 && (
                  <>
                    <div className="chart-box">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={trend} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                          {bands.map((b, i) => (
                            <ReferenceArea
                              key={i}
                              y1={b.y1}
                              y2={b.y2}
                              fill={b.color}
                              fillOpacity={0.1}
                              ifOverflow="hidden"
                            />
                          ))}
                          <CartesianGrid strokeDasharray="3 3" stroke="#dde7ef" />
                          <XAxis dataKey="label" interval={2} tick={{ fontSize: 12 }} />
                          <YAxis
                            domain={[0, 'auto']}
                            tick={{ fontSize: 12 }}
                            label={{ value: 'µg/m³', angle: -90, position: 'insideLeft', fontSize: 12 }}
                          />
                          <Tooltip formatter={(v) => [`${v} µg/m³`, 'PM2.5']} />
                          <Line
                            type="monotone"
                            dataKey="pm25"
                            stroke="#0b3a5c"
                            strokeWidth={2}
                            isAnimationActive={false}
                            activeDot={{ r: 7 }}
                            dot={({ cx, cy, payload, index }) => (
                              <circle
                                key={index}
                                cx={cx}
                                cy={cy}
                                r={5}
                                fill={getPm25Category(payload.pm25).color}
                                stroke="#fff"
                                strokeWidth={1.5}
                              />
                            )}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                    <CategoryLegend />
                  </>
                )}
              </GraphCard>

              {/* 2. City comparison */}
              <GraphCard
                icon="compare"
                color="#14a3a8"
                title="City comparison"
                subtitle="Predicted PM2.5 for the next hour in every city"
              >
                {compareLoading && <p className="muted">Loading all cities...</p>}
                {compareFailed.length > 0 && (
                  <div className="error">⚠️ Could not load: {compareFailed.join(', ')}</div>
                )}
                {!compareLoading && compare.length > 0 && (
                  <>
                    <div className="chart-box">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={compare} margin={{ top: 20, right: 16, left: 0, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#dde7ef" vertical={false} />
                          <XAxis dataKey="city" tick={{ fontSize: 12 }} />
                          <YAxis tick={{ fontSize: 12 }} />
                          <Tooltip formatter={(v) => [`${v} µg/m³`, 'Predicted PM2.5']} />
                          <Bar dataKey="predicted" radius={[6, 6, 0, 0]} isAnimationActive={false}>
                            {compare.map((row) => (
                              <Cell key={row.city} fill={getPm25Category(row.predicted).color} />
                            ))}
                            <LabelList dataKey="predicted" position="top" fontSize={12} />
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                    <CategoryLegend />
                  </>
                )}
              </GraphCard>

              {/* 3. Actual vs predicted */}
              <GraphCard
                icon="target"
                color="#f08a24"
                title="Actual vs predicted PM2.5"
                subtitle="Test set, last 72 hours: how closely the model follows reality"
                selector={<CitySelect id="avp-city" value={avpCity} onChange={setAvpCity} />}
              >
                {avpError && <div className="error">⚠️ {avpError}</div>}
                {avpLoading && <p className="muted">Loading test predictions...</p>}
                {!avpLoading && !avpError && avpRows.length === 0 && (
                  <p className="muted">No test-set rows found for {avpCity}.</p>
                )}
                {!avpLoading && avpRows.length > 0 && (
                  <div className="chart-box">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={avpRows} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#dde7ef" />
                        <XAxis dataKey="label" interval="preserveStartEnd" minTickGap={40} tick={{ fontSize: 11 }} />
                        <YAxis
                          tick={{ fontSize: 12 }}
                          label={{ value: 'µg/m³', angle: -90, position: 'insideLeft', fontSize: 12 }}
                        />
                        <Tooltip formatter={(v, name) => [`${v} µg/m³`, name]} />
                        <Legend verticalAlign="top" height={30} />
                        <Line
                          type="monotone"
                          dataKey="actual"
                          name="Actual"
                          stroke="#0b3a5c"
                          strokeWidth={2}
                          dot={false}
                          isAnimationActive={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="predicted"
                          name="Predicted"
                          stroke="#f08a24"
                          strokeWidth={2}
                          strokeDasharray="5 4"
                          dot={false}
                          isAnimationActive={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </GraphCard>

              {/* 4. Pollutant levels */}
              <GraphCard
                icon="layers"
                color="#8e44ad"
                title="Pollutant levels"
                subtitle="Latest hourly reading in µg/m³ (log scale so CO doesn't hide the rest)"
                selector={<CitySelect id="poll-city" value={pollCity} onChange={setPollCity} />}
              >
                {pollError && <div className="error">⚠️ {pollError}</div>}
                {pollLoading && <p className="muted">Loading pollutant levels...</p>}
                {!pollLoading && pollData.length > 0 && (
                  <div className="chart-box">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={pollData} margin={{ top: 20, right: 16, left: 0, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#dde7ef" vertical={false} />
                        <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                        <YAxis
                          scale="log"
                          domain={[0.1, 'auto']}
                          allowDataOverflow
                          tick={{ fontSize: 12 }}
                        />
                        <Tooltip formatter={(v) => [`${v} µg/m³`, 'Level']} />
                        <Bar dataKey="value" radius={[6, 6, 0, 0]} isAnimationActive={false}>
                          {pollData.map((row) => (
                            <Cell key={row.name} fill={row.color} />
                          ))}
                          <LabelList dataKey="value" position="top" fontSize={12} />
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </GraphCard>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}

export default App
