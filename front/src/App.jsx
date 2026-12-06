import { BrowserRouter, Routes, Route } from 'react-router-dom'
import HomePage from './pages/HomePage'
import CallPage from './pages/CallPage'
import SecretariatPage from './pages/SecretariatPage'
import LoginPage from './pages/LoginPage'
import ProtectedRoute from './components/ProtectedRoute'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/appel" element={<CallPage />} />
        <Route path="/connexion" element={<LoginPage />} />
        <Route
          path="/secretariat"
          element={
            <ProtectedRoute>
              <SecretariatPage />
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}
