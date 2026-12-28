"""Multi-engine offline + online Bengali TTS orchestrator with long-script jobs & progress."""
from __future__ import annotations

import asyncio
import base64
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
import warnings
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from config_store import ConfigStore, ENGINE_IDS
from download_piper import PIPER_DIR, download_piper, is_piper_ready

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "model"
OUTPUTS_DIR = ROOT / "outputs"
HISTORY_FILE = OUTPUTS_DIR / "history.json"

REQUIRED_INDIC_FILES = (
    "config.json",
    "onnx/text_encoder.onnx",
    "onnx/flow_decoder.onnx",
    "onnx/vocoder.onnx",
    "onnx/onnx_manifest.json",
    "indic_tiny_tts/__init__.py",
)

SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.(wav|mp3|ogg)$")
ALLOWED_FORMATS = ("wav", "mp3", "ogg")
ALLOWED_ROMANISED = ("off", "auto", "native")
ONLINE_ENGINES = {"edge_neural", "elevenlabs", "gemini_tts", "custom_http"}
MAX_HISTORY_ITEMS = 100
UNIFIED_SR = 24000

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
        "label": "সংলাপ (Dialogue)",
        "text": "[female]: আপনি কেমন আছেন? আজকের নতুন বাংলা ভয়েসটি কি আপনার ভালো লেগেছে?\n\n[male]: হ্যাঁ, দারুণ শোনাচ্ছে! এখন লম্বা গল্প আর ভিডিও ভয়েসওভার বানানো অনেক সহজ হবে।",
        "romanised": "off",
        "dialogue": True,
    },
    {
        "label": "Bangla + English",
        "text": "আজকের meeting শুরু হবে বিকাল 5 pm। দয়া করে আপনার laptop এবং 5 km দূর থেকে আসার সময় ticket সাথে রাখুন।",
        "romanised": "off",
    },
    {
        "label": "Banglish (Auto)",
        "text": "Ami aaj khub bhalo achi, apni kemon achen? Please call me at 10:30.",
        "romanised": "auto",
    },
]

PRESETS = [
    {
        "id": "narration",
        "label": "Natural Narration",
        "summary": "Balanced pacing for YouTube scripts and explainers.",
        "tip": "Best for clear, natural everyday Bengali reading without sounding rushed or robotic.",
        "settings": {
            "speed": 0.95,
            "pause_ms": 225,
            "paragraph_pause_ms": 500,
            "steps": 8,
            "temperature": 0.62,
            "normalize_volume": True,
        },
    },
    {
        "id": "news",
        "label": "News Reader",
        "summary": "Crisp, steady broadcast pace with tight pauses.",
        "tip": "Steadier variation and slightly faster rhythm give a polished news-anchor tone.",
        "settings": {
            "speed": 1.05,
            "pause_ms": 150,
            "paragraph_pause_ms": 380,
            "steps": 8,
            "temperature": 0.50,
            "normalize_volume": True,
        },
    },
    {
        "id": "audiobook",
        "label": "Audiobook (Long)",
        "summary": "Relaxed tempo and generous breathing room for long scripts.",
        "tip": "Ideal for 5–60 minute scripts. Lower variation keeps voice tone consistent across chapters.",
        "settings": {
            "speed": 0.90,
            "pause_ms": 300,
            "paragraph_pause_ms": 700,
            "steps": 6,
            "temperature": 0.58,
            "normalize_volume": True,
        },
    },
    {
        "id": "story",
        "label": "Expressive Story",
        "summary": "Slightly higher variation and slower dramatic pauses.",
        "tip": "Adds gentle phrasing variety and extra pauses between paragraphs for storytelling.",
        "settings": {
            "speed": 0.88,
            "pause_ms": 350,
            "paragraph_pause_ms": 800,
            "steps": 10,
            "temperature": 0.78,
            "normalize_volume": True,
        },
    },
    {
        "id": "draft",
        "label": "Fast Draft",
        "summary": "Maximum generation speed for quick script checks.",
        "tip": "Uses 4 flow steps for near-instant local previews before doing a final 8–12 step render.",
        "settings": {
            "speed": 1.0,
            "pause_ms": 150,
            "paragraph_pause_ms": 400,
            "steps": 4,
            "temperature": 0.67,
            "normalize_volume": True,
        },
    },
]

PIPER_VOICES = [
    {"id": str(i), "label": f"BD Speaker {i} ({'বাংলাদেশি ' + str(i)})", "group": "Bangladeshi (bn_BD)"}
    for i in range(16)
]

EDGE_VOICES = [
    {"id": "bn-BD-NabanitaNeural", "label": "Nabanita — নারী কণ্ঠ (Bangladesh)", "group": "Bangladesh (bn-BD)"},
    {"id": "bn-BD-PradeepNeural", "label": "Pradeep — পুরুষ কণ্ঠ (Bangladesh)", "group": "Bangladesh (bn-BD)"},
    {"id": "bn-IN-TanishaaNeural", "label": "Tanishaa — নারী কণ্ঠ (West Bengal)", "group": "West Bengal (bn-IN)"},
    {"id": "bn-IN-BashkarNeural", "label": "Bashkar — পুরুষ কণ্ঠ (West Bengal)", "group": "West Bengal (bn-IN)"},
]

GEMINI_VOICES = [
    {"id": "Kore", "label": "Kore (Firm / Clear)"},
    {"id": "Puck", "label": "Puck (Upbeat / Natural)"},
    {"id": "Aoede", "label": "Aoede (Warm / Breezy)"},
    {"id": "Charon", "label": "Charon (Informative / Deep)"},
    {"id": "Fenrir", "label": "Fenrir (Excitable / Strong)"},
    {"id": "Leda", "label": "Leda (Youthful / Light)"},
    {"id": "Zephyr", "label": "Zephyr (Bright)"},
    {"id": "Orus", "label": "Orus (Firm / Calm)"},
]

DIALOGUE_TAG_RE = re.compile(r"^\s*\[([A-Za-z0-9 _\-]+)\]\s*:\s*(.*)$")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[।॥?!.])\s+")


class ModelNotReadyError(RuntimeError):
    """Raised when a requested local model is missing."""


class EngineUnavailableError(RuntimeError):
    """Raised when an engine cannot be used (e.g. offline lock or missing API key)."""


def get_available_formats() -> list[str]:
    return ["wav", "mp3", "ogg"] if shutil.which("ffmpeg") else ["wav"]


def _dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return round(total / (1024 * 1024), 1)


def _sanitize_slug(text: str, max_len: int = 24) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return cleaned[:max_len] if cleaned else "bangla-tts"


