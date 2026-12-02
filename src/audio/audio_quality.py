import numpy as np
import soundfile as sf


def assess_audio_quality(audio_path):

    def failure(reason):
        return {
            "status": "unusable",
            "reason": reason,
            "accepted": False
        }

    try:
        audio, sample_rate = sf.read(
            str(audio_path),
            dtype="float32",
            always_2d=True
        )
    except Exception:
        return failure("audio_read_error")

    if sample_rate <= 0 or audio.size == 0:
        return failure("empty_audio")

    if not np.isfinite(audio).all():
        return failure("invalid_samples")

    duration = len(audio) / sample_rate

    peak = float(np.max(np.abs(audio)))

    clipping = float(
        np.mean(np.abs(audio) >= 0.99)
    )

    mono = audio.mean(axis=1)

    rms = float(np.sqrt(np.mean(mono ** 2)))

    frame_size = max(1, int(sample_rate * 0.025))
    frame_count = len(mono) // frame_size

    snr_db = None

    if frame_count >= 10:

        frames = mono[
            :frame_count * frame_size
        ].reshape(frame_count, frame_size)

        powers = np.mean(frames ** 2, axis=1)

        noise_power = float(
            np.percentile(powers, 20)
        )

        total_power = float(
            np.percentile(powers, 90)
        )

        if noise_power > 1e-10:
            signal_power = max(
                total_power - noise_power,
                1e-10
            )

            snr_db = float(
                10 * np.log10(
                    signal_power / noise_power
                )
            )

    reasons = []

    if duration < 0.3:
        reasons.append("too_short")

    if duration > 60:
        reasons.append("too_long")

    if sample_rate < 8000:
        reasons.append("low_sample_rate")

    if rms < 0.003:
        reasons.append("silence_or_low_volume")

    if clipping > 0.05:
        reasons.append("excessive_clipping")

    if snr_db is not None and snr_db < 5:
        reasons.append("low_estimated_snr")

    return {
        "status": "degraded" if reasons else "accepted",
        "accepted": not reasons,
        "reasons": reasons,
        "duration_seconds": round(duration, 3),
        "sample_rate": sample_rate,
        "peak": round(peak, 4),
        "rms": round(rms, 6),
        "clipping_ratio": round(clipping, 4),
        "estimated_snr_db": (
            round(snr_db, 2)
            if snr_db is not None else None
        ),
        "snr_method": "frame_energy_percentiles"
    }
