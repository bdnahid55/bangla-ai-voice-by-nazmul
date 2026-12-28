"""Persistent local configuration and masked API-key storage for Bangla Voice Studio."""
from __future__ import annotations

import copy
import json
import os
import threading
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
CONFIG_DIR = ROOT / "config"
CONFIG_FILE = CONFIG_DIR / "settings.json"

ENGINE_IDS = (
    "indic_tiny",
    "piper_bn_bd",
    "edge_neural",
    "elevenlabs",
    "gemini_tts",
    "custom_http",
)

DEFAULT_SETTINGS: dict[str, Any] = {
    "offline_mode_lock": False,
    "default_engine": "indic_tiny",
    "cpu_threads": min(4, max(1, os.cpu_count() or 2)),
    "max_chars": 60000,
    "chunk_max_chars": 360,
    "providers": {
        "elevenlabs": {
            "api_key": "",
            "model_id": "eleven_v4",
            "voice_id": "21m00Tcm4TlvDq8ikWAM",
            "stability": 0.5,
            "similarity_boost": 0.75,
        },
        "gemini": {
            "api_key": "",
            "model_id": "gemini-3.8-flash-tts",
            "voice_name": "Kore",
            "style_prompt": "Speak naturally, warmly, and clearly in standard Bangladeshi Bengali.",
        },
        "huggingface": {
            "token": "",
        },
        "custom_http": {
            "endpoint_url": "",
            "api_key": "",
            "voice_id": "default",
            "label": "Colab GPU / Custom Server",
        },
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def mask_secret(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if len(value) <= 8:
        return "•" * len(value)
    return f"{value[:4]}…{value[-4:]}"


def _validate_http_url(url: str) -> str:
    url = (url or "").strip().rstrip("/")
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Endpoint URL must start with http:// or https://")
    return url


class ConfigStore:
    """Thread-safe JSON config store. Never returns raw secrets in public views."""

    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self._data: dict[str, Any] = copy.deepcopy(DEFAULT_SETTINGS)
        self.load()

    def load(self) -> None:
        with self._lock:
            if not self.path.is_file():
                self._data = copy.deepcopy(DEFAULT_SETTINGS)
                return
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    merged = _deep_merge(DEFAULT_SETTINGS, raw)
                else:
                    merged = copy.deepcopy(DEFAULT_SETTINGS)
            except Exception:
                merged = copy.deepcopy(DEFAULT_SETTINGS)
            # Sanitize numeric bounds in case settings.json was edited manually
            cpu_max = max(1, os.cpu_count() or 1)
            try:
                merged["cpu_threads"] = max(1, min(cpu_max, int(merged["cpu_threads"])))
            except Exception:
                merged["cpu_threads"] = min(4, cpu_max)
            try:
                merged["max_chars"] = max(1000, min(100000, int(merged["max_chars"])))
            except Exception:
                merged["max_chars"] = 60000
            try:
                merged["chunk_max_chars"] = max(120, min(1000, int(merged["chunk_max_chars"])))
            except Exception:
                merged["chunk_max_chars"] = 360
            if merged.get("default_engine") not in ENGINE_IDS:
                merged["default_engine"] = "indic_tiny"
            self._data = merged

    def _save_unlocked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def get_internal(self) -> dict[str, Any]:
        with self._lock:
            return copy.deepcopy(self._data)

    def get_public(self) -> dict[str, Any]:
        """Safe subset sent to the browser: API keys are masked and never leaked in full."""
        with self._lock:
            d = copy.deepcopy(self._data)
        p = d["providers"]
        return {
            "offline_mode_lock": bool(d["offline_mode_lock"]),
            "default_engine": d["default_engine"],
            "cpu_threads": int(d["cpu_threads"]),
            "cpu_count": os.cpu_count() or 1,
            "max_chars": int(d["max_chars"]),
            "chunk_max_chars": int(d["chunk_max_chars"]),
            "providers": {
                "elevenlabs": {
                    "has_key": bool(p["elevenlabs"]["api_key"]),
                    "masked_key": mask_secret(p["elevenlabs"]["api_key"]),
                    "model_id": p["elevenlabs"]["model_id"],
                    "voice_id": p["elevenlabs"]["voice_id"],
                    "stability": float(p["elevenlabs"]["stability"]),
                    "similarity_boost": float(p["elevenlabs"]["similarity_boost"]),
                },
                "gemini": {
                    "has_key": bool(p["gemini"]["api_key"]),
                    "masked_key": mask_secret(p["gemini"]["api_key"]),
                    "model_id": p["gemini"]["model_id"],
                    "voice_name": p["gemini"]["voice_name"],
                    "style_prompt": p["gemini"]["style_prompt"],
                },
                "huggingface": {
                    "has_key": bool(p["huggingface"]["token"]),
                    "masked_key": mask_secret(p["huggingface"]["token"]),
                },
                "custom_http": {
                    "endpoint_url": p["custom_http"]["endpoint_url"],
                    "has_key": bool(p["custom_http"]["api_key"]),
                    "masked_key": mask_secret(p["custom_http"]["api_key"]),
                    "voice_id": p["custom_http"]["voice_id"],
                    "label": p["custom_http"]["label"],
                },
            },
        }

    def update(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate and persist updates from the Admin & Keys panel."""
        cpu_max = os.cpu_count() or 1
        with self._lock:
            d = copy.deepcopy(self._data)

            if "offline_mode_lock" in payload:
                d["offline_mode_lock"] = bool(payload["offline_mode_lock"])

            if "default_engine" in payload:
                eng = str(payload["default_engine"]).strip()
                if eng not in ENGINE_IDS:
                    raise ValueError(f"Unknown default engine: {eng}")
                d["default_engine"] = eng

            if "cpu_threads" in payload:
                t = int(payload["cpu_threads"])
                if not (1 <= t <= max(1, cpu_max)):
                    raise ValueError(f"CPU threads must be between 1 and {cpu_max}.")
                d["cpu_threads"] = t

            if "max_chars" in payload:
                mc = int(payload["max_chars"])
                if not (1000 <= mc <= 100000):
                    raise ValueError("Max character limit must be between 1,000 and 100,000.")
                d["max_chars"] = mc

            if "chunk_max_chars" in payload:
                cc = int(payload["chunk_max_chars"])
                if not (120 <= cc <= 1000):
                    raise ValueError("Chunk size must be between 120 and 1,000 characters.")
                d["chunk_max_chars"] = cc

            prov = payload.get("providers")
            if isinstance(prov, dict):
                # ElevenLabs
                if isinstance(prov.get("elevenlabs"), dict):
                    src = prov["elevenlabs"]
                    dst = d["providers"]["elevenlabs"]
                    if src.get("clear_key"):
                        dst["api_key"] = ""
                    elif str(src.get("api_key", "")).strip():
                        dst["api_key"] = str(src["api_key"]).strip()
                    if "model_id" in src and str(src["model_id"]).strip():
                        dst["model_id"] = str(src["model_id"]).strip()
                    if "voice_id" in src:
                        dst["voice_id"] = str(src["voice_id"]).strip()
                    if "stability" in src:
                        val = float(src["stability"])
                        if not (0.0 <= val <= 1.0):
                            raise ValueError("ElevenLabs stability must be between 0.0 and 1.0.")
                        dst["stability"] = round(val, 2)
                    if "similarity_boost" in src:
                        val = float(src["similarity_boost"])
                        if not (0.0 <= val <= 1.0):
                            raise ValueError("ElevenLabs similarity boost must be between 0.0 and 1.0.")
                        dst["similarity_boost"] = round(val, 2)

                # Gemini
                if isinstance(prov.get("gemini"), dict):
                    src = prov["gemini"]
                    dst = d["providers"]["gemini"]
                    if src.get("clear_key"):
                        dst["api_key"] = ""
                    elif str(src.get("api_key", "")).strip():
                        dst["api_key"] = str(src["api_key"]).strip()
                    if "model_id" in src and str(src["model_id"]).strip():
                        dst["model_id"] = str(src["model_id"]).strip()
                    if "voice_name" in src and str(src["voice_name"]).strip():
                        dst["voice_name"] = str(src["voice_name"]).strip()
                    if "style_prompt" in src:
                        dst["style_prompt"] = str(src["style_prompt"]).strip()[:400]

                # Hugging Face
                if isinstance(prov.get("huggingface"), dict):
                    src = prov["huggingface"]
                    dst = d["providers"]["huggingface"]
                    if src.get("clear_key"):
                        dst["token"] = ""
                    elif str(src.get("token", "")).strip():
                        dst["token"] = str(src["token"]).strip()

                # Custom HTTP / Colab GPU
                if isinstance(prov.get("custom_http"), dict):
                    src = prov["custom_http"]
                    dst = d["providers"]["custom_http"]
                    if "endpoint_url" in src:
                        dst["endpoint_url"] = _validate_http_url(str(src["endpoint_url"]))
                    if src.get("clear_key"):
                        dst["api_key"] = ""
                    elif str(src.get("api_key", "")).strip():
                        dst["api_key"] = str(src["api_key"]).strip()
                    if "voice_id" in src:
                        dst["voice_id"] = str(src["voice_id"]).strip() or "default"
                    if "label" in src and str(src["label"]).strip():
                        dst["label"] = str(src["label"]).strip()[:40]

            self._data = d
            self._save_unlocked()
        return self.get_public()