def normalize_waveform(wav: np.ndarray, target_peak: float = 0.89, max_gain: float = 6.0) -> np.ndarray:
    if wav is None or len(wav) == 0:
        return np.zeros(0, dtype=np.float32)
    peak = float(np.max(np.abs(wav)))
    if peak < 1e-4:
        return wav.astype(np.float32)
    gain = min(target_peak / peak, max_gain)
    return np.clip(wav * gain, -1.0, 1.0).astype(np.float32)


def resample_linear(wav: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    if src_sr == dst_sr or len(wav) == 0:
        return wav.astype(np.float32)
    new_len = max(1, int(round(len(wav) * dst_sr / src_sr)))
    x_old = np.linspace(0.0, 1.0, num=len(wav), endpoint=True)
    x_new = np.linspace(0.0, 1.0, num=new_len, endpoint=True)
    return np.interp(x_new, x_old, wav).astype(np.float32)


def save_wav_f32(wav: np.ndarray, path: Path, sr: int = UNIFIED_SR) -> None:
    pcm = (np.clip(wav, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def decode_audio_bytes_to_f32(data: bytes, target_sr: int = UNIFIED_SR) -> np.ndarray:
    """Decode WAV/MP3/OGG bytes cleanly to mono float32 PCM at target_sr using ffmpeg (or stdlib for WAV)."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        cmd = [
            ffmpeg, "-loglevel", "error", "-i", "pipe:0",
            "-f", "f32le", "-ac", "1", "-ar", str(target_sr), "pipe:1",
        ]
        res = subprocess.run(cmd, input=data, capture_output=True, check=False)
        if res.returncode == 0 and res.stdout:
            return np.frombuffer(res.stdout, dtype="<f4").copy()
        err = res.stderr.decode("utf-8", "ignore").strip()
        if res.returncode == 0 and not res.stdout:
            raise RuntimeError("Audio decoder returned empty PCM output (source audio may be silent or corrupted).")
        raise RuntimeError(f"FFmpeg decode failed: {err or 'unknown error'}")
    # Stdlib fallback for uncompressed PCM WAV only
    with wave.open(io.BytesIO(data), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw != 2:
        raise RuntimeError("Install FFmpeg to decode non-16-bit audio returned by online engines.")
    arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32767.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return resample_linear(arr, sr, target_sr)


def encode_from_wav(wav_path: Path, out_path: Path, fmt: str) -> None:
    if fmt == "wav":
        return
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required for MP3/OGG export. Choose WAV instead.")
    if fmt == "mp3":
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "192k", str(out_path)]
    elif fmt == "ogg":
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libopus", "-b:a", "96k", str(out_path)]
    else:
        raise ValueError(f"Unsupported output format: {fmt}")
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not out_path.is_file():
        raise RuntimeError(f"Conversion to {fmt.upper()} failed: {res.stderr.strip()}")


def _format_warnings(raw_warnings: list[str], romanised: str) -> list[str]:
    out: list[str] = []
    for msg in dict.fromkeys(raw_warnings):
        if romanised in ("auto", "native") and "will read them as English sounds" in msg:
            continue
        out.append(msg)
    if romanised in ("auto", "native") and any("romanised_input" in m for m in out):
        out = [m for m in out if "romanised_input" not in m]
        out.append("Banglish mode converted romanised words to Bengali script. For best pronunciation, write directly in বাংলা.")
    return out


def resolve_dialogue_voice(tag: str, engine: str, default_voice: str) -> str:
    t = tag.strip().lower()
    if engine == "indic_tiny":
        if t in ("female", "f", "woman", "girl", "নারী", "nabanita", "tanishaa"):
            return "female"
        if t in ("male", "m", "man", "boy", "পুরুষ", "pradeep", "bashkar"):
            return "male"
        return default_voice
    if engine == "piper_bn_bd":
        m = re.search(r"(\d+)", t)
        if m:
            idx = int(m.group(1))
            if 0 <= idx <= 15:
                return str(idx)
        if t in ("female", "f"):
            return "0"
        if t in ("male", "m"):
            return "1"
        return default_voice
    if engine == "edge_neural":
        mapping = {
            "female": "bn-BD-NabanitaNeural",
            "f": "bn-BD-NabanitaNeural",
            "nabanita": "bn-BD-NabanitaNeural",
            "male": "bn-BD-PradeepNeural",
            "m": "bn-BD-PradeepNeural",
            "pradeep": "bn-BD-PradeepNeural",
            "tanishaa": "bn-IN-TanishaaNeural",
            "bashkar": "bn-IN-BashkarNeural",
        }
        return mapping.get(t, default_voice)
    if engine == "gemini_tts":
        voice_map = {v["id"].lower(): v["id"] for v in GEMINI_VOICES}
        if t in voice_map:
            return voice_map[t]
        if t in ("female", "f", "woman", "নারী"):
            return "Kore"
        if t in ("male", "m", "man", "পুরুষ"):
            return "Puck"
        return default_voice
    return default_voice


def _split_long_piece(piece: str, max_chars: int) -> list[str]:
    piece = piece.strip()
    if not piece:
        return []
    if len(piece) <= max_chars:
        return [piece]
    parts: list[str] = []
    cur = piece
    while len(cur) > max_chars:
        cut = max(cur.rfind(",", 0, max_chars), cur.rfind(";", 0, max_chars), cur.rfind(":", 0, max_chars))
        include_punct = cut >= max_chars // 3
        if not include_punct:
            cut = cur.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
            # Never split inside Bengali combining marks, virama (hasant), ZWNJ or ZWJ
            while cut > 1 and (
                unicodedata.category(cur[cut]).startswith("M")
                or cur[cut] in ("\u200c", "\u200d")
                or cur[cut - 1] == "\u09cd"
            ):
                cut -= 1
            include_punct = False
        split_at = cut + (1 if include_punct else 0)
        head = cur[:split_at].strip()
        if head:
            parts.append(head)
        cur = cur[split_at:].strip()
    if cur:
        parts.append(cur)
    return parts


def split_script_segments(
    text: str,
    *,
    engine: str,
    default_voice: str,
    max_chunk_chars: int = 360,
    dialogue_mode: bool = False,
) -> list[dict[str, Any]]:
    """Split a long script into ordered chunks with voice & pause metadata."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text.strip()) if p.strip()]
    if not paragraphs:
        return []

    segments: list[dict[str, Any]] = []
    active_voice = default_voice

    for p_idx, para in enumerate(paragraphs):
        lines = [ln.strip() for ln in para.splitlines() if ln.strip()]
        units: list[tuple[str, str]] = []
        if dialogue_mode:
            for ln in lines:
                m = DIALOGUE_TAG_RE.match(ln)
                if m:
                    active_voice = resolve_dialogue_voice(m.group(1), engine, default_voice)
                    body = m.group(2).strip()
                    if body:
                        units.append((active_voice, body))
                else:
                    units.append((active_voice, ln))
        else:
            units.append((default_voice, " ".join(lines)))

        for u_idx, (voice, body) in enumerate(units):
            sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(body) if s.strip()]
            packed: list[str] = []
            buf = ""
            for sent in sentences:
                sub_pieces = _split_long_piece(sent, max_chunk_chars)
                for sp in sub_pieces:
                    if not buf:
                        buf = sp
                    elif len(buf) + 1 + len(sp) <= max_chunk_chars:
                        buf = f"{buf} {sp}"
                    else:
                        packed.append(buf)
                        buf = sp
            if buf:
                packed.append(buf)

            for c_idx, chunk in enumerate(packed):
                if not any(ch.isalnum() for ch in chunk):
                    continue
                is_last_in_para = (u_idx == len(units) - 1) and (c_idx == len(packed) - 1)
                is_last_overall = (p_idx == len(paragraphs) - 1) and is_last_in_para
                segments.append({
                    "text": chunk,
                    "voice": voice,
                    "pause_kind": "none" if is_last_overall else ("paragraph" if is_last_in_para else "sentence"),
                })

    if segments:
        segments[-1]["pause_kind"] = "none"
    return segments


class BanglaTTSManager:
    """Manages offline ONNX models, free & keyed online TTS APIs, long-script jobs, and history."""

    def __init__(self, config_store: ConfigStore) -> None:
        self.config_store = config_store
        self.available_formats = get_available_formats()

        self._indic_lock = threading.Lock()
        self._indic_tts = None
        self._indic_threads = 0
        self._indic_base_frontend: dict[str, Any] = {}
        self._indic_base_steps = 4
        self._indic_base_temp = 0.667

        self._piper_lock = threading.Lock()
        self._piper_voice = None
        self._piper_download_state = {"running": False, "message": "", "error": ""}

        self._history_lock = threading.Lock()
        self._jobs_lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._cancel_events: dict[str, threading.Event] = {}

        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ Local model loading
    def check_indic_ready(self) -> bool:
        return all((MODEL_DIR / rel).is_file() for rel in REQUIRED_INDIC_FILES)

    def load_indic(self, force_reload: bool = False) -> None:
        if not self.check_indic_ready():
            raise ModelNotReadyError(
                "Indic Tiny TTS model files are missing in ./model. Run 'python download_model.py' once while online."
            )
        threads = int(self.config_store.get_internal()["cpu_threads"])
        with self._indic_lock:
            if self._indic_tts is not None and not force_reload and self._indic_threads == threads:
                return
            model_str = str(MODEL_DIR)
            if model_str not in sys.path:
                sys.path.insert(0, model_str)
            from indic_tiny_tts import TinyTTSOnnx

            t0 = time.perf_counter()
            self._indic_tts = TinyTTSOnnx.from_pretrained(model_str, threads=threads)
            self._indic_threads = threads
            self._indic_base_frontend = copy.deepcopy(self._indic_tts.config.get("frontend") or {})
            self._indic_base_steps = int(self._indic_tts.n_timesteps)
            self._indic_base_temp = float(self._indic_tts.temperature)
            ms = (time.perf_counter() - t0) * 1000
            print(f"[TTS] Loaded indic-tiny-tts-bengali (ONNX, {threads} threads, 24000 Hz) in {ms:.0f} ms.")

    def load_piper(self) -> None:
        if not is_piper_ready():
            raise ModelNotReadyError(
                "Piper bn_BD model is not downloaded yet. Open 'Admin & Keys' and click 'Download Piper bn_BD (77 MB)'."
            )
        with self._piper_lock:
            if self._piper_voice is not None:
                return
            from piper_tts import PiperVoice

            t0 = time.perf_counter()
            self._piper_voice = PiperVoice.load(
                str(PIPER_DIR / "bn_BD-google-medium.onnx"),
                config_path=str(PIPER_DIR / "bn_BD-google-medium.onnx.json"),
                use_cuda=False,
            )
            ms = (time.perf_counter() - t0) * 1000
            print(f"[TTS] Loaded Piper bn_BD-google-medium (16 Bangladeshi speakers, 22050 Hz) in {ms:.0f} ms.")

    def start_piper_download(self) -> dict[str, Any]:
        if is_piper_ready():
            return {"started": False, "already_ready": True, "message": "Piper bn_BD is already downloaded and ready offline."}
        if self.config_store.get_internal()["offline_mode_lock"]:
            raise EngineUnavailableError("Offline Mode Lock is enabled in Admin & Keys. Disable it first to download models.")
        if self._piper_download_state["running"]:
            return {"started": False, "running": True, "message": self._piper_download_state["message"]}

        self._piper_download_state = {"running": True, "message": "Starting download (~77 MB)...", "error": ""}
        token = self.config_store.get_internal()["providers"]["huggingface"]["token"]

        def _worker():
            try:
                download_piper(
                    token=token or None,
                    on_status=lambda m: self._piper_download_state.update({"message": m}),
                )
                self._piper_download_state = {
                    "running": False,
                    "message": "Downloaded! 16 Bangladeshi voices are ready offline.",
                    "error": "",
                }
            except Exception as exc:
                self._piper_download_state = {
                    "running": False,
                    "message": "",
                    "error": f"Download failed: {exc}",
                }

        threading.Thread(target=_worker, daemon=True).start()
        return {"started": True, "message": self._piper_download_state["message"]}

    def get_piper_download_state(self) -> dict[str, Any]:
        return {**self._piper_download_state, "ready": is_piper_ready()}

    # ------------------------------------------------------------------ Catalog & status
    def get_info(self) -> dict[str, Any]:
        cfg = self.config_store.get_internal()
        pub = self.config_store.get_public()
        locked = bool(cfg["offline_mode_lock"])
        prov = cfg["providers"]

        indic_ready = self.check_indic_ready()
        piper_ready = is_piper_ready()
        has_el_key = bool(prov["elevenlabs"]["api_key"])
        has_gem_key = bool(prov["gemini"]["api_key"])
        has_custom = bool(prov["custom_http"]["endpoint_url"])

        def online_status(configured: bool = True, missing_msg: str = "API key needed") -> tuple[bool, str]:
            if locked:
                return False, "Offline lock ON"
            if not configured:
                return False, missing_msg
            return True, "Ready (Online)"

        el_ready, el_badge = online_status(has_el_key, "Add key in Admin")
        gem_ready, gem_badge = online_status(has_gem_key, "Add key in Admin")
        edge_ready, edge_badge = online_status(True)
        cust_ready, cust_badge = online_status(has_custom, "Set URL in Admin")

        gem_voice_cfg = (prov["gemini"]["voice_name"] or "").strip()
        gemini_voices = list(GEMINI_VOICES)
        if gem_voice_cfg and gem_voice_cfg not in {v["id"] for v in gemini_voices}:
            gemini_voices.insert(0, {"id": gem_voice_cfg, "label": f"{gem_voice_cfg} (Configured)"})

        engines = [
            {
                "id": "indic_tiny",
                "name": "Indic Tiny TTS (Bengali)",
                "mode": "offline",
                "ready": indic_ready,
                "badge": "Ready (Offline)" if indic_ready else "Model missing",
                "tagline": "Best offline pronunciation (2.1% CER, Kolkata accent, 25–30× realtime).",
                "description": "Tiny 95.5 MB ONNX model running locally on CPU with no internet needed. Includes Male & Female voices and built-in Bengali number/date/Banglish reading.",
                "voices": [
                    {"id": "female", "label": "নারী কণ্ঠ (Female · Kolkata)"},
                    {"id": "male", "label": "পুরুষ কণ্ঠ (Male · Kolkata)"},
                ],
                "supports": {"steps": True, "temperature": True, "seed": True, "romanised": True, "speed": True, "pause": True},
                "best_tip": "For the smoothest offline voice, set Quality Steps to 8–12, Speed 0.90–0.95×, Variation 0.55–0.65, and Sentence Pause 250–350 ms.",
            },
            {
                "id": "piper_bn_bd",
                "name": "Piper bn_BD (16 Bangladeshi Voices)",
                "mode": "offline",
                "ready": piper_ready,
                "badge": "Ready (Offline)" if piper_ready else "Download (77 MB)",
                "tagline": "16 distinct Bangladeshi (bn_BD) voices, ultra-fast offline CPU.",
                "description": "Lightweight 77 MB offline ONNX model trained on Google Bangladeshi Bengali speakers (0–15). Faster accent variety than Indic Tiny, though slightly less accurate on rare conjuncts (~5.5% CER).",
                "voices": PIPER_VOICES,
                "supports": {"steps": False, "temperature": True, "seed": False, "romanised": False, "speed": True, "pause": True},
                "best_tip": "Audition Speakers 0–15 on a short sentence to find your favorite Bangladeshi tone, then use Speed 0.95× and Variation 0.55–0.67 for clean narration.",
            },
            {
                "id": "edge_neural",
                "name": "Edge Neural (Free Online)",
                "mode": "online",
                "ready": edge_ready,
                "badge": edge_badge,
                "tagline": "Natural Bangladeshi & West Bengal neural voices — FREE, no API key.",
                "description": "Uses Microsoft Edge's online Read Aloud neural voices (Nabanita & Pradeep for Bangladesh!). Much more natural and expressive than small CPU models. Unofficial endpoint — requires internet, no SLA.",
                "voices": EDGE_VOICES,
                "supports": {"steps": False, "temperature": False, "seed": False, "romanised": False, "speed": True, "pause": True},
                "best_tip": "Use bn-BD-NabanitaNeural (female) or bn-BD-PradeepNeural (male) at Speed 0.95–1.00× with 250–400 ms pauses for the most natural free Bangladeshi voiceover.",
            },
            {
                "id": "elevenlabs",
                "name": "ElevenLabs (API Key)",
                "mode": "online",
                "ready": el_ready,
                "badge": el_badge,
                "tagline": "Studio-grade expressive Bengali using ElevenLabs v4 / v3 API.",
                "description": "Uses your own ElevenLabs API key (configurable in Admin & Keys). Note: Bengali requires eleven_v4, eleven_v4_turbo, or eleven_v3 (v2 does not support Bengali).",
                "voices": [
                    {"id": prov["elevenlabs"]["voice_id"] or "21m00Tcm4TlvDq8ikWAM", "label": f"Configured Voice ({prov['elevenlabs']['voice_id'][:10] or 'Default'}…)"},
                ],
                "supports": {"steps": False, "temperature": False, "seed": True, "romanised": False, "speed": True, "pause": True},
                "best_tip": "Click 'Test & Load Voices' inside Admin & Keys to pick a voice ID, and keep Model ID on eleven_v4 (or eleven_v3) with Stability 0.45–0.60.",
            },
            {
                "id": "gemini_tts",
                "name": "Google Gemini TTS (API Key)",
                "mode": "online",
                "ready": gem_ready,
                "badge": gem_badge,
                "tagline": "Natural Bengali with custom tone/accent instructions via AI Studio key.",
                "description": "Calls Google's Gemini TTS REST API with an optional style prompt (set in Admin & Keys, e.g., warm Bangladeshi newsreader tone).",
                "voices": gemini_voices,
                "supports": {"steps": False, "temperature": False, "seed": False, "romanised": False, "speed": False, "pause": True},
                "best_tip": "Set a clear Bengali delivery style prompt in Admin & Keys (e.g., 'Speak naturally in standard Bangladeshi Bengali') for dramatically better prosody.",
            },
            {
                "id": "custom_http",
                "name": prov["custom_http"]["label"] or "Custom GPU Endpoint",
                "mode": "online",
                "ready": cust_ready,
                "badge": cust_badge,
                "tagline": "Connect a Colab T4 GPU running Chatterbox Bangla or IndicF5 Bangladeshi.",
                "description": "Sends text chunks to your own HTTP server (see colab_endpoint_guide.md) for near-ElevenLabs open-source voice cloning.",
                "voices": [{"id": prov["custom_http"]["voice_id"] or "default", "label": prov["custom_http"]["voice_id"] or "default"}],
                "supports": {"steps": False, "temperature": False, "seed": True, "romanised": False, "speed": True, "pause": True},
                "best_tip": "Start your Colab notebook, paste its tunnel URL + Bearer token into Admin & Keys, then click Test.",
            },
        ]

        return {
            "ready": indic_ready or piper_ready or edge_ready,
            "offline_mode_lock": locked,
            "default_engine": cfg["default_engine"],
            "engines": engines,
            "presets": PRESETS,
            "samples": SAMPLE_TEXTS,
            "formats": self.available_formats,
            "ffmpeg_available": "mp3" in self.available_formats,
            "limits": {"max_chars": int(cfg["max_chars"]), "chunk_max_chars": int(cfg["chunk_max_chars"])},
            "system": {
                "cpu_count": os.cpu_count() or 1,
                "cpu_threads": int(cfg["cpu_threads"]),
                "python_version": sys.version.split()[0],
                "indic_ready": indic_ready,
                "indic_size_mb": _dir_size_mb(MODEL_DIR),
                "piper_ready": piper_ready,
                "piper_size_mb": _dir_size_mb(PIPER_DIR),
                "outputs_size_mb": _dir_size_mb(OUTPUTS_DIR),
                "outputs_count": len(self.list_history()),
            },
            "config": pub,
            "piper_download": self.get_piper_download_state(),
        }

    # ------------------------------------------------------------------ Text preview
    def preview_text(self, text: str, engine: str = "indic_tiny", romanised: str = "off", dialogue_mode: bool = False, default_voice: str = "female") -> dict[str, Any]:
        text = (text or "").strip()
        max_chars = int(self.config_store.get_internal()["max_chars"])
        chunk_max = int(self.config_store.get_internal()["chunk_max_chars"])
        if not text:
            return {"normalized": "", "chunks": 0, "warnings": [], "status": "ok"}
        if len(text) > max_chars:
            raise ValueError(f"Text is too long ({len(text):,} chars). Raise the limit in Admin & Keys (current max: {max_chars:,}).")

        segments = split_script_segments(
            text, engine=engine, default_voice=default_voice,
            max_chunk_chars=chunk_max, dialogue_mode=dialogue_mode,
        )

        if engine == "indic_tiny":
            self.load_indic()
            with self._indic_lock:
                fe = copy.deepcopy(self._indic_base_frontend)
                if romanised in ("auto", "native"):
                    fe["romanised"] = romanised
                else:
                    fe.pop("romanised", None)
                self._indic_tts.set_frontend(fe)
                all_warns: list[str] = []
                status: dict[str, Any] = {"status": "ok"}
                if dialogue_mode:
                    lines_out = []
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        for i, seg in enumerate(segments, 1):
                            norm_seg = self._indic_tts.normalize(seg["text"])
                            lines_out.append(f"{i}. [{seg['voice']}] {norm_seg}")
                        status = dict(self._indic_tts.last_input_status or {})
                    all_warns = _format_warnings([str(w.message) for w in caught], romanised)
                    normalized = "\n".join(lines_out)
                else:
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        normalized = self._indic_tts.normalize(text)
                    status = dict(self._indic_tts.last_input_status or {})
                    all_warns = _format_warnings([str(w.message) for w in caught], romanised)
            return {
                "normalized": normalized,
                "chunks": len(segments),
                "status": status.get("status", "ok"),
                "warnings": all_warns,
            }

        preview_lines = []
        for i, seg in enumerate(segments[:25], 1):
            tag = f"[{seg['voice']}] " if dialogue_mode else ""
            preview_lines.append(f"{i}. {tag}{seg['text']}")
        if len(segments) > 25:
            preview_lines.append(f"… (+{len(segments) - 25} more chunks)")
        return {
            "normalized": "\n".join(preview_lines),
            "chunks": len(segments),
            "status": "ok",
            "warnings": [],
        }

    # ------------------------------------------------------------------ Engine adapters -> (float32 mono @ UNIFIED_SR, warnings)
    def _synth_indic_chunk(self, text: str, voice: str, speed: float, steps: int, temperature: float, romanised: str, seed: int | None) -> tuple[np.ndarray, list[str]]:
        self.load_indic()
        v = voice if voice in ("female", "male") else "female"
        with self._indic_lock:
            fe = copy.deepcopy(self._indic_base_frontend)
            if romanised in ("auto", "native"):
                fe["romanised"] = romanised
            else:
                fe.pop("romanised", None)
            self._indic_tts.set_frontend(fe)
            self._indic_tts.n_timesteps = steps
            self._indic_tts.temperature = temperature
            self._indic_tts.pause_s = 0.08
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    wav = self._indic_tts.synthesize(text, voice=v, speed=speed, seed=seed)
                warns = _format_warnings([str(w.message) for w in caught], romanised)
            finally:
                self._indic_tts.n_timesteps = self._indic_base_steps
                self._indic_tts.temperature = self._indic_base_temp
        return wav.astype(np.float32), warns

    def _synth_piper_chunk(self, text: str, voice: str, speed: float, temperature: float) -> tuple[np.ndarray, list[str]]:
        self.load_piper()
        try:
            speaker_id = max(0, min(15, int(voice)))
        except (TypeError, ValueError):
            speaker_id = 0
        from piper_tts.config import SynthesisConfig

        syn_cfg = SynthesisConfig(
            speaker_id=speaker_id,
            length_scale=round(1.0 / max(0.5, min(2.0, speed)), 3),
            noise_scale=max(0.1, min(1.2, temperature)),
            noise_w_scale=0.8,
            normalize_audio=False,
        )
        with self._piper_lock:
            chunks = list(self._piper_voice.synthesize(text, syn_config=syn_cfg))
        if not chunks:
            return np.zeros(0, dtype=np.float32), []
        sr = int(chunks[0].sample_rate)
        audio = np.concatenate([c.audio_float_array.astype(np.float32) for c in chunks])
        return resample_linear(audio, sr, UNIFIED_SR), []

    def _synth_edge_chunk(self, text: str, voice: str, speed: float) -> tuple[np.ndarray, list[str]]:
        import edge_tts

        valid = {v["id"] for v in EDGE_VOICES}
        chosen = voice if voice in valid else "bn-BD-NabanitaNeural"
        pct = int(round((speed - 1.0) * 100))
        rate = f"{pct:+d}%"

        async def _run() -> bytes:
            comm = edge_tts.Communicate(text=text, voice=chosen, rate=rate)
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    buf.extend(chunk["data"])
            return bytes(buf)

        try:
            mp3_bytes = asyncio.run(_run())
        except Exception as exc:
            raise RuntimeError(f"Edge Neural TTS failed (check internet connection): {exc}") from exc
        if not mp3_bytes:
            raise RuntimeError("Edge Neural TTS returned empty audio.")
        return decode_audio_bytes_to_f32(mp3_bytes, UNIFIED_SR), []

    def _synth_elevenlabs_chunk(self, text: str, voice: str, speed: float, seed: int | None) -> tuple[np.ndarray, list[str]]:
        el = self.config_store.get_internal()["providers"]["elevenlabs"]
        api_key = el["api_key"].strip()
        if not api_key:
            raise EngineUnavailableError("ElevenLabs API key is not set. Add it in Admin & Keys.")
        voice_id = (voice or el["voice_id"] or "21m00Tcm4TlvDq8ikWAM").strip()
        if voice_id in ("female", "male"):
            voice_id = el["voice_id"] or "21m00Tcm4TlvDq8ikWAM"
        model_id = (el["model_id"] or "eleven_v4").strip()
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        body: dict[str, Any] = {
            "text": text,
            "model_id": model_id,
            "voice_settings": {
                "stability": float(el["stability"]),
                "similarity_boost": float(el["similarity_boost"]),
                "speed": max(0.7, min(1.2, float(speed))),
            },
        }
        if seed is not None:
            body["seed"] = int(seed)
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                audio_bytes = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "ignore")[:300]
            raise RuntimeError(f"ElevenLabs API error ({exc.code}): {detail}") from exc
        except Exception as exc:
            raise RuntimeError(f"ElevenLabs request failed: {exc}") from exc
        return decode_audio_bytes_to_f32(audio_bytes, UNIFIED_SR), []

    def _synth_gemini_chunk(self, text: str, voice: str) -> tuple[np.ndarray, list[str]]:
        gem = self.config_store.get_internal()["providers"]["gemini"]
        api_key = gem["api_key"].strip()
        if not api_key:
            raise EngineUnavailableError("Google Gemini API key is not set. Add it in Admin & Keys.")
        model_id = (gem["model_id"] or "gemini-3.8-flash-tts").strip()
        valid_voices = {v["id"] for v in GEMINI_VOICES}
        voice_name = voice if voice in valid_voices else (gem["voice_name"] or "Kore")
        style = (gem["style_prompt"] or "").strip()
        prompt_text = f"{style}\n\n{text}" if style else text

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent"
        body = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": voice_name}
                    }
                },
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "ignore")[:300]
            raise RuntimeError(f"Gemini TTS error ({exc.code}): {detail}") from exc
        except Exception as exc:
            raise RuntimeError(f"Gemini TTS request failed: {exc}") from exc

        candidates = data.get("candidates") or []
        if not candidates:
            block = (data.get("promptFeedback") or {}).get("blockReason")
            raise RuntimeError(f"Gemini TTS returned no audio candidate{f' (blockReason: {block})' if block else ''}.")
        cand = candidates[0]
        parts = (cand.get("content") or {}).get("parts") or []
        part = next((p.get("inlineData") for p in parts if isinstance(p, dict) and p.get("inlineData")), None)
        if not part or not part.get("data"):
            reason = cand.get("finishReason") or "unknown"
            extra_txt = " ".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("text")).strip()
            raise RuntimeError(
                f"Gemini TTS returned no audio data (finishReason: {reason}). "
                f"{extra_txt[:180]}".strip()
            )
        mime = part.get("mimeType", "audio/L16;rate=24000")
        raw = base64.b64decode(part["data"])

        if "L16" in mime or "pcm" in mime.lower():
            m = re.search(r"rate=(\d+)", mime)
            sr = int(m.group(1)) if m else 24000
            arr = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32767.0
            return resample_linear(arr, sr, UNIFIED_SR), []
        return decode_audio_bytes_to_f32(raw, UNIFIED_SR), []

    def _synth_custom_http_chunk(self, text: str, voice: str, speed: float, seed: int | None, timeout_s: int = 180) -> tuple[np.ndarray, list[str]]:
        cfg = self.config_store.get_internal()["providers"]["custom_http"]
        url = (cfg["endpoint_url"] or "").strip()
        if not url:
            raise EngineUnavailableError("Custom GPU endpoint URL is empty. Set it in Admin & Keys.")
        headers = {"Content-Type": "application/json"}
        if cfg["api_key"].strip():
            headers["Authorization"] = f"Bearer {cfg['api_key'].strip()}"
        payload: dict[str, Any] = {
            "text": text,
            "voice": voice or cfg["voice_id"] or "default",
            "speed": float(speed),
            "seed": seed,
        }
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                ctype = (resp.headers.get("Content-Type") or "").lower()
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "ignore")[:300]
            hint = " (Hint: make sure Endpoint URL ends with /synthesize)" if exc.code == 404 and not url.endswith("/synthesize") else ""
            raise RuntimeError(f"Custom endpoint error ({exc.code}): {detail}{hint}") from exc
        except Exception as exc:
            raise RuntimeError(f"Custom endpoint request failed: {exc}") from exc

        if "application/json" in ctype:
            try:
                obj = json.loads(raw.decode("utf-8"))
            except Exception as exc:
                raise RuntimeError(f"Custom endpoint returned invalid JSON: {exc}") from exc
            b64 = obj.get("audio_base64") or obj.get("audio")
            if not b64:
                raise RuntimeError("Custom endpoint JSON missing 'audio_base64'.")
            raw = base64.b64decode(b64)
        return decode_audio_bytes_to_f32(raw, UNIFIED_SR), []

    # ------------------------------------------------------------------ Provider tests (Admin panel)
    def test_provider(self, provider: str) -> dict[str, Any]:
        cfg = self.config_store.get_internal()
        if cfg["offline_mode_lock"]:
            raise EngineUnavailableError("Offline Mode Lock is ON. Turn it off in Admin & Keys to test online providers.")

        if provider == "elevenlabs":
            key = cfg["providers"]["elevenlabs"]["api_key"].strip()
            if not key:
                raise EngineUnavailableError("Save an ElevenLabs API key first.")
            req = urllib.request.Request(
                "https://api.elevenlabs.io/v1/voices",
                headers={"xi-api-key": key, "Accept": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", "ignore")[:240]
                raise RuntimeError(f"ElevenLabs rejected key ({exc.code}): {detail}") from exc
            voices = [
                {"id": v["voice_id"], "name": v.get("name", v["voice_id"]), "category": v.get("category", "")}
                for v in data.get("voices", [])[:40]
            ]
            return {"ok": True, "message": f"Connected! Found {len(voices)} voices.", "voices": voices}

        if provider == "gemini":
            key = cfg["providers"]["gemini"]["api_key"].strip()
            if not key:
                raise EngineUnavailableError("Save a Google Gemini API key first.")
            model_id = cfg["providers"]["gemini"]["model_id"].strip()
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}"
            req = urllib.request.Request(url, headers={"x-goog-api-key": key})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", "ignore")[:240]
                raise RuntimeError(f"Gemini check failed ({exc.code}): {detail}") from exc
            return {"ok": True, "message": f"Connected! Model '{data.get('displayName', model_id)}' is accessible."}

        if provider == "edge_neural":
            import edge_tts

            async def _list():
                vs = await edge_tts.list_voices()
                return [v["ShortName"] for v in vs if v["Locale"].startswith("bn-")]

            bn_voices = asyncio.run(_list())
            return {"ok": True, "message": f"Connected! Available Bengali voices: {', '.join(bn_voices)}"}

        if provider == "custom_http":
            wav, _ = self._synth_custom_http_chunk("হ্যালো", cfg["providers"]["custom_http"]["voice_id"], 1.0, None, timeout_s=30)
            dur = len(wav) / UNIFIED_SR
            return {"ok": True, "message": f"Connected! Test audio returned ({dur:.1f}s)."}

        raise ValueError(f"Unknown provider: {provider}")

    # ------------------------------------------------------------------ Synthesis (sync & background jobs)
    def _validate_synth_params(self, params: dict[str, Any]) -> dict[str, Any]:
        cfg = self.config_store.get_internal()
        engine = str(params.get("engine") or cfg["default_engine"] or "indic_tiny").strip()
        if engine not in ENGINE_IDS:
            raise ValueError(f"Unknown engine '{engine}'. Choose one of: {', '.join(ENGINE_IDS)}.")
        if engine in ONLINE_ENGINES and cfg["offline_mode_lock"]:
            raise EngineUnavailableError("Offline Mode Lock is ON in Admin & Keys. Switch to an offline engine or disable the lock.")

        text = str(params.get("text") or "").strip()
        if not text:
            raise ValueError("Please enter some Bengali text to synthesize.")
        max_chars = int(cfg["max_chars"])
        if len(text) > max_chars:
            raise ValueError(f"Text has {len(text):,} characters (current Admin limit: {max_chars:,}). Increase the limit in Admin & Keys.")

        speed = float(params.get("speed", 1.0))
        if not (0.5 <= speed <= 2.0):
            raise ValueError("Speed must be between 0.50× and 2.00×.")
        steps = int(params.get("steps", 8))
        if not (2 <= steps <= 16):
            raise ValueError("Quality steps must be between 2 and 16.")
        temperature = float(params.get("temperature", 0.667))
        if not (0.1 <= temperature <= 1.2):
            raise ValueError("Variation must be between 0.10 and 1.20.")
        pause_ms = int(params.get("pause_ms", 200))
        if not (0 <= pause_ms <= 2000):
            raise ValueError("Sentence pause must be between 0 ms and 2000 ms.")
        paragraph_pause_ms = int(params.get("paragraph_pause_ms", 500))
        if not (0 <= paragraph_pause_ms <= 3000):
            raise ValueError("Paragraph pause must be between 0 ms and 3000 ms.")
        romanised = str(params.get("romanised", "off"))
        if romanised not in ALLOWED_ROMANISED:
            romanised = "off"
        fmt = str(params.get("format", "mp3" if "mp3" in self.available_formats else "wav")).lower().strip()
        if fmt not in self.available_formats:
            raise ValueError(f"Format '{fmt}' is unavailable (supported: {self.available_formats}).")
        raw_seed = params.get("seed")
        seed = None
        if raw_seed not in (None, ""):
            seed = int(raw_seed)
            if seed < 0 or seed > 2_147_483_647:
                raise ValueError("Seed must be between 0 and 2147483647.")

        voice = str(params.get("voice") or "").strip()
        if not voice:
            voice = {"indic_tiny": "female", "piper_bn_bd": "0", "edge_neural": "bn-BD-NabanitaNeural",
                     "elevenlabs": cfg["providers"]["elevenlabs"]["voice_id"] or "21m00Tcm4TlvDq8ikWAM",
                     "gemini_tts": cfg["providers"]["gemini"]["voice_name"] or "Kore",
                     "custom_http": cfg["providers"]["custom_http"]["voice_id"] or "default"}.get(engine, "female")

        return {
            "engine": engine,
            "text": text,
            "voice": voice,
            "speed": speed,
            "steps": steps,
            "temperature": temperature,
            "pause_ms": pause_ms,
            "paragraph_pause_ms": paragraph_pause_ms,
            "romanised": romanised,
            "format": fmt,
            "normalize_volume": bool(params.get("normalize_volume", True)),
            "dialogue_mode": bool(params.get("dialogue_mode", False)),
            "seed": seed,
            "custom_name": str(params.get("filename") or "").strip(),
            "chunk_max_chars": int(cfg["chunk_max_chars"]),
        }

    def _run_synthesis(self, clean: dict[str, Any], progress_cb=None, cancel_ev: threading.Event | None = None) -> dict[str, Any]:
        engine = clean["engine"]
        segments = split_script_segments(
            clean["text"],
            engine=engine,
            default_voice=clean["voice"],
            max_chunk_chars=clean["chunk_max_chars"],
            dialogue_mode=clean["dialogue_mode"],
        )
        if not segments:
            raise ValueError("No speakable text found after splitting paragraphs.")

        total = len(segments)
        sent_pause = np.zeros(int(clean["pause_ms"] * UNIFIED_SR / 1000), dtype=np.float32)
        para_pause = np.zeros(int(clean["paragraph_pause_ms"] * UNIFIED_SR / 1000), dtype=np.float32)

        pieces: list[np.ndarray] = []
        all_warnings: list[str] = []
        t0 = time.perf_counter()

        for idx, seg in enumerate(segments, 1):
            if cancel_ev and cancel_ev.is_set():
                raise RuntimeError("CANCELLED")
            if progress_cb:
                elapsed = time.perf_counter() - t0
                eta = (elapsed / max(idx - 1, 1)) * (total - idx + 1) if idx > 1 else None
                progress_cb(idx - 1, total, elapsed, eta, seg["text"][:90])

            chunk_seed = (clean["seed"] + idx - 1) if clean["seed"] is not None else None
            if engine == "indic_tiny":
                wav, warns = self._synth_indic_chunk(seg["text"], seg["voice"], clean["speed"], clean["steps"], clean["temperature"], clean["romanised"], chunk_seed)
            elif engine == "piper_bn_bd":
                wav, warns = self._synth_piper_chunk(seg["text"], seg["voice"], clean["speed"], clean["temperature"])
            elif engine == "edge_neural":
                wav, warns = self._synth_edge_chunk(seg["text"], seg["voice"], clean["speed"])
            elif engine == "elevenlabs":
                wav, warns = self._synth_elevenlabs_chunk(seg["text"], seg["voice"], clean["speed"], chunk_seed)
            elif engine == "gemini_tts":
                wav, warns = self._synth_gemini_chunk(seg["text"], seg["voice"])
            elif engine == "custom_http":
                wav, warns = self._synth_custom_http_chunk(seg["text"], seg["voice"], clean["speed"], chunk_seed)
            else:
                raise ValueError(f"Unknown engine: {engine}")

            all_warnings.extend(warns)
            if len(wav) > 0:
                pieces.append(wav)
                if seg["pause_kind"] == "paragraph" and len(para_pause) > 0:
                    pieces.append(para_pause)
                elif seg["pause_kind"] == "sentence" and len(sent_pause) > 0:
                    pieces.append(sent_pause)

            if progress_cb:
                elapsed = time.perf_counter() - t0
                eta = (elapsed / idx) * (total - idx)
                progress_cb(idx, total, elapsed, eta, seg["text"][:90])

        if not pieces:
            raise ValueError("No audio was produced. Try Bengali script (বাংলা) or enable Banglish Auto mode.")

        full_wav = np.concatenate(pieces)
        if clean["normalize_volume"]:
            full_wav = normalize_waveform(full_wav)

        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        short_id = uuid.uuid4().hex[:6]
        slug = _sanitize_slug(clean["custom_name"]) if clean["custom_name"] else engine.replace("_", "-")
        base = f"{stamp}_{slug}_{short_id}"
        wav_path = OUTPUTS_DIR / f"{base}.wav"
        final_path = OUTPUTS_DIR / f"{base}.{clean['format']}"

        save_wav_f32(full_wav, wav_path, UNIFIED_SR)
        try:
            if clean["format"] != "wav":
                encode_from_wav(wav_path, final_path, clean["format"])
                wav_path.unlink(missing_ok=True)
        except Exception:
            wav_path.unlink(missing_ok=True)
            final_path.unlink(missing_ok=True)
            raise

        gen_s = time.perf_counter() - t0
        dur_s = float(len(full_wav)) / float(UNIFIED_SR)
        rtf = gen_s / max(dur_s, 1e-6)
        dedup_warns = list(dict.fromkeys(all_warnings))

        entry = {
            "id": short_id,
            "filename": final_path.name,
            "url": f"/api/audio/{final_path.name}",
            "download_url": f"/api/download/{final_path.name}",
            "engine": engine,
            "mode": "online" if engine in ONLINE_ENGINES else "offline",
            "format": clean["format"],
            "voice": "dialogue" if clean["dialogue_mode"] else clean["voice"],
            "speed": round(clean["speed"], 2),
            "steps": clean["steps"],
            "temperature": round(clean["temperature"], 3),
            "pause_ms": clean["pause_ms"],
            "paragraph_pause_ms": clean["paragraph_pause_ms"],
            "romanised": clean["romanised"],
            "normalize_volume": clean["normalize_volume"],
            "dialogue_mode": clean["dialogue_mode"],
            "seed": clean["seed"],
            "chunks": total,
            "text": clean["text"],
            "text_preview": clean["text"][:170] + ("…" if len(clean["text"]) > 170 else ""),
            "duration_s": round(dur_s, 2),
            "gen_s": round(gen_s, 2),
            "rtf": round(rtf, 3),
            "size_bytes": final_path.stat().st_size,
            "sample_rate": UNIFIED_SR,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "warnings": dedup_warns,
        }
        self._append_history(entry)
        return entry

    def synthesize(self, params: dict[str, Any]) -> dict[str, Any]:
        clean = self._validate_synth_params(params)
        return self._run_synthesis(clean)

    def create_job(self, params: dict[str, Any]) -> dict[str, Any]:
        clean = self._validate_synth_params(params)
        job_id = uuid.uuid4().hex[:12]
        cancel_ev = threading.Event()
        job = {
            "job_id": job_id,
            "status": "queued",
            "engine": clean["engine"],
            "done_chunks": 0,
            "total_chunks": 0,
            "percent": 0,
            "elapsed_s": 0.0,
            "eta_s": None,
            "current_preview": "",
            "error": "",
            "result": None,
        }
        with self._jobs_lock:
            # Keep memory bounded
            if len(self._jobs) > 40:
                old_keys = list(self._jobs.keys())[:-20]
                for k in old_keys:
                    self._jobs.pop(k, None)
                    self._cancel_events.pop(k, None)
            self._jobs[job_id] = job
            self._cancel_events[job_id] = cancel_ev

        def _progress(done: int, total: int, elapsed: float, eta: float | None, preview: str) -> None:
            with self._jobs_lock:
                j = self._jobs.get(job_id)
                if not j:
                    return
                j["status"] = "running"
                j["done_chunks"] = done
                j["total_chunks"] = total
                j["percent"] = int(round((done / max(total, 1)) * 100))
                j["elapsed_s"] = round(elapsed, 1)
                j["eta_s"] = round(eta, 1) if eta is not None else None
                j["current_preview"] = preview

        def _worker() -> None:
            try:
                result = self._run_synthesis(clean, progress_cb=_progress, cancel_ev=cancel_ev)
                with self._jobs_lock:
                    j = self._jobs.get(job_id)
                    if j:
                        j["status"] = "done"
                        j["percent"] = 100
                        j["result"] = result
            except Exception as exc:
                with self._jobs_lock:
                    j = self._jobs.get(job_id)
                    if j:
                        if str(exc) == "CANCELLED":
                            j["status"] = "cancelled"
                            j["error"] = "Generation cancelled."
                        else:
                            j["status"] = "error"
                            j["error"] = str(exc)

        threading.Thread(target=_worker, daemon=True).start()
        return {"job_id": job_id, "status": "queued"}

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._jobs_lock:
            j = self._jobs.get(job_id)
            return copy.deepcopy(j) if j else None

    def cancel_job(self, job_id: str) -> bool:
        with self._jobs_lock:
            ev = self._cancel_events.get(job_id)
            if not ev:
                return False
            ev.set()
            return True

    # ------------------------------------------------------------------ History
    def _read_history_unlocked(self) -> list[dict[str, Any]]:
        if not HISTORY_FILE.is_file():
            return []
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                return []
        except Exception:
            return []
        return [
            item for item in data
            if isinstance(item, dict)
            and self.is_valid_filename(item.get("filename", ""))
            and (OUTPUTS_DIR / item["filename"]).is_file()
        ]

    def _write_history_unlocked(self, items: list[dict[str, Any]]) -> None:
        tmp = HISTORY_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(HISTORY_FILE)

    def _append_history(self, entry: dict[str, Any]) -> None:
        with self._history_lock:
            items = self._read_history_unlocked()
            items.insert(0, entry)
            self._write_history_unlocked(items[:MAX_HISTORY_ITEMS])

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

    def clear_all_outputs(self) -> int:
        with self._jobs_lock:
            if any(j.get("status") in ("queued", "running") for j in self._jobs.values()):
                raise RuntimeError("A generation job is currently running. Cancel or wait for it to finish first.")
        count = 0
        for f in OUTPUTS_DIR.glob("*"):
            if f.is_file() and (self.is_valid_filename(f.name) or f.name == "history.json"):
                if self.is_valid_filename(f.name):
                    count += 1
                f.unlink(missing_ok=True)
        with self._history_lock:
            self._write_history_unlocked([])
        return count

    @staticmethod
    def is_valid_filename(filename: str) -> bool:
        return bool(filename and SAFE_FILENAME_RE.match(filename) and ".." not in filename and "/" not in filename and "\\" not in filename)
