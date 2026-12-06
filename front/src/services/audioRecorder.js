export async function convertToWav(blob) {
  const context = new AudioContext()

  try {
    const buffer = await context.decodeAudioData(
      await blob.arrayBuffer()
    )

    const offline = new OfflineAudioContext(
      1,
      Math.ceil(buffer.duration * 16000),
      16000
    )

    const source = offline.createBufferSource()
    source.buffer = buffer
    source.connect(offline.destination)
    source.start()

    const rendered = await offline.startRendering()
    const samples = rendered.getChannelData(0)

    const wav = new ArrayBuffer(44 + samples.length * 2)
    const view = new DataView(wav)

    function writeString(offset, text) {
      for (let i = 0; i < text.length; i++) {
        view.setUint8(offset + i, text.charCodeAt(i))
      }
    }

    writeString(0, 'RIFF')
    view.setUint32(4, 36 + samples.length * 2, true)
    writeString(8, 'WAVE')
    writeString(12, 'fmt ')
    view.setUint32(16, 16, true)
    view.setUint16(20, 1, true)
    view.setUint16(22, 1, true)
    view.setUint32(24, 16000, true)
    view.setUint32(28, 32000, true)
    view.setUint16(32, 2, true)
    view.setUint16(34, 16, true)
    writeString(36, 'data')
    view.setUint32(40, samples.length * 2, true)

    for (let i = 0; i < samples.length; i++) {
      const sample = Math.max(-1, Math.min(1, samples[i]))

      view.setInt16(
        44 + i * 2,
        sample < 0 ? sample * 32768 : sample * 32767,
        true
      )
    }

    return new Blob([wav], { type: 'audio/wav' })

  } finally {
    await context.close()
  }
}

export async function createRecorder() {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true
    }
  })

  try {
    const recorder = new MediaRecorder(stream)
    const chunks = []

    recorder.ondataavailable = event => {
      if (event.data.size > 0) {
        chunks.push(event.data)
      }
    }

    return {
      stream,

      start() {
        chunks.length = 0
        recorder.start()
      },

      stop() {
        return new Promise((resolve, reject) => {
          if (recorder.state === 'inactive') {
            reject(new Error('Recorder inactive'))
            return
          }

          recorder.onerror = () => {
            reject(new Error('Recording failed'))
          }

          recorder.onstop = async () => {
            try {
              const blob = new Blob(chunks, {
                type: recorder.mimeType
              })

              resolve(await convertToWav(blob))
            } catch (error) {
              reject(error)
            }
          }

          recorder.stop()
        })
      },

      close() {
        if (recorder.state !== 'inactive') {
          recorder.stop()
        }

        stream.getTracks().forEach(track => track.stop())
      }
    }
  } catch (error) {
    stream.getTracks().forEach(track => track.stop())
    throw error
  }
}

let activePlayback = null

export function stopResponse() {
  activePlayback?.cancel()
}

export async function playResponse(base64) {
  if (!base64) return

  stopResponse()

  const audio = new Audio(`data:audio/wav;base64,${base64}`)

  await new Promise((resolve, reject) => {
    let finished = false

    function finish(error = null) {
      if (finished) return
      finished = true

      audio.onended = null
      audio.onerror = null

      if (activePlayback?.audio === audio) {
        activePlayback = null
      }

      if (error) reject(error)
      else resolve()
    }

    activePlayback = {
      audio,
      cancel() {
        audio.pause()
        finish()
      }
    }

    audio.onended = () => finish()

    audio.onerror = () => {
      finish(new Error('Audio playback failed'))
    }

    audio.play().catch(error => finish(error))
  })
}
