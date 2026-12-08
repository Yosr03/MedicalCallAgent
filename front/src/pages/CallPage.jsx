import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowLeft, PhoneCall, PhoneOff, Mic,
  Headset, LoaderCircle, CheckCircle2,
  AlertCircle
} from 'lucide-react'

import {
  startCall, sendAudio, endCall
} from '../services/callApi'

import {
  createRecorder, playResponse, stopResponse
} from '../services/audioRecorder'

import { createSpeechDetector } from '../services/speechDetector'

export default function CallPage() {
  const [status, setStatus] = useState('idle')
  const [seconds, setSeconds] = useState(0)
  const [error, setError] = useState('')
  const [booked, setBooked] = useState(false)

  const ringtoneRef = useRef(null)

  function startRingtone() {
    stopRingtone()
    const audio = new Audio('/ringback.wav')
    audio.loop = true
    audio.volume = 0.35
    ringtoneRef.current = audio
    audio.play().catch(() => {})
  }

  function stopRingtone() {
    if (ringtoneRef.current) {
      ringtoneRef.current.pause()
      ringtoneRef.current.currentTime = 0
      ringtoneRef.current = null
    }
  }

  const callRef = useRef(null)
  const recorderRef = useRef(null)
  const detectorRef = useRef(null)
  const startedAt = useRef(null)
  const mounted = useRef(true)
  const busy = useRef(false)
  const cancelled = useRef(false)

  const active = !['idle', 'ended'].includes(status)

  useEffect(() => {
    mounted.current = true

    const timer = setInterval(() => {
      if (startedAt.current) {
        setSeconds(Math.floor(
          (Date.now() - startedAt.current) / 1000
        ))
      }
    }, 1000)

    return () => {
      mounted.current = false
      cancelled.current = true
      stopResponse()
      stopRingtone()
      clearInterval(timer)
      detectorRef.current?.close().catch(() => {})
      recorderRef.current?.close()

      if (callRef.current) {
        endCall(callRef.current).catch(() => {})
      }
    }
  }, [])

  async function handleResponse(result) {
    if (!mounted.current || cancelled.current) return

    setStatus('speaking')

    try {
      await playResponse(result.audio_base64)

      if (!mounted.current || cancelled.current) return

      if (!result.audio_base64) {
        setError('La réponse audio est indisponible.')
      }
    } catch {
      setError('Impossible de lire la réponse audio.')
    }

    if (!mounted.current || cancelled.current) return

    if (result.booking_completed) {
      setBooked(true)
    }

    if (result.status === 'call_ended') {
      await detectorRef.current?.close().catch(() => {})
      detectorRef.current = null
      recorderRef.current?.close()
      recorderRef.current = null

      if (callRef.current) {
        await endCall(callRef.current)
        callRef.current = null
      }

      startedAt.current = null
      setStatus('ended')
    } else if (
      result.status === 'appointment_booked'
    ) {
      setBooked(true)
      await startAutomaticListening()
    } else if (
      result.status === 'human_handoff_requested'
      || result.status === 'emergency_handoff'
      || result.status === 'human_handoff'
    ) {
      setStatus('handoff')

      // Simulated transfer only; no real telephony connection.
      const transferCallId = callRef.current

      detectorRef.current?.stop()
      startRingtone()

      setTimeout(() => {
        if (
          mounted.current &&
          !cancelled.current &&
          callRef.current === transferCallId
        ) {
          stopRingtone()
          hangUp()
        }
      }, 5000)
    } else {
      await startAutomaticListening()
    }
  }

  async function startAutomaticListening() {
    if (!mounted.current || cancelled.current || !callRef.current) return

    try {
      recorderRef.current.start()
      setStatus('recording')
      await detectorRef.current.start()
    } catch {
      detectorRef.current?.stop()
      setError('Impossible de reprendre l\u2019ecoute.')
      setStatus('failed')
    }
  }

  async function connect() {
    if (busy.current) return
    cancelled.current = false

    busy.current = true
    setError('')
    setBooked(false)
    setSeconds(0)
    setStatus('connecting')
    startRingtone()

    try {
      const recorder = await createRecorder()

      if (!mounted.current || cancelled.current) {
        recorder.close()
        return
      }

      recorderRef.current = recorder
      detectorRef.current = createSpeechDetector(
        recorder.stream,
        () => {
          submitRecording(true)
        }
      )

      const result = await startCall('fr')
      stopRingtone()

      if (!mounted.current || cancelled.current) {
        await endCall(result.call_id)
        return
      }

      callRef.current = result.call_id
      startedAt.current = Date.now()

      await handleResponse(result)

    } catch {
      if (cancelled.current) return
      stopRingtone()
      await detectorRef.current?.close().catch(() => {})
      detectorRef.current = null
      recorderRef.current?.close()
      recorderRef.current = null

      setError(
        'Connexion impossible. Vérifiez le microphone et le serveur.'
      )

      setStatus('idle')
    } finally {
      if (cancelled.current && callRef.current) {
        try {
          await endCall(callRef.current)
          callRef.current = null
        } catch {
          if (mounted.current) {
            setError('Fermeture serveur non confirmee.')
            setStatus('failed')
          }
        }
      }
      busy.current = false
    }
  }

  function beginRecording() {
    if (busy.current || status !== 'ready') return

    try {
      setError('')
      recorderRef.current.start()
      setStatus('recording')
    } catch {
      setError('Impossible de démarrer le microphone.')
    }
  }

  async function submitRecording(automatic = false) {
    if (busy.current || cancelled.current || !callRef.current) return
    if (!automatic && status !== 'recording') return

    detectorRef.current?.stop()

    busy.current = true
    setStatus('processing')

    try {
      const wav = await recorderRef.current.stop()
      if (cancelled.current) return

      const result = await sendAudio(callRef.current, wav)
      if (cancelled.current) return

      await handleResponse(result)

    } catch {
      if (cancelled.current) return
      setError(
        'Le traitement a échoué. Terminez cet appel et réessayez.'
      )
      setStatus('failed')
    } finally {
      if (cancelled.current && callRef.current) {
        try {
          await endCall(callRef.current)
          callRef.current = null
        } catch {
          if (mounted.current) {
            setError('Fermeture serveur non confirmee.')
            setStatus('failed')
          }
        }
      }
      busy.current = false
    }
  }

  async function hangUp() {
    if (cancelled.current && busy.current) return

    cancelled.current = true
    stopResponse()

    const wasBusy = busy.current
    busy.current = true

    stopRingtone()
    startedAt.current = null

    setError('')
    setStatus('ended')

    const detector = detectorRef.current
    const recorder = recorderRef.current

    detectorRef.current = null
    recorderRef.current = null

    try {
      detector?.stop()
      recorder?.close()
      detector?.close().catch(() => {})
    } catch {
      // Local cleanup must not block session closure.
    }

    if (wasBusy) return

    try {
      if (callRef.current) {
        await endCall(callRef.current)
        callRef.current = null
      }
    } catch {
      setError('Fermeture serveur non confirmee. Reessayez.')
      setStatus('failed')
    } finally {
      busy.current = false
    }
  }

  const labels = {
    idle: 'Accueil téléphonique',
    connecting: 'Appel en cours...',
    ready: 'À votre écoute',
    recording: 'Nous vous écoutons...',
    processing: 'Traitement de votre demande...',
    speaking: 'Votre interlocuteur vous répond',
    handoff: 'Assistance humaine nécessaire',
    completed: 'Rendez-vous confirmé',
    failed: 'Appel interrompu',
    ended: 'Appel terminé'
  }

  const duration =
    String(Math.floor(seconds / 60)).padStart(2, '0')
    + ':'
    + String(seconds % 60).padStart(2, '0')

  const locked = [
    'connecting', 'processing', 'speaking'
  ].includes(status)

  return (
    <main className="min-h-screen bg-gradient-to-br from-teal-50 to-slate-100 px-6 py-8">

      <div className="mx-auto max-w-5xl">

        {!active && (
          <Link to="/" className="inline-flex items-center gap-2 font-medium text-teal-800">
            <ArrowLeft size={20} />
            Retour au centre
          </Link>
        )}

        <section className="mx-auto mt-10 max-w-xl rounded-3xl border border-slate-200 bg-white px-8 py-12 text-center shadow-xl shadow-teal-900/5">

          <div className="mx-auto flex h-28 w-28 items-center justify-center rounded-full bg-teal-50 text-teal-700">
            <Headset size={52} strokeWidth={1.5} />
          </div>

          <h1 className="mt-6 text-4xl font-bold text-slate-800">
            Imago Santé
          </h1>

          <p className="mt-2 text-slate-500">
            Secrétariat médical
          </p>

          <div className="mt-7 flex items-center justify-center gap-2 text-teal-700">
            {locked ? (
              <LoaderCircle className="animate-spin" size={19} />
            ) : (
              <span className="h-2.5 w-2.5 rounded-full bg-teal-500" />
            )}

            <span className="font-medium">
              {labels[status]}
            </span>
          </div>

          <div className="mt-5 font-mono text-4xl font-semibold text-slate-800">
            {duration}
          </div>

          <div className="my-8 flex h-16 items-center justify-center gap-1.5">
            {[12,24,18,40,28,52,35,60,44,26,52,35,24,18,12].map((h,i) => (
              <span
                key={i}
                className={`w-1.5 rounded-full ${
                  ['recording','speaking'].includes(status)
                    ? 'animate-pulse bg-teal-500'
                    : 'bg-slate-200'
                }`}
                style={{
                  height: h,
                  animationDelay: `${i * 65}ms`
                }}
              />
            ))}
          </div>

          {error && (
            <div role="alert" className="mb-5 flex items-center gap-3 rounded-xl bg-red-50 p-4 text-left text-red-700">
              <AlertCircle size={22} className="shrink-0" />
              {error}
            </div>
          )}

          {booked && (
            <div className="mb-5 flex items-center justify-center gap-2 font-medium text-teal-700">
              <CheckCircle2 size={22} />
              Votre rendez-vous est enregistré
            </div>
          )}

          {!active ? (
            <>


              <button
                onClick={connect}
                className="inline-flex items-center gap-3 rounded-full bg-teal-700 px-8 py-4 text-lg font-semibold text-white hover:bg-teal-800"
              >
                <PhoneCall size={23} />
                Appeler le centre
              </button>
            </>
          ) : (
            <div className="flex justify-center gap-10">

              <div>
                <button
                  aria-label={status === 'recording' ? 'Envoyer la réponse' : 'Parler'}
                  disabled={!['ready','recording'].includes(status)}
                  onClick={status === 'recording' ? () => submitRecording() : beginRecording}
                  className={`rounded-full p-6 text-white transition disabled:opacity-30 ${
                    status === 'recording'
                      ? 'animate-pulse bg-teal-600'
                      : 'bg-teal-800'
                  }`}
                >
                  <Mic size={28} />
                </button>

                <p className="mt-3 text-sm font-medium">
                  {status === 'recording' ? 'Terminer ma phrase' : 'Parler'}
                </p>
              </div>

              <div>
                <button
                  aria-label="Raccrocher"
                  onClick={hangUp}
                  className="rounded-full bg-red-500 p-6 text-white hover:bg-red-600 disabled:opacity-30"
                >
                  <PhoneOff size={28} />
                </button>

                <p className="mt-3 text-sm font-medium">
                  Raccrocher
                </p>
              </div>

            </div>
          )}

        </section>

        <p className="mt-8 text-center text-sm text-slate-500">
          Imago Santé · Accueil et prise de rendez-vous
        </p>

      </div>
    </main>
  )
}
