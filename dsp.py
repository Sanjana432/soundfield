"""Compare a measured signal, reference, and windowed-sinc filter output."""

import io
import math
import wave

import numpy as np

DEMO_RATE = 8000


def example(seed=42):
    if type(seed) is not int or not 0 <= seed <= 99_999:
        raise ValueError("Choose a seed from 0 to 99,999.")
    time = np.arange(DEMO_RATE * 2) / DEMO_RATE
    clean = 0.48 * np.sin(2 * np.pi * 200 * time) + 0.24 * np.sin(2 * np.pi * 420 * time)
    noise = 0.4 * np.sin(2 * np.pi * 1600 * time) + np.random.default_rng(seed).normal(0, 0.12, time.size)
    return clean, clean + noise


def kernel(rate, cutoff, taps):
    if type(rate) is not int or not 200 <= rate <= 48_000:
        raise ValueError("Sample rate must be from 200 to 48,000 Hz.")
    if not math.isfinite(cutoff) or not 1 <= cutoff < rate / 2:
        raise ValueError("Cutoff must be at least 1 Hz and below half the sample rate.")
    if type(taps) is not int or not 9 <= taps <= 255 or taps % 2 == 0:
        raise ValueError("Choose an odd tap count from 9 to 255.")
    offset = np.arange(taps) - taps // 2
    proportion = cutoff / rate
    weights = 2 * proportion * np.sinc(2 * proportion * offset) * np.hamming(taps)
    return weights / weights.sum()


def measures(reference, observation):
    error = float(np.mean((reference - observation) ** 2))
    power = float(np.mean(reference ** 2))
    return {"rmse": math.sqrt(error), "snrDb": 10 * math.log10(power / error) if power and error else None}


def spectrum(reference, observed, output, rate):
    taper = np.hanning(len(reference))
    frequencies = np.fft.rfftfreq(len(reference), 1 / rate)
    runs = [np.abs(np.fft.rfft(series * taper)) * 2 / taper.sum() for series in (reference, observed, output)]
    bins = np.array_split(np.arange(frequencies.size), min(250, frequencies.size))
    return [[round(float(frequencies[part].mean()), 3),
             *(round(float(20 * np.log10(max(run[part].max(), 1e-5))), 3) for run in runs)] for part in bins]


def process(reference, observed, rate, cutoff, taps):
    reference = np.asarray(reference, dtype=float)
    observed = np.asarray(observed, dtype=float)
    weights = kernel(rate, cutoff, taps)
    if (reference.ndim != 1 or observed.shape != reference.shape or not taps * 2 <= reference.size <= 100_000
        or not np.isfinite(reference).all() or not np.isfinite(observed).all()
        or np.max(np.abs(reference)) > 1000 or np.max(np.abs(observed)) > 1000):
        raise ValueError("Use equal finite signal columns of twice the tap count to 100,000 samples, within ±1,000.")
    output = np.convolve(observed, weights, mode="same")
    inward = taps // 2
    interior = slice(inward, len(reference) - inward)
    finish = min(len(reference) - inward, inward + int(rate * 0.04))
    waveform = [[round((index - inward) * 1000 / rate, 4), float(reference[index]), float(observed[index]), float(output[index])]
                for index in range(inward, finish, max(1, (finish - inward) // 500))]
    report = {
        "rate": rate, "cutoff": cutoff, "taps": taps, "samplesCompared": len(reference[interior]),
        "before": measures(reference[interior], observed[interior]),
        "after": measures(reference[interior], output[interior]),
        "waveform": waveform, "spectrum": spectrum(reference[interior], observed[interior], output[interior], rate),
    }
    return report, output


def wave_bytes(samples, rate, amplitude):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(np.round(samples / max(1.0, amplitude) * 32767).astype("<i2").tobytes())
    return buffer.getvalue()
