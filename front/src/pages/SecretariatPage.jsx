import MedicalCalendar from '../components/MedicalCalendar'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ScanHeart, LayoutDashboard, CalendarDays,
  ClipboardList, Clock, RefreshCw,
  ArrowLeft, ChartNoAxesColumn, CalendarCheck
} from 'lucide-react'

async function getData(path) {
  const response = await fetch(`/api/agenda/${path}`)
  if (!response.ok) throw new Error('Agenda indisponible')
  return response.json()
}

export default function SecretariatPage() {
  const [stats, setStats] = useState(null)
  const [rows, setRows] = useState([])
  const [view, setView] = useState('appointments')
  const [day, setDay] = useState('')
  const [exam, setExam] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    let cancelled = false

    async function load() {
      try {
        const params = new URLSearchParams()
        if (day) params.set('day', day)
        if (view === 'slots') {
          params.set('future_only', 'true')
        }

        const [statistics, records] = await Promise.all([
          getData('statistics'),
          getData(`${view}?${params}`)
        ])

        if (!cancelled) {
          setStats(statistics)
          setRows(records)
          setError('')
        }
      } catch {
        if (!cancelled) {
          setError('Impossible de charger les données de l’agenda.')
        }
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    load()
    const timer = setInterval(load, 15000)

    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [view, day, refresh])

  const cards = [
    ['Créneaux disponibles', stats?.available_slots, CalendarCheck],
    ['Rendez-vous enregistrés', stats?.total_appointments, ClipboardList],
    ["Rendez-vous aujourd’hui", stats?.today_appointments, Clock],
    ['Occupation future', stats ? `${stats.occupancy_rate}%` : null, ChartNoAxesColumn]
  ]

  const exams = [...new Set(rows.map(row => row.exam_name))].sort()
  const filtered = rows.filter(row => !exam || row.exam_name === exam)

  function changeView(value) {
    setView(value)
    setExam('')
    setLoading(true)
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="flex items-center justify-between border-b bg-white px-8 py-5">
        <div className="flex items-center gap-3">
          <ScanHeart size={34} className="text-teal-700" />
          <div>
            <h1 className="text-2xl font-bold text-teal-800">imago santé.</h1>
            <p className="text-sm text-slate-500">Espace professionnel</p>
          </div>
        </div>

        <Link to="/" className="flex items-center gap-2 text-sm text-teal-700">
          <ArrowLeft size={18} /> Retour au site
        </Link>
      </header>

      <div className="flex min-h-screen flex-col min-[760px]:flex-row">
        <aside className="w-full shrink-0 border-r border-slate-200 bg-white p-4 min-[760px]:w-56">
          <p className="mb-6 text-xs font-semibold tracking-widest text-slate-400">
            SECRÉTARIAT
          </p>

          <div className="mb-4 flex items-center gap-3 rounded-xl bg-teal-50 p-4 font-semibold text-teal-800">
            <LayoutDashboard size={21} />
            Tableau de bord
          </div>

          <button
            onClick={() => changeView('slots')}
            className="mb-2 flex w-full items-center gap-3 rounded-xl p-4 text-left hover:bg-slate-100"
          >
            <CalendarDays size={21} /> Agenda médical
          </button>

          <button
            onClick={() => changeView('appointments')}
            className="flex w-full items-center gap-3 rounded-xl p-4 text-left hover:bg-slate-100"
          >
            <ClipboardList size={21} /> Rendez-vous
          </button>
        </aside>

        <main className="min-w-0 flex-1 p-5 lg:p-8">
          <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-3xl font-bold text-slate-800">Tableau de bord</h2>
              <p className="mt-2 text-slate-500">
                {new Date().toLocaleDateString('fr-FR', {
                  weekday: 'long', day: 'numeric',
                  month: 'long', year: 'numeric'
                })}
              </p>
            </div>

            <button
              onClick={() => setRefresh(value => value + 1)}
              className="flex items-center gap-2 rounded-lg border bg-white px-5 py-3 text-teal-700"
            >
              <RefreshCw size={18} /> Actualiser
            </button>
          </div>

          {error && (
            <div role="alert" className="mb-6 rounded-xl bg-red-50 p-4 text-red-700">
              {error}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {cards.map(([label, value, Icon]) => (
              <article key={label} className="rounded-xl border border-slate-200 bg-white p-5">
                <Icon size={27} className="mb-4 text-teal-700" />
                <p className="text-sm text-slate-500">{label}</p>
                <p className="mt-2 text-4xl font-bold text-slate-800">
                  {value ?? '—'}
                </p>
              </article>
            ))}
          </div>

          <MedicalCalendar
            selectedDay={day}
            onSelect={value => {
              setDay(value)
              setExam('')
              setView('slots')
            }}
          />

          <section className="mt-8 rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <h3 className="text-xl font-bold">
                {view === 'appointments' ? 'Rendez-vous' : 'Créneaux futurs'}
              </h3>

              <div className="flex flex-wrap gap-3">
                <input
                  type="date"
                  aria-label="Filtrer par date"
                  value={day}
                  onChange={e => {
                    setDay(e.target.value)
                    setExam('')
                  }}
                  className="rounded-lg border border-slate-200 p-3"
                />

                <select
                  aria-label="Filtrer par examen"
                  value={exam}
                  onChange={e => setExam(e.target.value)}
                  className="max-w-64 rounded-lg border border-slate-200 p-3"
                >
                  <option value="">Tous les examens</option>
                  {exams.map(name => (
                    <option key={name} value={name}>{name}</option>
                  ))}
                </select>

                <button
                  onClick={() => { setDay(''); setExam('') }}
                  className="rounded-lg bg-slate-100 px-4"
                >
                  Réinitialiser
                </button>
              </div>
            </div>

            <div className="mt-6 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    {['Référence', 'Examen', 'Date', 'Horaire', 'Statut'].map(label => (
                      <th key={label} className="p-4">{label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {!error && !loading && filtered.map(row => (
                    <tr key={row.appointment_id ?? row.slot_id} className="border-b border-slate-100">
                      <td className="p-4 font-medium">
                        #{row.appointment_id ?? row.slot_id}
                      </td>
                      <td className="p-4">{row.exam_name}</td>
                      <td className="p-4">{row.start_time.slice(0, 10)}</td>
                      <td className="p-4">
                        {row.start_time.slice(11, 16)} - {row.end_time.slice(11, 16)}
                      </td>
                      <td className="p-4">
                        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          row.status === 'available'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-teal-50 text-teal-800'
                        }`}>
                          {{
                            available: 'Disponible',
                            booked: 'Réservé',
                            confirmed: 'Confirmé'
                          }[row.status] || row.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {loading && <p className="p-8 text-center text-slate-500">Chargement...</p>}

              {!loading && !error && filtered.length === 0 && (
                <p className="p-8 text-center text-slate-500">
                  Aucun résultat pour cette sélection.
                </p>
              )}
            </div>
          </section>

          <p className="mt-5 text-sm text-slate-400">
            Actualisation automatique toutes les 15 secondes.
          </p>
        </main>
      </div>
    </div>
  )
}
