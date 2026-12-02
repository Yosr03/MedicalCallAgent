import { useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'

export default function MedicalCalendar({ selectedDay, onSelect }) {
  const [month, setMonth] = useState(() => {
    const now = new Date()
    return new Date(now.getFullYear(), now.getMonth(), 1)
  })

  const year = month.getFullYear()
  const monthIndex = month.getMonth()
  const offset = (month.getDay() + 6) % 7
  const total = new Date(year, monthIndex + 1, 0).getDate()

  function dateKey(day) {
    return `${year}-${String(monthIndex + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
  }

  function moveMonth(direction) {
    setMonth(new Date(year, monthIndex + direction, 1))
  }

  return (
    <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-slate-800">
            Calendrier médical
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Sélectionnez une journée pour consulter son agenda.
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
          const selected = selectedDay === key

          return (
            <button key={key}
              aria-pressed={selected}
              onClick={() => onSelect(key)}
              className={`min-h-12 rounded-lg border p-3 text-center transition ${
                selected
                  ? 'border-teal-700 bg-teal-700 text-white'
                  : 'border-slate-100 bg-slate-50 hover:bg-teal-50'
              }`}>
              {day}
            </button>
          )
        })}
      </div>
    </section>
  )
}
