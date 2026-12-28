"""Download the offline Bangladeshi Piper voice model (bn_BD-google-medium, 16 speakers, ~77 MB)."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Callable
from huggingface_hub import hf_hub_download

REPO_ID = "rhasspy/piper-voices"
FILES = (
    "bn/bn_BD/google/medium/bn_BD-google-medium.onnx",
    "bn/bn_BD/google/medium/bn_BD-google-medium.onnx.json",
)
ROOT = Path(__file__).resolve().parent
PIPER_DIR = ROOT / "models_piper"


def is_piper_ready(piper_dir: Path = PIPER_DIR) -> bool:
    return (
        (piper_dir / "bn_BD-google-medium.onnx").is_file()
        and (piper_dir / "bn_BD-google-medium.onnx.json").is_file()
    )


def download_piper(
    piper_dir: Path = PIPER_DIR,
    token: str | None = None,
    on_status: Callable[[str], None] | None = None,
) -> Path:
    piper_dir = Path(piper_dir)
    piper_dir.mkdir(parents=True, exist_ok=True)
    for rel in FILES:
        name = Path(rel).name
        if on_status:
            on_status(f"Downloading {name}...")
        downloaded = Path(
            hf_hub_download(
                repo_id=REPO_ID,
                filename=rel,
                token=token or None,
                local_dir=str(piper_dir),
            )
        )
        dest = piper_dir / name
        if downloaded.resolve() != dest.resolve():
            shutil.move(str(downloaded), str(dest))
    # Clean empty nested folder left by local_dir mirror
    bn_dir = piper_dir / "bn"
    if bn_dir.is_dir():
        shutil.rmtree(bn_dir, ignore_errors=True)
    if on_status:
        on_status("Piper bn_BD (16 Bangladeshi voices) is ready for offline use.")
    return piper_dir


if __name__ == "__main__":
    print(f"Downloading {REPO_ID} bn_BD-google-medium (~77 MB) into {PIPER_DIR} ...")
    download_piper(on_status=print)
    size_mb = sum(f.stat().st_size for f in PIPER_DIR.rglob("*") if f.is_file()) / (1024 * 1024)
    print(f"Done! Stored in {PIPER_DIR} ({size_mb:.1f} MB)")
