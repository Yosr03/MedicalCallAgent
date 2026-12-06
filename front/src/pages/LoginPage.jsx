import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ScanHeart, LockKeyhole, UserRound,
  Eye, EyeOff, ArrowLeft, ShieldCheck
} from 'lucide-react'

export default function LoginPage() {
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function login(event) {
    event.preventDefault()
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/auth/login', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      })

      if (response.status === 401) {
        setError('Identifiant ou mot de passe incorrect.')
        return
      }

      if (!response.ok) {
        throw new Error('Authentication unavailable')
      }

      setPassword('')
      navigate('/secretariat', { replace: true })

    } catch {
      setError('Service indisponible. Veuillez reessayer.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">

      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-8 py-5">
        <Link to="/" className="flex items-center gap-3 text-teal-800">
          <ScanHeart size={34} />
          <span className="text-2xl font-bold">imago santé.</span>
        </Link>

        <Link to="/" className="flex items-center gap-2 text-sm text-teal-700">
          <ArrowLeft size={18} />
          Retour au site
        </Link>
      </header>

      <main className="flex flex-1 items-center justify-center p-6">

        <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">

          <div className="mb-7 text-center">
            <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
              <ShieldCheck size={32} />
            </div>

            <h1 className="text-2xl font-bold text-slate-800">
              Espace professionnel
            </h1>

            <p className="mt-3 text-sm text-slate-500">
              Connectez-vous pour accéder à votre espace secrétariat.
            </p>
          </div>

          <form onSubmit={login} className="space-y-5">

            <div>
              <label htmlFor="username" className="mb-2 block text-sm font-semibold">
                Identifiant
              </label>

              <div className="flex items-center gap-3 rounded-lg border border-slate-300 px-4">
                <UserRound size={19} className="text-slate-400" />
                <input
                  id="username"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                  autoComplete="username"
                  required
                  className="w-full bg-transparent py-3 outline-none"
                  placeholder="Votre identifiant"
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="mb-2 block text-sm font-semibold">
                Mot de passe
              </label>

              <div className="flex items-center gap-3 rounded-lg border border-slate-300 px-4">
                <LockKeyhole size={19} className="text-slate-400" />

                <input
                  id="password"
                  type={visible ? 'text' : 'password'}
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  autoComplete="current-password"
                  required
                  className="min-w-0 flex-1 bg-transparent py-3 outline-none"
                  placeholder="Votre mot de passe"
                />

                <button
                  type="button"
                  aria-label={visible ? 'Masquer' : 'Afficher'}
                  onClick={() => setVisible(!visible)}
                >
                  {visible ? <EyeOff size={19} /> : <Eye size={19} />}
                </button>
              </div>
            </div>

            {error && (
              <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-teal-700 py-3 font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
            >
              {loading ? 'Connexion en cours...' : 'Se connecter'}
            </button>

          </form>

          <p className="mt-6 text-center text-xs text-slate-400">
            Accès réservé au personnel autorisé.
          </p>
        </div>
      </main>

      <footer className="p-5 text-center text-sm text-slate-400">
        Imago Santé — Espace professionnel
      </footer>
    </div>
  )
}
