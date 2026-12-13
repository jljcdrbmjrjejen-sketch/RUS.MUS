"""Синтез демо-аудио для треков «Резонанса».

Никаких внешних файлов и сервисов: короткое превью генерируется на сервере
детерминированно для каждого трека и отдаётся как WAV.
"""

import io
import math
import random
import wave
from array import array
from functools import lru_cache

SAMPLE_RATE = 16000
PREVIEW_SECONDS = 24


def _add_tone(buf, start, duration, freq, amp, attack=0.01, release=0.15,
              decay=0.0, harmonic=0.0):
    """Добавляет синусоидальный тон с огибающей в буфер."""
    n = len(buf)
    if start >= n:
        return
    count = min(int(duration * SAMPLE_RATE), n - start)
    phase = 0.0
    phase2 = 0.0
    inc = 2.0 * math.pi * freq / SAMPLE_RATE
    for i in range(count):
        t = i / SAMPLE_RATE
        env = min(1.0, t / attack) if attack else 1.0
        if release and t > duration - release:
            env *= max(0.0, (duration - t) / release)
        if decay:
            env *= math.exp(-t * decay)
        value = math.sin(phase)
        if harmonic:
            value += harmonic * math.sin(phase2)
        buf[start + i] += value * env * amp
        phase += inc
        phase2 += inc * 2.0


def _add_kick(buf, start, amp=0.22):
    n = len(buf)
    if start >= n:
        return
    count = min(int(0.26 * SAMPLE_RATE), n - start)
    phase = 0.0
    for i in range(count):
        t = i / SAMPLE_RATE
        freq = 92.0 * math.exp(-t * 16.0) + 36.0
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        buf[start + i] += math.sin(phase) * math.exp(-t * 13.0) * amp


def _add_hat(buf, start, rnd, amp=0.025):
    n = len(buf)
    if start >= n:
        return
    count = min(int(0.055 * SAMPLE_RATE), n - start)
    for i in range(count):
        env = math.exp(-i / (0.018 * SAMPLE_RATE))
        buf[start + i] += (rnd.random() * 2.0 - 1.0) * env * amp


@lru_cache(maxsize=64)
def generate_preview(seed: int, seconds: int = PREVIEW_SECONDS) -> bytes:
    """Возвращает WAV-байты детерминированного превью для заданного seed."""
    rnd = random.Random(seed)
    total = int(seconds * SAMPLE_RATE)
    buf = array("d", [0.0]) * total

    bpm = rnd.choice([72, 76, 80, 84])
    beat = 60.0 / bpm
    root_midi = rnd.choice([45, 47, 48, 50, 52])
    root = 440.0 * (2.0 ** ((root_midi - 69) / 12.0))
    progression = rnd.choice([[0, 5, -3, 7], [0, -3, 5, 2], [0, 7, 3, -2]])
    scale = [0, 3, 5, 7, 10, 12]
    chord_len = 8 * beat

    # Пэды и бас по аккордовой сетке.
    for chord_index, offset in enumerate(progression):
        chord_root = root * (2.0 ** (offset / 12.0))
        start = int(chord_index * chord_len * SAMPLE_RATE)
        for interval in (0, 3, 7, 10):
            _add_tone(buf, start, chord_len, chord_root * 2.0 * (2.0 ** (interval / 12.0)),
                      0.045, attack=0.9, release=1.2)
        for b in range(8):
            if b % 2 == 0:
                _add_tone(buf, int((chord_index * chord_len + b * beat) * SAMPLE_RATE),
                          beat * 1.6, chord_root / 2.0, 0.17,
                          attack=0.008, release=0.12, decay=2.6, harmonic=0.3)

    # Мелодия и лёгкая перкуссия.
    total_beats = int(seconds / beat)
    for b in range(total_beats):
        chord_offset = progression[(b // 8) % len(progression)]
        chord_root = root * (2.0 ** (chord_offset / 12.0)) * 2.0
        if rnd.random() < 0.62:
            note = chord_root * (2.0 ** (rnd.choice(scale) / 12.0))
            _add_tone(buf, int(b * beat * SAMPLE_RATE), beat * 0.9, note, 0.055,
                      attack=0.012, release=0.25, decay=3.4, harmonic=0.22)
        if b % 4 == 0:
            _add_kick(buf, int(b * beat * SAMPLE_RATE))
        if b % 2 == 1 and rnd.random() < 0.45:
            _add_hat(buf, int(b * beat * SAMPLE_RATE), rnd)

    # Плавное появление и затухание.
    fade_in = int(1.6 * SAMPLE_RATE)
    fade_out = int(3.0 * SAMPLE_RATE)
    for i in range(min(fade_in, total)):
        buf[i] *= i / fade_in
    for i in range(min(fade_out, total)):
        buf[total - 1 - i] *= i / fade_out

    peak = max(1e-9, max(abs(x) for x in buf))
    gain = 0.82 / peak
    pcm = array("h", (int(max(-1.0, min(1.0, x * gain)) * 32767) for x in buf))

    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())
    return out.getvalue()
