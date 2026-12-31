"""Tempo and key detection, with a numpy fallback when librosa is absent."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

KEYS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# Krumhansl major/minor profiles
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def analyze_audio(path: Path) -> dict:
    path = Path(path)
    try:
        import librosa
        y, sr = librosa.load(str(path), sr=22050, mono=True)
        tempo = float(librosa.beat.tempo(y=y, sr=sr)[0])
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
        key, mode, confidence = _match_key(chroma)
        engine = "librosa"
    except Exception:
        samples, sr = _read_wav_or_ffmpeg(path)
        tempo = _estimate_tempo(samples, sr)
        chroma = _chroma(samples, sr)
        key, mode, confidence = _match_key(chroma)
        engine = "numpy"
    return {
        "path": str(path),
        "tempo_bpm": round(float(tempo), 2),
        "key": key,
        "mode": mode,
        "key_confidence": round(float(confidence), 3),
        "engine": engine,
        "click": click_template(tempo),
        "arrangement": arrangement_template(tempo),
    }


def click_template(bpm: float, bars: int = 8, beats: int = 4) -> dict:
    bpm = max(40.0, float(bpm or 120.0))
    beat = 60.0 / bpm
    times = [round(i * beat, 4) for i in range(bars * beats)]
    return {"bpm": bpm, "beats_per_bar": beats, "bars": bars, "click_times": times}


def arrangement_template(bpm: float) -> dict:
    bar = 4 * 60.0 / max(40.0, float(bpm or 120.0))
    sections = [
        ("intro", 4), ("verse", 8), ("chorus", 8), ("verse", 8),
        ("chorus", 8), ("bridge", 8), ("chorus", 8), ("outro", 4),
    ]
    t = 0.0
    out = []
    for name, bars in sections:
        dur = bars * bar
        out.append({"name": name, "start": round(t, 3), "end": round(t + dur, 3), "bars": bars})
        t += dur
    return {"bpm": bpm, "sections": out}


def write_analysis(song_dir: Path, result: dict) -> Path:
    path = Path(song_dir) / "analysis.json"
    path.write_text(json.dumps(result, indent=2))
    return path


def _match_key(chroma: np.ndarray) -> tuple[str, str, float]:
    chroma = np.asarray(chroma, dtype=np.float64)
    if chroma.sum() <= 0:
        return "C", "major", 0.0
    chroma = chroma / (np.linalg.norm(chroma) + 1e-9)
    best = ("C", "major", -1.0)
    for i, name in enumerate(KEYS):
        maj = np.corrcoef(chroma, np.roll(MAJOR, i))[0, 1]
        minor = np.corrcoef(chroma, np.roll(MINOR, i))[0, 1]
        if maj > best[2]:
            best = (name, "major", float(maj))
        if minor > best[2]:
            best = (name, "minor", float(minor))
    return best


def _estimate_tempo(samples: np.ndarray, sr: int) -> float:
    if samples.size < sr:
        return 120.0
    hop = 512
    env = []
    for i in range(0, len(samples) - hop, hop):
        env.append(float(np.sqrt(np.mean(samples[i:i + hop] ** 2))))
    env = np.asarray(env)
    env = env - env.mean()
    if env.size < 8:
        return 120.0
    corr = np.correlate(env, env, mode="full")[len(env) - 1:]
    min_lag = int((60.0 / 180.0) * sr / hop)
    max_lag = int((60.0 / 60.0) * sr / hop)
    max_lag = min(max_lag, len(corr) - 1)
    min_lag = max(1, min_lag)
    if max_lag <= min_lag:
        return 120.0
    lag = int(np.argmax(corr[min_lag:max_lag]) + min_lag)
    bpm = 60.0 * sr / (lag * hop)
    return float(np.clip(bpm, 60.0, 180.0))


def _chroma(samples: np.ndarray, sr: int) -> np.ndarray:
    n = min(len(samples), sr * 8)
    window = samples[:n] * np.hanning(n)
    spec = np.abs(np.fft.rfft(window))
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    chroma = np.zeros(12)
    for freq, mag in zip(freqs, spec):
        if freq < 50 or freq > 2000:
            continue
        midi = 69 + 12 * np.log2(freq / 440.0)
        chroma[int(round(midi)) % 12] += mag
    return chroma


def _read_wav_or_ffmpeg(path: Path) -> tuple[np.ndarray, int]:
    if path.suffix.lower() == ".wav":
        with wave.open(str(path), "rb") as wav:
            sr = wav.getframerate()
            n = wav.getnframes()
            raw = wav.readframes(n)
            width = wav.getsampwidth()
            ch = wav.getnchannels()
        if width == 2:
            data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
        if ch > 1:
            data = data.reshape(-1, ch).mean(axis=1)
        return data, sr
    import subprocess
    import tempfile
    tmp = Path(tempfile.mkstemp(suffix=".wav")[1])
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "22050", str(tmp)],
        check=False, capture_output=True)
    try:
        return _read_wav_or_ffmpeg(tmp)
    finally:
        tmp.unlink(missing_ok=True)
