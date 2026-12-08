import MedicalCalendar from '../components/MedicalCalendar'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ScanHeart, LayoutDashboard, CalendarDays,
  ClipboardList, Clock, RefreshCw,
  ChartNoAxesColumn, CalendarCheck
} from 'lucide-react'

async function getData(path) {
  const response = await fetch(`/api/agenda/${path}`)
  if (response.status === 401) {
    window.location.replace('/connexion')
    throw new Error('Session expired')
  }
  if (!response.ok) throw new Error('Agenda indisponible')
  return response.json()
}

export default function SecretariatPage() {
  const navigate = useNavigate()

  const dashboardRef = useRef(null)
  const agendaRef = useRef(null)
  const appointmentsRef = useRef(null)

  const [activeSection, setActiveSection] = useState('dashboard')
  const [calendarLoading, setCalendarLoading] = useState(true)

  function navigateSection(section) {
    setActiveSection(section)

    const targets = {
      dashboard: dashboardRef,
      agenda: agendaRef,
      appointments: appointmentsRef
    }

    targets[section]?.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'start'
    })
  }

  function menuClass(section, spacing = '') {
    return `${spacing} flex w-full items-center gap-3 rounded-xl p-4 text-left transition-colors ${
      activeSection === section
        ? 'bg-teal-50 font-semibold text-teal-800'
        : 'hover:bg-slate-100'
    }`
  }

  async function logout() {
    try {
      const response = await fetch('/api/auth/logout', {
        method: 'POST',
        credentials: 'same-origin'
      })

      if (!response.ok) throw new Error('Logout failed')

      navigate('/connexion', { replace: true })
    } catch {
      setError('Impossible de terminer la session.')
    }
  }

  const [stats, setStats] = useState(null)
  const [rows, setRows] = useState([])
  const [view, setView] = useState('appointments')
  const [day, setDay] = useState('')
  const [exam, setExam] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)
  const [page, setPage] = useState(1)
  const [selectedMonth, setSelectedMonth] = useState(() => new Date())
  const pageSize = 10

  useEffect(() => {
    let cancelled = false
    let busy = false

    async function load() {
      if (busy) return
      busy = true

      try {
        const params = new URLSearchParams()
        if (day) params.set('day', day)


        const [statistics, records] = await Promise.allSettled([
          getData(`statistics?year=${selectedMonth.getFullYear()}&month=${selectedMonth.getMonth() + 1}`),
          getData(`appointments?${params}`)
        ])

        if (!cancelled) {
          setStats(statistics.status === 'fulfilled' ? statistics.value : null)
          setRows(records.status === 'fulfilled' ? records.value : [])
          setError(
            statistics.status === 'rejected' || records.status === 'rejected'
              ? "Certaines donn\u00e9es sont indisponibles."
              : ''
          )
        }
      } catch {
        if (!cancelled) {
          setError('Impossible de charger les données de l’agenda.')
        }
      } finally {
        busy = false
        if (!cancelled) setLoading(false)
      }
    }

    load()
    const timer = setInterval(load, 15000)

    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [day, refresh, selectedMonth])

  const cards = [
    ['Créneaux disponibles ce mois', stats?.available_slots, CalendarCheck],
    ['Rendez-vous du mois', stats?.total_appointments, ClipboardList],
    ["Rendez-vous aujourd’hui", stats?.today_appointments, Clock],
    ['Occupation future du mois', stats ? `${stats.occupancy_rate}%` : null, ChartNoAxesColumn]
  ]

  const exams = [...new Set(rows.map(row => row.exam_name))].sort()
  const monthKey = `${selectedMonth.getFullYear()}-${String(selectedMonth.getMonth() + 1).padStart(2, '0')}`
  const filtered = rows.filter(row =>
    ['confirmed', 'cancelled'].includes(row.status) &&
    (day || row.start_time.startsWith(monthKey)) &&
    (!exam || row.exam_name === exam)
  )

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize))
  const currentPage = Math.min(page, totalPages)
  const visibleRows = filtered.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  )

  useEffect(() => {
    setPage(1)
  }, [day, exam, selectedMonth])



  return (
    <div ref={dashboardRef} className="min-h-screen bg-slate-50">
      <header className="flex items-center justify-between border-b bg-white px-8 py-5">
        <div className="flex items-center gap-3">
          <ScanHeart size={34} className="text-teal-700" />
          <div>
            <h1 className="text-2xl font-bold text-teal-800">imago santé.</h1>
            <p className="text-sm text-slate-500">Espace professionnel</p>
          </div>
        </div>

        <button
          onClick={logout}
          className="rounded-lg border border-teal-700 px-4 py-2 text-sm font-semibold text-teal-700 hover:bg-teal-50"
        >
          Se déconnecter
        </button>
      </header>

      <div className="flex min-h-screen flex-col min-[760px]:flex-row">
        <aside className="w-full shrink-0 border-r border-slate-200 bg-white p-4 min-[760px]:w-56 min-[760px]:sticky min-[760px]:top-0 min-[760px]:self-start">
          <p className="mb-6 text-xs font-semibold tracking-widest text-slate-400">
            SECRÉTARIAT
          </p>

          <button
            type="button"
            onClick={() => navigateSection('dashboard')}
            aria-current={activeSection === 'dashboard' ? 'location' : undefined}
            className={menuClass('dashboard', 'mb-4')}
          >
            <LayoutDashboard size={21} />
            Tableau de bord
          </button>

          <button
            type="button"
            onClick={() => navigateSection('agenda')}
            aria-current={activeSection === 'agenda' ? 'location' : undefined}
            className={menuClass('agenda', 'mb-2')}
          >
            <CalendarDays size={21} /> Agenda médical
          </button>

          <button
            type="button"
            onClick={() => navigateSection('appointments')}
            aria-current={activeSection === 'appointments' ? 'location' : undefined}
            className={menuClass('appointments')}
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
              type="button"
              disabled={loading || calendarLoading}
              aria-busy={loading || calendarLoading}
              onClick={() => {
                setLoading(true)
                setCalendarLoading(true)
                setRefresh(value => value + 1)
              }}
              className="flex items-center gap-2 rounded-lg border bg-white px-5 py-3 text-teal-700 hover:bg-teal-50 transition-colors disabled:cursor-wait disabled:opacity-60"
            >
              <RefreshCw
                size={18}
                className={loading || calendarLoading ? 'animate-spin' : ''}
              />
              {loading || calendarLoading ? 'Actualisation...' : 'Actualiser'}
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

          <div ref={agendaRef} className="scroll-mt-6">
          <MedicalCalendar
            refreshToken={refresh}
            onLoadingChange={setCalendarLoading}
            selectedDay={day}
            onMonthChange={value => {
              setSelectedMonth(value)
              setDay('')
              setExam('')
            }}
            onSelect={value => {
              setDay(value)
              setExam('')
              setView('appointments')
            }}
          />
          </div>

          <section ref={appointmentsRef} className="mt-8 scroll-mt-6 rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <h3 className="text-xl font-bold">
                Historique des rendez-vous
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
                    {(view === 'appointments' ? ['Reference', 'Patient', 'Âge', 'Examen', 'Date', 'Horaire', 'Statut'] : ['Référence', 'Examen', 'Date', 'Horaire', 'Statut']).map(label => (
                      <th key={label} className="p-4">{label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {!loading && visibleRows.map(row => (
                    <tr key={row.appointment_id ?? row.slot_id} className="border-b border-slate-100">
                      <td className="p-4 font-medium">
                        #{row.appointment_id ?? row.slot_id}
                      </td>
                      {view === 'appointments' && (
                        <>
                          <td className="p-4">
                            {row.patient_name ?? 'Non renseigné'}
                          </td>
                          <td className="p-4">
                            {row.patient_age != null ? `${row.patient_age} ans` : '-'}
                          </td>
                        </>
                      )}
                      <td className="p-4">{row.exam_name}</td>
                      <td className="p-4">{row.start_time.slice(0, 10)}</td>
                      <td className="p-4">
                        {row.start_time.slice(11, 16)} - {row.end_time.slice(11, 16)}
                      </td>
                      <td className="p-4">
                        <span className={`inline-flex whitespace-nowrap rounded-full px-3 py-1 text-xs font-semibold ${
                          (row.display_status || row.status) === 'completed'
                            ? 'bg-slate-100 text-slate-600'
                            : (row.display_status || row.status) === 'cancelled'
                            ? 'bg-red-50 text-red-700'
                            : (row.display_status || row.status) === 'modified_confirmed'
                              ? 'bg-blue-50 text-blue-700'
                              : 'bg-emerald-50 text-emerald-700'
                        }`}>
                          {{
                            available: 'Disponible',
                            booked: 'Réservé',
                            confirmed: 'Confirmé',
                             modified_confirmed: 'Modifié et confirmé',
                             completed: 'Terminé',
                             cancelled: 'Annulé'
                          }[row.display_status || row.status] || row.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!loading && filtered.length > 0 && (
                <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t pt-4">
                  <p className="text-sm text-slate-500">
                    {(currentPage - 1) * pageSize + 1}
                    {' - '}
                    {Math.min(currentPage * pageSize, filtered.length)}
                    {' sur '}{filtered.length} rendez-vous
                  </p>

                  <div className="flex items-center gap-3">
                    <button
                      disabled={currentPage <= 1}
                      onClick={() => setPage(currentPage - 1)}
                      className="rounded-lg border px-4 py-2 text-sm disabled:opacity-40"
                    >
                      Précédent
                    </button>

                    <span className="text-sm font-semibold">
                      {currentPage} / {totalPages}
                    </span>

                    <button
                      disabled={currentPage >= totalPages}
                      onClick={() => setPage(currentPage + 1)}
                      className="rounded-lg bg-teal-700 px-4 py-2 text-sm text-white disabled:opacity-40"
                    >
                      Suivant
                    </button>
                  </div>
                </div>
              )}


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
