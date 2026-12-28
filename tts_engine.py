"""Thread-safe, 100% offline Bengali TTS engine powered by Indic Tiny TTS (ONNX)."""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

# Strictly disable all outbound Hugging Face network checks at runtime.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "model"
OUTPUTS_DIR = ROOT / "outputs"
HISTORY_FILE = OUTPUTS_DIR / "history.json"

REQUIRED_MODEL_FILES = (
    "config.json",
    "onnx/text_encoder.onnx",
    "onnx/flow_decoder.onnx",
    "onnx/vocoder.onnx",
    "onnx/onnx_manifest.json",
    "indic_tiny_tts/__init__.py",
)

SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.(wav|mp3|ogg)$")
ALLOWED_VOICES = ("female", "male")
ALLOWED_FORMATS = ("wav", "mp3", "ogg")
ALLOWED_ROMANISED = ("off", "auto", "native")
MAX_TEXT_CHARS = 15000
MAX_HISTORY_ITEMS = 60

SAMPLE_TEXTS = [
    {
        "label": "শুভেচ্ছা (Greeting)",
        "text": "নমস্কার! বাংলা লোকাল ভয়েস স্টুডিওতে আপনাকে স্বাগতম। আজকের আবহাওয়া খুব সুন্দর, তাই না?",
        "romanised": "off",
    },
    {
        "label": "সংবাদ পাঠ (News)",
        "text": "আজ ১২/০৫/২০২৬ তারিখে ঢাকায় তাপমাত্রা ছিল ৩২.৫ ডিগ্রি সেলসিয়াস। আগামীকাল সকাল ১০টা ৩০ মিনিটে একটি গুরুত্বপূর্ণ বৈঠক অনুষ্ঠিত হবে।",
        "romanised": "off",
    },
    {
        "label": "গল্প (Storytelling)",
        "text": "সন্ধ্যা নামতেই নদীর পাড়ে হালকা কুয়াশা জমে উঠল। দূরে একটি নৌকার হারিকেনের আলো ধীরে ধীরে দুলছে, আর বাতাসে ভেসে আসছে মাঝির চেনা গান।",
        "romanised": "off",
    },
    {
        "label": "Bangla + English (Code-mix)",
        "text": "আজকের meeting শুরু হবে বিকাল 5 pm। দয়া করে আপনার laptop এবং 5 km দূর থেকে আসার সময় ticket সাথে রাখুন।",
        "romanised": "off",
    },
    {
        "label": "Banglish (Auto)",
        "text": "Ami aaj khub bhalo achi, apni kemon achen? Please call me at 10:30.",
        "romanised": "auto",
    },
]


class ModelNotReadyError(RuntimeError):
    """Raised when local model files are missing from ./model."""


def check_model_files(model_dir: Path = MODEL_DIR) -> list[str]:
    return [rel for rel in REQUIRED_MODEL_FILES if not (model_dir / rel).is_file()]


def get_available_formats() -> list[str]:
    if shutil.which("ffmpeg"):
        return ["wav", "mp3", "ogg"]
    return ["wav"]


def _sanitize_slug(text: str, max_len: int = 24) -> str:
    # Keep ASCII letters/digits/hyphen/underscore for universal Windows filename safety.
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return cleaned[:max_len] if cleaned else "bangla-tts"


def normalize_waveform(wav: np.ndarray, target_peak: float = 0.89, max_gain: float = 6.0) -> np.ndarray:
    """Lossless linear peak normalization to ~-1 dBFS so both voices sound clear and balanced."""
    if wav is None or len(wav) == 0:
        return wav
    peak = float(np.max(np.abs(wav)))
    if peak < 1e-4:
        return wav
    gain = min(target_peak / peak, max_gain)
    return np.clip(wav * gain, -1.0, 1.0).astype(np.float32)


