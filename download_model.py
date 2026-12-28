"""Download the Bengali ONNX TTS model into ./model for 100% offline local use."""
from __future__ import annotations

import shutil
from pathlib import Path
from huggingface_hub import snapshot_download

REPO_ID = "sulabhkatiyar/indic-tiny-tts-bengali"
ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "model"

ALLOW_PATTERNS = [
    "config.json",
    "LICENSE.md",
    "MANIFEST.json",
    "indic_tiny_tts/**",
    "onnx/text_encoder.onnx",
    "onnx/flow_decoder.onnx",
    "onnx/vocoder.onnx",
    "onnx/onnx_manifest.json",
]


def download() -> Path:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {REPO_ID} (ONNX runtime, ~90 MB) into {MODEL_DIR} ...")
    path = snapshot_download(
        repo_id=REPO_ID,
        local_dir=str(MODEL_DIR),
        allow_patterns=ALLOW_PATTERNS,
    )
    # Remove any leftover huggingface cache metadata inside local_dir only if empty?
    # Keep .cache harmlessly or report size cleanly.
    total_mb = sum(f.stat().st_size for f in MODEL_DIR.rglob("*") if f.is_file()) / (1024 * 1024)
    print(f"Done! Model stored at: {path} ({total_mb:.1f} MB)")
    return Path(path)


if __name__ == "__main__":
    download()
