"""Bangla Voice Studio — Combined Offline + Online Bengali TTS Server with Admin & Keys."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from config_store import ConfigStore
from tts_engine import (
    OUTPUTS_DIR,
    BanglaTTSManager,
    EngineUnavailableError,
    ModelNotReadyError,
)

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB max for long UTF-8 .txt scripts

config_store = ConfigStore()
engine = BanglaTTSManager(config_store)


def _json_dict() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/info")
def api_info():
    return jsonify(engine.get_info())


# ------------------------------------------------------------------ Admin & Keys API
@app.get("/api/admin/settings")
def api_admin_get_settings():
    return jsonify({"config": config_store.get_public(), "system": engine.get_info()["system"]})


@app.post("/api/admin/settings")
def api_admin_save_settings():
    payload = _json_dict()
    old_threads = int(config_store.get_internal()["cpu_threads"])
    try:
        updated = config_store.update(payload)
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400
    # Reload Indic ONNX session immediately if thread count changed
    if int(updated["cpu_threads"]) != old_threads and engine.check_indic_ready():
        try:
            engine.load_indic(force_reload=True)
        except Exception:
            pass
    return jsonify({"ok": True, "config": updated, "info": engine.get_info()})


@app.post("/api/admin/test-provider")
def api_admin_test_provider():
    payload = _json_dict()
    provider = str(payload.get("provider", "")).strip()
    try:
        result = engine.test_provider(provider)
        return jsonify(result)
    except EngineUnavailableError as exc:
        return jsonify({"error": str(exc)}), 403
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


@app.post("/api/admin/download-piper")
def api_admin_download_piper():
    try:
        return jsonify(engine.start_piper_download())
    except EngineUnavailableError as exc:
        return jsonify({"error": str(exc)}), 403
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.get("/api/admin/download-piper/status")
def api_admin_piper_status():
    return jsonify(engine.get_piper_download_state())


@app.post("/api/admin/clear-outputs")
def api_admin_clear_outputs():
    try:
        removed = engine.clear_all_outputs()
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 409
    return jsonify({"ok": True, "removed": removed})


# ------------------------------------------------------------------ Studio Synthesis & Jobs API
@app.post("/api/preview-text")
def api_preview_text():
    payload = _json_dict()
    try:
        data = engine.preview_text(
            text=str(payload.get("text", "")),
            engine=str(payload.get("engine", "indic_tiny")),
            romanised=str(payload.get("romanised", "off")),
            dialogue_mode=bool(payload.get("dialogue_mode", False)),
            default_voice=str(payload.get("voice", "female")),
        )
        return jsonify(data)
    except ModelNotReadyError as exc:
        return jsonify({"error": str(exc)}), 503
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/api/synthesize")
def api_synthesize():
    payload = _json_dict()
    try:
        return jsonify(engine.synthesize(payload))
    except EngineUnavailableError as exc:
        return jsonify({"error": str(exc)}), 403
    except ModelNotReadyError as exc:
        return jsonify({"error": str(exc)}), 503
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Generation failed: {exc}"}), 500


@app.post("/api/jobs")
def api_create_job():
    payload = _json_dict()
    try:
        return jsonify(engine.create_job(payload))
    except EngineUnavailableError as exc:
        return jsonify({"error": str(exc)}), 403
    except ModelNotReadyError as exc:
        return jsonify({"error": str(exc)}), 503
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.get("/api/jobs/<job_id>")
def api_get_job(job_id: str):
    job = engine.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found."}), 404
    return jsonify(job)


@app.post("/api/jobs/<job_id>/cancel")
def api_cancel_job(job_id: str):
    if not engine.cancel_job(job_id):
        return jsonify({"error": "Job not found."}), 404
    return jsonify({"ok": True})


@app.post("/api/upload-txt")
def api_upload_txt():
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify({"error": "No file selected."}), 400
    if not file.filename.lower().endswith(".txt"):
        return jsonify({"error": "Please upload a plain UTF-8 .txt file."}), 400
    raw = file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return jsonify({"error": "Could not read file as UTF-8 text. Save the .txt file with UTF-8 encoding."}), 400
    return jsonify({"filename": file.filename, "text": text, "chars": len(text)})


# ------------------------------------------------------------------ History & Audio Files
@app.get("/api/history")
def api_history():
    return jsonify({"items": engine.list_history()})


@app.get("/api/audio/<filename>")
def api_audio(filename: str):
    if not engine.is_valid_filename(filename):
        abort(404)
    target = (OUTPUTS_DIR / filename).resolve()
    if target.parent != OUTPUTS_DIR.resolve() or not target.is_file():
        abort(404)
    return send_from_directory(str(OUTPUTS_DIR), filename, conditional=True)


@app.get("/api/download/<filename>")
def api_download(filename: str):
    if not engine.is_valid_filename(filename):
        abort(404)
    target = (OUTPUTS_DIR / filename).resolve()
    if target.parent != OUTPUTS_DIR.resolve() or not target.is_file():
        abort(404)
    return send_from_directory(str(OUTPUTS_DIR), filename, as_attachment=True, download_name=filename)


@app.delete("/api/history/<filename>")
def api_delete(filename: str):
    if not engine.is_valid_filename(filename):
        return jsonify({"error": "Invalid filename."}), 400
    if not engine.delete_item(filename):
        return jsonify({"error": "File not found."}), 404
    return jsonify({"ok": True, "filename": filename})


OFFICIAL_KEY_URLS = {
    "gemini": "https://aistudio.google.com/apikey",
    "elevenlabs": "https://elevenlabs.io/app/settings/api-keys",
    "huggingface": "https://huggingface.co/settings/tokens",
    "colab": "https://colab.research.google.com/",
    "parler_license": "https://huggingface.co/ai4bharat/indic-parler-tts",
}


@app.get("/api/download-colab-notebook")
def api_download_colab_notebook():
    nb_path = ROOT / "colab_bangla_tts.ipynb"
    if not nb_path.is_file():
        abort(404)
    return send_from_directory(str(ROOT), "colab_bangla_tts.ipynb", as_attachment=True, download_name="colab_bangla_tts.ipynb")


@app.post("/api/open-key-page")
def api_open_key_page():
    payload = _json_dict()
    provider = str(payload.get("provider", "")).strip().lower()
    url = OFFICIAL_KEY_URLS.get(provider)
    if not url:
        return jsonify({"error": "Unknown provider."}), 400
    try:
        webbrowser.open(url, new=2)
        return jsonify({"ok": True, "url": url})
    except Exception as exc:
        return jsonify({"error": str(exc), "url": url}), 500


@app.post("/api/open-outputs")
def api_open_outputs():
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        if sys.platform == "win32":
            os.startfile(str(OUTPUTS_DIR))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(OUTPUTS_DIR)])
        else:
            subprocess.Popen(["xdg-open", str(OUTPUTS_DIR)])
        return jsonify({"ok": True, "path": str(OUTPUTS_DIR)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Bangla Voice Studio — Offline + Online Bengali TTS.")
    ap.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    ap.add_argument("--port", type=int, default=7860, help="Port number (default: 7860)")
    ap.add_argument("--threads", type=int, default=None, help="Override ONNX CPU threads for Indic Tiny")
    ap.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    if args.threads is not None:
        config_store.update({"cpu_threads": max(1, int(args.threads))})

    if engine.check_indic_ready():
        try:
            engine.load_indic()
        except Exception as exc:
            print(f"[WARN] Could not preload Indic Tiny TTS: {exc}")
    else:
        print("[WARN] Indic Tiny TTS model missing in ./model (you can still use Piper or online engines).")

    url = f"http://{args.host}:{args.port}"
    print(f"[SERVER] Bangla Voice Studio running at {url}")
    print(f"[SERVER] Output folder: {OUTPUTS_DIR}")
    print("[SERVER] Press Ctrl+C to stop.")

    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    app.run(host=args.host, port=args.port, debug=False, threaded=True, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
