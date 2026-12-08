
import { useState, useEffect } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'

const STATES = {
  available: {
    label: 'Disponible',
    style: 'bg-green-100 border-green-300 text-green-800',
    dot: 'bg-green-500'
  },
  mixed: {
    label: 'Partiellement réservé',
    style: 'bg-amber-100 border-amber-300 text-amber-800',
    dot: 'bg-amber-500'
  },
  full: {
    label: 'Complet / occupé',
    style: 'bg-red-100 border-red-300 text-red-800',
    dot: 'bg-red-500'
  },
  holiday: {
    label: 'Jour férié',
    style: 'bg-purple-100 border-purple-300 text-purple-800',
    dot: 'bg-purple-500'
  },
  exception: {
    label: 'Exception',
    style: 'bg-orange-100 border-orange-300 text-orange-800',
    dot: 'bg-orange-500'
  },
  closed: {
    label: 'Fermé',
    style: 'bg-slate-200 border-slate-300 text-slate-600',
    dot: 'bg-slate-500'
  },
  past: {
    label: 'Journée passée',
    style: 'bg-slate-100 border-slate-200 text-slate-400',
    dot: 'bg-slate-400'
  },
  unplanned: {
    label: 'Non planifié',
    style: 'bg-white border-slate-200 text-slate-400',
    dot: 'bg-slate-300'
  }
}

export default function MedicalCalendar({
  selectedDay,
  onSelect,
  onMonthChange,
  refreshToken = 0,
  onLoadingChange
}) {
  const [month, setMonth] = useState(() => {
    const now = new Date()
    return new Date(now.getFullYear(), now.getMonth(), 1)
  })

  const [days, setDays] = useState({})
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const year = month.getFullYear()
  const monthIndex = month.getMonth()
  const offset = (month.getDay() + 6) % 7
  const total = new Date(year, monthIndex + 1, 0).getDate()

  useEffect(() => {
    let active = true
    let busy = false

    setLoading(true)
    onLoadingChange?.(true)
    setDays({})

    async function load() {
      if (busy) return
      busy = true

      try {
        const response = await fetch(
          `/api/agenda/calendar?year=${year}&month=${monthIndex + 1}`,
          { credentials: 'same-origin' }
        )

        if (!response.ok) {
          throw new Error('Agenda indisponible')
        }

        const data = await response.json()

        if (active) {
          setDays(Object.fromEntries(
            data.days.map(day => [day.day, day])
          ))
          setError('')
        }
      } catch (err) {
        if (active) setError(err.message)
      } finally {
        busy = false
        if (active) {
          setLoading(false)
          onLoadingChange?.(false)
        }
      }
    }

    load()
    const timer = setInterval(load, 15000)

    return () => {
      active = false
      clearInterval(timer)
    }
  }, [year, monthIndex, refreshToken, onLoadingChange])

  function dateKey(day) {
    return `${year}-${String(monthIndex + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
  }

  function moveMonth(direction) {
    const next = new Date(year, monthIndex + direction, 1)
    setMonth(next)
    onMonthChange?.(next)
  }

  const selected = days[selectedDay]

  return (
    <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6">

      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-slate-800">
            Calendrier médical
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Disponibilités, rendez-vous et exceptions
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button aria-label="Mois précédent"
            onClick={() => moveMonth(-1)}
            className="rounded-lg bg-slate-100 p-2">
            <ChevronLeft size={20} />
          </button>

          <span className="min-w-36 text-center font-semibold capitalize">
            {month.toLocaleDateString('fr-FR', {
              month: 'long', year: 'numeric'
            })}
          </span>

          <button aria-label="Mois suivant"
            onClick={() => moveMonth(1)}
            className="rounded-lg bg-slate-100 p-2">
            <ChevronRight size={20} />
          </button>
        </div>
      </div>

      {loading && <p className="mb-3 text-sm text-slate-500">
        Chargement de l'agenda...
      </p>}

      {error && <p role="alert" className="mb-3 text-sm text-red-600">
        {error}. Les informations peuvent être obsolètes.
      </p>}

      <div className="grid grid-cols-7 gap-2">

        {['Lun','Mar','Mer','Jeu','Ven','Sam','Dim'].map(label => (
          <div key={label}
            className="py-2 text-center text-sm font-semibold text-slate-500">
            {label}
          </div>
        ))}

        {Array.from({ length: offset }, (_, i) => (
          <div key={`empty-${i}`} />
        ))}

        {Array.from({ length: total }, (_, i) => {
          const day = i + 1
          const key = dateKey(day)
          const info = days[key]
          const state = STATES[info?.state] || STATES.unplanned

          return (
            <button key={key}
              aria-pressed={selectedDay === key}
              onClick={() => onSelect(key)}
              title={info?.holiday || state.label}
              className={`min-h-20 rounded-lg border p-2 text-left transition
                ${state.style}
                ${selectedDay === key ? 'ring-2 ring-teal-600' : ''}
              `}>

              <div className="flex items-center justify-between">
                <span className="font-bold">{day}</span>
                <span className={`h-2 w-2 rounded-full ${state.dot}`} />
              </div>

              {info && (
                <div className="mt-2 text-xs">
                  {info.holiday ? (
                    <span>{info.holiday}</span>
                  ) : (
                    <>
                      {info.booked > 0 && (
                        <div>{info.booked} RDV</div>
                      )}
                      {!info.available && !info.booked && (
                        <div>{state.label}</div>
                      )}
                    </>
                  )}
                </div>
              )}
            </button>
          )
        })}
      </div>

      <div className="mt-5 flex flex-wrap gap-4">
        {Object.entries(STATES).map(([key, state]) => (
          <div key={key} className="flex items-center gap-2 text-xs">
            <span className={`h-3 w-3 rounded-sm ${state.dot}`} />
            {state.label}
          </div>
        ))}
      </div>

      {selected && (
        <div className="mt-5 rounded-lg border border-slate-200 p-4">
          <h4 className="font-bold text-slate-800">
            {selected.day.split('-').reverse().join('/')}
          </h4>

          <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4">
            {[
              ['Options disponibles', selected.available, 'text-green-700'],
              ['Rendez-vous', selected.booked, 'text-red-700'],
              ['Machine occupée', selected.resource_busy, 'text-orange-700'],
              ['Options bloquées', selected.blocked, 'text-slate-600']
            ].map(([label, value, color]) => (
              <div key={label} className="rounded-lg bg-slate-50 p-3">
                <p className="text-xs text-slate-500">{label}</p>
                <p className={`text-2xl font-bold ${color}`}>{value}</p>
              </div>
            ))}
          </div>

          {selected.holiday && (
            <p className="mt-3 font-semibold text-purple-700">
              {selected.holiday}
            </p>
          )}

          {selected.exceptions.map((e, i) => (
            <p key={i} className="mt-2 text-sm text-orange-700">
              {e.label} - {e.resource_id || 'Centre entier'}
              {' : '}{e.start_time} / {e.end_time}
            </p>
          ))}

          {selected.booked > 0 &&
            (selected.holiday || selected.exceptions.length > 0 ||
              selected.state === 'closed') && (
            <p className="mt-3 text-sm font-semibold text-red-700">
              Attention : rendez-vous existants à vérifier.
            </p>
          )}
        </div>
      )}
    </section>
  )
}
