export function createSpeechDetector(stream, onSpeechEnd, options = {}) {
  const {
    threshold = 0.018,
    silenceMs = 1100,
    minSpeechMs = 250,
    maxDurationMs = 20000
  } = options

  const context = new AudioContext()
  const source = context.createMediaStreamSource(stream)
  const analyser = context.createAnalyser()

  analyser.fftSize = 1024
  source.connect(analyser)

  const samples = new Float32Array(analyser.fftSize)

  let running = false
  let frame = null
  let startedAt = 0
  let lastSpeech = 0
  let speechDuration = 0
  let previousTime = 0
  let speechDetected = false

  function stop() {
    running = false

    if (frame !== null) {
      cancelAnimationFrame(frame)
      frame = null
    }
  }

  function tick(now) {
    if (!running) return

    analyser.getFloatTimeDomainData(samples)

    let energy = 0

    for (const sample of samples) {
      energy += sample * sample
    }

    const rms = Math.sqrt(energy / samples.length)
    const elapsed = previousTime
      ? Math.min(now - previousTime, 100)
      : 0

    previousTime = now

    if (rms >= threshold) {
      speechDuration += elapsed
      lastSpeech = now

      if (speechDuration >= minSpeechMs) {
        speechDetected = true
      }
    }

    const speechEnded =
      speechDetected &&
      now - lastSpeech >= silenceMs

    const timeout =
      now - startedAt >= maxDurationMs

    if (speechEnded || timeout) {
      stop()

      onSpeechEnd({
        reason: speechEnded ? 'silence' : 'timeout',
        speechDetected
      })

      return
    }

    frame = requestAnimationFrame(tick)
  }

  return {
    async start() {
      stop()

      await context.resume()

      startedAt = performance.now()
      lastSpeech = startedAt
      previousTime = 0
      speechDuration = 0
      speechDetected = false
      running = true

      frame = requestAnimationFrame(tick)
    },

    stop,

    async close() {
      stop()
      source.disconnect()
      analyser.disconnect()

      if (context.state !== 'closed') {
        await context.close()
      }
    }
  }
}
