import { BrowserRouter, Routes, Route } from 'react-router-dom'
import HomePage from './pages/HomePage'
import CallPage from './pages/CallPage'
import SecretariatPage from './pages/SecretariatPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/appel" element={<CallPage />} />
        <Route path="/secretariat" element={<SecretariatPage />} />
      </Routes>
    </BrowserRouter>
  )
}