def _format_warnings(raw_warnings: list[str], romanised: str) -> list[str]:
    out: list[str] = []
    for msg in dict.fromkeys(raw_warnings):
        if romanised in ("auto", "native") and "will read them as English sounds" in msg:
            continue
        out.append(msg)
    if romanised in ("auto", "native") and any("romanised_input" in m for m in out):
        out = [m for m in out if "romanised_input" not in m]
        out.append("Banglish mode converted romanised words to Bengali script. For the best pronunciation, write directly in বাংলা.")
    return out


class BengaliTTSEngine:
    """Wraps TinyTTSOnnx with per-call parameter control, format conversion, and history."""

    def __init__(self, model_dir: Path = MODEL_DIR, threads: int | None = None) -> None:
        self.model_dir = Path(model_dir)
        self.threads = threads if threads is not None else min(4, max(1, os.cpu_count() or 2))
        self._lock = threading.Lock()
        self._history_lock = threading.Lock()
        self._tts = None
        self._base_frontend: dict[str, Any] = {}
        self._base_n_timesteps = 4
        self._base_temperature = 0.667
        self._base_pause_s = 0.15
        self.available_formats = get_available_formats()
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    def load(self) -> None:
        missing = check_model_files(self.model_dir)
        if missing:
            raise ModelNotReadyError(
                f"Local model files missing in {self.model_dir}: {', '.join(missing)}. "
                "Run 'python download_model.py' once while online."
            )

        model_str = str(self.model_dir)
        if model_str not in sys.path:
            sys.path.insert(0, model_str)

        from indic_tiny_tts import TinyTTSOnnx

        t0 = time.perf_counter()
        self._tts = TinyTTSOnnx.from_pretrained(model_str, threads=self.threads)
        self._base_frontend = copy.deepcopy(self._tts.config.get("frontend") or {})
        self._base_n_timesteps = int(self._tts.n_timesteps)
        self._base_temperature = float(self._tts.temperature)
        self._base_pause_s = float(self._tts.pause_s)
        load_ms = (time.perf_counter() - t0) * 1000
        print(
            f"[TTS] Loaded indic-tiny-tts-bengali (ONNX, {self.threads} CPU threads, "
            f"{self._tts.sample_rate} Hz) in {load_ms:.0f} ms — offline mode."
        )

    @property
    def is_loaded(self) -> bool:
        return self._tts is not None

    @property
    def sample_rate(self) -> int:
        return int(self._tts.sample_rate) if self._tts else 24000

    def _apply_frontend(self, romanised: str) -> None:
        fe = copy.deepcopy(self._base_frontend)
        if romanised in ("auto", "native"):
            fe["romanised"] = romanised
        else:
            fe.pop("romanised", None)
        self._tts.set_frontend(fe)

    def get_info(self) -> dict[str, Any]:
        voices = (
            [{"id": "female", "label": "নারী কণ্ঠ (Female)", "code": self._tts.voices.get("female", "bn_F")},
             {"id": "male", "label": "পুরুষ কণ্ঠ (Male)", "code": self._tts.voices.get("male", "bn_M")}]
            if self._tts
            else [{"id": "female", "label": "নারী কণ্ঠ (Female)", "code": "bn_F"},
                  {"id": "male", "label": "পুরুষ কণ্ঠ (Male)", "code": "bn_M"}]
        )
        return {
            "ready": self.is_loaded,
            "model_id": "sulabhkatiyar/indic-tiny-tts-bengali",
            "backend": "ONNX Runtime (CPU, Offline)",
            "offline": True,
            "sample_rate": self.sample_rate,
            "threads": self.threads,
            "cpu_count": os.cpu_count() or 1,
            "voices": voices,
            "formats": self.available_formats,
            "ffmpeg_available": "mp3" in self.available_formats,
            "defaults": {
                "voice": "female",
                "speed": 1.0,
                "steps": self._base_n_timesteps,
                "temperature": round(self._base_temperature, 3),
                "pause_ms": int(round(self._base_pause_s * 1000)),
                "romanised": "off",
                "format": "mp3" if "mp3" in self.available_formats else "wav",
                "normalize_volume": True,
            },
            "limits": {"max_chars": MAX_TEXT_CHARS},
            "samples": SAMPLE_TEXTS,
        }

    def preview_text(self, text: str, romanised: str = "off") -> dict[str, Any]:
        if not self.is_loaded:
            raise ModelNotReadyError("Model is not loaded yet.")
        text = (text or "").strip()
        if not text:
            return {"normalized": "", "status": "ok", "warnings": []}
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError(f"Text is too long ({len(text)} chars). Maximum is {MAX_TEXT_CHARS}.")
        if romanised not in ALLOWED_ROMANISED:
            romanised = "off"

        with self._lock:
            self._apply_frontend(romanised)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                normalized = self._tts.normalize(text)
            status = dict(self._tts.last_input_status or {})
            warn_messages = _format_warnings([str(w.message) for w in caught], romanised)
        return {
            "normalized": normalized,
            "status": status.get("status", "ok"),
            "detected": status.get("detected"),
            "message": status.get("message", ""),
            "warnings": warn_messages,
        }

    def _convert_from_wav(self, wav_path: Path, out_path: Path, fmt: str) -> None:
        if fmt == "wav":
            return
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg is not installed; choose WAV output instead.")
        if fmt == "mp3":
            cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "192k", str(out_path)]
        elif fmt == "ogg":
            cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libopus", "-b:a", "96k", str(out_path)]
        else:
            raise ValueError(f"Unsupported format: {fmt}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0 or not out_path.is_file():
            raise RuntimeError(f"Audio conversion to {fmt.upper()} failed: {result.stderr.strip()}")

    def synthesize(
        self,
        text: str,
        *,
        voice: str = "female",
        speed: float = 1.0,
        steps: int = 4,
        temperature: float = 0.667,
        pause_ms: int = 150,
        romanised: str = "off",
        output_format: str = "wav",
        normalize_volume: bool = True,
        seed: int | None = None,
        custom_name: str = "",
    ) -> dict[str, Any]:
        if not self.is_loaded:
            raise ModelNotReadyError("Model is not loaded yet.")

        text = (text or "").strip()
        if not text:
            raise ValueError("Please enter some Bengali text to synthesize.")
        if len(text) > MAX_TEXT_CHARS:
            raise ValueError(f"Text is too long ({len(text)} chars). Maximum is {MAX_TEXT_CHARS}.")

        if voice not in ALLOWED_VOICES:
            raise ValueError(f"Voice must be one of {ALLOWED_VOICES}.")
        speed = float(speed)
        if not (0.5 <= speed <= 2.0):
            raise ValueError("Speed must be between 0.5x and 2.0x.")
        steps = int(steps)
        if not (2 <= steps <= 16):
            raise ValueError("Quality steps must be between 2 and 16.")
        temperature = float(temperature)
        if not (0.1 <= temperature <= 1.2):
            raise ValueError("Variation (temperature) must be between 0.1 and 1.2.")
        pause_ms = int(pause_ms)
        if not (0 <= pause_ms <= 1200):
            raise ValueError("Sentence pause must be between 0 ms and 1200 ms.")
        if romanised not in ALLOWED_ROMANISED:
            raise ValueError(f"Romanised mode must be one of {ALLOWED_ROMANISED}.")
        output_format = (output_format or "wav").lower().strip()
        if output_format not in self.available_formats:
            raise ValueError(f"Format '{output_format}' is not available (supported: {self.available_formats}).")
        if seed is not None:
            seed = int(seed)
            if seed < 0 or seed > 2_147_483_647:
                raise ValueError("Seed must be between 0 and 2147483647.")

        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        short_id = uuid.uuid4().hex[:6]
        slug = _sanitize_slug(custom_name) if custom_name.strip() else voice
        base_name = f"{stamp}_{slug}_{short_id}"
        wav_path = OUTPUTS_DIR / f"{base_name}.wav"
        final_path = OUTPUTS_DIR / f"{base_name}.{output_format}"

        with self._lock:
            self._apply_frontend(romanised)
            self._tts.n_timesteps = steps
            self._tts.temperature = temperature
            self._tts.pause_s = pause_ms / 1000.0
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    normalized = self._tts.normalize(text)
                    status = dict(self._tts.last_input_status or {})
                    t0 = time.perf_counter()
                    wav = self._tts.synthesize(text, voice=voice, speed=speed, seed=seed)
                    gen_seconds = time.perf_counter() - t0
                warn_messages = _format_warnings([str(w.message) for w in caught], romanised)
            finally:
                self._tts.n_timesteps = self._base_n_timesteps
                self._tts.temperature = self._base_temperature
                self._tts.pause_s = self._base_pause_s

            if wav is None or len(wav) == 0:
                raise ValueError(
                    "No speakable Bengali characters remained after normalization. "
                    "Try Bengali script, or switch Banglish mode to 'Auto'."
                )
            if normalize_volume:
                wav = normalize_waveform(wav)
            self._tts.save_wav(wav, wav_path)

        try:
            if output_format != "wav":
                self._convert_from_wav(wav_path, final_path, output_format)
                wav_path.unlink(missing_ok=True)
        except Exception:
            wav_path.unlink(missing_ok=True)
            final_path.unlink(missing_ok=True)
            raise

        duration_s = float(len(wav)) / float(self.sample_rate)
        rtf = gen_seconds / max(duration_s, 1e-6)
        size_bytes = final_path.stat().st_size

        entry = {
            "id": short_id,
            "filename": final_path.name,
            "url": f"/api/audio/{final_path.name}",
            "download_url": f"/api/download/{final_path.name}",
            "format": output_format,
            "voice": voice,
            "speed": round(speed, 2),
            "steps": steps,
            "temperature": round(temperature, 3),
            "pause_ms": pause_ms,
            "romanised": romanised,
            "normalize_volume": bool(normalize_volume),
            "seed": seed,
            "text": text,
            "text_preview": text[:160] + ("…" if len(text) > 160 else ""),
            "normalized": normalized,
            "duration_s": round(duration_s, 2),
            "gen_s": round(gen_seconds, 2),
            "rtf": round(rtf, 3),
            "size_bytes": size_bytes,
            "sample_rate": self.sample_rate,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "input_status": status.get("status", "ok"),
            "warnings": warn_messages,
        }
        self._append_history(entry)
        return entry

    def _read_history_unlocked(self) -> list[dict[str, Any]]:
        if not HISTORY_FILE.is_file():
            return []
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                return []
        except Exception:
            return []
        valid = [item for item in data if isinstance(item, dict) and self.is_valid_filename(item.get("filename", "")) and (OUTPUTS_DIR / item["filename"]).is_file()]
        return valid

    def _write_history_unlocked(self, items: list[dict[str, Any]]) -> None:
        tmp = HISTORY_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(HISTORY_FILE)

    def _append_history(self, entry: dict[str, Any]) -> None:
        with self._history_lock:
            items = self._read_history_unlocked()
            items.insert(0, entry)
            items = items[:MAX_HISTORY_ITEMS]
            self._write_history_unlocked(items)

    def list_history(self) -> list[dict[str, Any]]:
        with self._history_lock:
            items = self._read_history_unlocked()
            self._write_history_unlocked(items)
            return items

    def delete_item(self, filename: str) -> bool:
        if not self.is_valid_filename(filename):
            return False
        target = (OUTPUTS_DIR / filename).resolve()
        if target.parent != OUTPUTS_DIR.resolve():
            return False
        existed = False
        if target.is_file():
            target.unlink()
            existed = True
        with self._history_lock:
            items = self._read_history_unlocked()
            new_items = [item for item in items if item.get("filename") != filename]
            if len(new_items) != len(items):
                existed = True
            self._write_history_unlocked(new_items)
        return existed

    @staticmethod
    def is_valid_filename(filename: str) -> bool:
        return bool(filename and SAFE_FILENAME_RE.match(filename) and ".." not in filename and "/" not in filename and "\\" not in filename)
