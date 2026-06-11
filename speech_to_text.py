"""Transcribe recorded slide audio into captions."""

from __future__ import annotations

import os
import tempfile
import wave
from dataclasses import dataclass, field

import numpy as np


@dataclass
class WordTiming:
    text: str
    start: float
    duration: float

    @property
    def end(self) -> float:
        return self.start + self.duration


@dataclass
class TranscriptionResult:
    text: str
    words: list[WordTiming] = field(default_factory=list)
    duration: float = 0.0
    engine: str = ""

    def word_index_at(self, time_sec: float) -> int:
        if self.words:
            for i, word in enumerate(self.words):
                if word.start <= time_sec < word.end:
                    return i
            if time_sec >= self.words[-1].end:
                return len(self.words) - 1
            return 0
        words = self.text.split()
        if not words or self.duration <= 0:
            return -1
        progress = min(1.0, max(0.0, time_sec / self.duration))
        return min(len(words) - 1, int(len(words) * progress))


def audio_duration(path: str) -> float:
    try:
        import wave

        if path.lower().endswith(".wav"):
            with wave.open(path, "rb") as wf:
                rate = wf.getframerate() or 1
                return wf.getnframes() / rate
    except Exception:
        pass
    try:
        from moviepy import AudioFileClip

        clip = AudioFileClip(path)
        duration = float(clip.duration or 0)
        clip.close()
        return duration
    except Exception:
        return 0.0


def _stt_source_path(path: str) -> str:
    from slide_voice import raw_audio_path

    raw = raw_audio_path(path)
    if os.path.exists(raw) and os.path.getsize(raw) > 44:
        return raw
    return path


def _prepare_stt_audio(path: str) -> tuple[str, bool]:
    """Level and resample audio for cloud STT. Returns (path, is_temp)."""
    with wave.open(path, "rb") as wf:
        channels = wf.getnchannels()
        rate = wf.getframerate() or 44100
        sample_width = wf.getsampwidth()
        frames = wf.readframes(wf.getnframes())
    if sample_width != 2:
        return path, False

    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak > 0:
        target_peak = 16000.0
        if peak < target_peak:
            samples = np.clip(samples * min(6.0, target_peak / peak), -32767, 32767)
        elif peak > 30000:
            samples = np.clip(samples * (28000.0 / peak), -32767, 32767)

    target_rate = 16000
    if rate != target_rate and len(samples) > 1:
        indices = np.linspace(0, len(samples) - 1, int(len(samples) * target_rate / rate)).astype(np.int64)
        samples = samples[indices]

    fd, tmp_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    with wave.open(tmp_path, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(target_rate)
        out.writeframes(samples.astype(np.int16).tobytes())
    return tmp_path, True


def _google_languages(language: str) -> list[str]:
    langs = [language]
    for code in ("en-US", "en-GB", "en"):
        if code not in langs:
            langs.append(code)
    return langs


def _recognize_google_audio(recognizer, audio, languages: list[str]) -> tuple[str, str] | None:
    import speech_recognition as sr

    last_error: Exception | None = None
    for lang in languages:
        try:
            return recognizer.recognize_google(audio, language=lang), lang
        except sr.UnknownValueError as exc:
            last_error = exc
            print(f"VOICE_DEBUG: Google Speech could not understand the audio ({lang})")
        except sr.RequestError as exc:
            print(f"VOICE_DEBUG: Google Speech request failed ({lang}): {exc}")
            return None
        except Exception as exc:
            print(f"VOICE_DEBUG: Google Speech transcription failed ({lang}): {exc}")
            return None
    if isinstance(last_error, sr.RequestError):
        return None
    return None


def _transcribe_speech_recognition(path: str, language: str = "en-GB") -> TranscriptionResult | None:
    try:
        import speech_recognition as sr
    except ImportError as exc:
        print(f"VOICE_DEBUG: SpeechRecognition package not available: {exc}")
        return None

    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    languages = _google_languages(language)
    stt_path, is_temp = _prepare_stt_audio(path)
    text = ""
    used_lang = language
    try:
        with sr.AudioFile(stt_path) as source:
            file_duration = float(source.DURATION or 0.0)
            audio = recognizer.record(source)
        match = _recognize_google_audio(recognizer, audio, languages)
        if match:
            text, used_lang = match

        if not text and file_duration > 4.0:
            print("VOICE_DEBUG: Trying Google Speech in short chunks...")
            parts: list[str] = []
            offset = 0.0
            chunk = 4.0
            while offset < file_duration:
                with sr.AudioFile(stt_path) as chunk_source:
                    segment = recognizer.record(
                        chunk_source,
                        duration=min(chunk, file_duration - offset),
                        offset=offset,
                    )
                match = _recognize_google_audio(recognizer, segment, languages)
                if match:
                    parts.append(match[0])
                offset += chunk
            text = " ".join(parts).strip()

        if not text:
            return None
    finally:
        if is_temp:
            try:
                os.remove(stt_path)
            except OSError:
                pass

    duration = audio_duration(path)
    return TranscriptionResult(text=text, duration=duration, engine=f"Google Speech ({used_lang})")


def _transcribe_offline(path: str) -> TranscriptionResult | None:
    from offline_stt import transcribe_wav

    stt_path, is_temp = _prepare_stt_audio(path)
    try:
        result = transcribe_wav(stt_path)
    finally:
        if is_temp:
            try:
                os.remove(stt_path)
            except OSError:
                pass
    if not result:
        return None
    text, words = result
    word_timings: list[WordTiming] = []
    for entry in words:
        token = str(entry.get("word", "")).strip()
        if not token:
            continue
        start = float(entry.get("start") or 0.0)
        end = float(entry.get("end") or start)
        word_timings.append(
            WordTiming(
                text=token,
                start=start,
                duration=max(0.05, end - start),
            )
        )
    duration = audio_duration(path)
    return TranscriptionResult(
        text=text,
        words=word_timings,
        duration=duration,
        engine="Offline (Vosk)",
    )


def transcribe_audio(path: str, language: str = "en-GB") -> TranscriptionResult:
    if not path or not os.path.exists(path) or os.path.getsize(path) == 0:
        raise FileNotFoundError("No audio recording found for this slide.")

    from audio_convert import normalize_to_pcm_wav

    try:
        path = normalize_to_pcm_wav(path)
    except Exception as exc:
        raise RuntimeError(f"Could not read the recording file: {exc}") from exc

    stt_path = _stt_source_path(path)
    duration = float(audio_duration(stt_path) or 0.0)
    if duration < 0.5:
        raise RuntimeError(
            "The recording is too short to transcribe. Speak for at least 2–3 seconds and try again."
        )

    result = _transcribe_speech_recognition(stt_path, language=language)
    if result and result.text:
        return result

    print("VOICE_DEBUG: Google Speech failed — trying offline Vosk model")
    result = _transcribe_offline(stt_path)
    if result and result.text:
        return result

    raise RuntimeError(
        "Could not transcribe audio. Your recording was saved, but speech-to-text could not "
        "make out any words.\n\n"
        "• Speak clearly for at least 3 seconds, closer to the microphone\n"
        "• Check your internet connection (Google Speech is tried first)\n"
        "• Reduce echo/noise gate in Settings if speech sounds chopped\n"
        "• The offline model downloads automatically on first use (~40 MB)"
    )
