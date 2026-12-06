import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'

export default function ProtectedRoute({ children }) {
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    const controller = new AbortController()

    fetch('/api/auth/me', {
      credentials: 'same-origin',
      cache: 'no-store',
      signal: controller.signal
    })
      .then(response => {
        if (response.status === 401) {
          setStatus('unauthorized')
        } else if (response.ok) {
          setStatus('authorized')
        } else {
          setStatus('error')
        }
      })
      .catch(error => {
        if (error.name !== 'AbortError') setStatus('error')
      })

    return () => controller.abort()
  }, [])

  if (status === 'loading') {
    return (
      <div className="flex min-h-screen items-center justify-center text-teal-700">
        Vérification de la session...
      </div>
    )
  }

  if (status === 'unauthorized') {
    return <Navigate to="/connexion" replace />
  }

  if (status === 'error') {
    return (
      <div className="flex min-h-screen items-center justify-center">
        Service indisponible. Veuillez actualiser la page.
      </div>
    )
  }

  return children
}
