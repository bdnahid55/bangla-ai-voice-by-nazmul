"""Local offline Bengali Text-to-Speech web studio (Flask server)."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from tts_engine import (
    OUTPUTS_DIR,
    BengaliTTSEngine,
    ModelNotReadyError,
)

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB upload limit for .txt files

engine = BengaliTTSEngine()


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/info")
def api_info():
    return jsonify(engine.get_info())


@app.post("/api/preview-text")
def api_preview_text():
    payload = request.get_json(silent=True) or {}
    try:
        data = engine.preview_text(
            text=str(payload.get("text", "")),
            romanised=str(payload.get("romanised", "off")),
        )
        return jsonify(data)
    except ModelNotReadyError as exc:
        return jsonify({"error": str(exc)}), 503
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/api/synthesize")
def api_synthesize():
    payload = request.get_json(silent=True) or {}
    raw_seed = payload.get("seed")
    seed = None
    if raw_seed not in (None, ""):
        try:
            seed = int(raw_seed)
        except (TypeError, ValueError):
            return jsonify({"error": "Seed must be a whole number (or leave blank)."}), 400

    try:
        result = engine.synthesize(
            text=str(payload.get("text", "")),
            voice=str(payload.get("voice", "female")),
            speed=float(payload.get("speed", 1.0)),
            steps=int(payload.get("steps", 4)),
            temperature=float(payload.get("temperature", 0.667)),
            pause_ms=int(payload.get("pause_ms", 150)),
            romanised=str(payload.get("romanised", "off")),
            output_format=str(payload.get("format", "wav")),
            normalize_volume=bool(payload.get("normalize_volume", True)),
            seed=seed,
            custom_name=str(payload.get("filename", "")),
        )
        return jsonify(result)
    except ModelNotReadyError as exc:
        return jsonify({"error": str(exc)}), 503
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Generation failed: {exc}"}), 500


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
    deleted = engine.delete_item(filename)
    if not deleted:
        return jsonify({"error": "File not found."}), 404
    return jsonify({"ok": True, "filename": filename})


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
    ap = argparse.ArgumentParser(description="Offline Bengali Text-to-Speech local studio.")
    ap.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    ap.add_argument("--port", type=int, default=7860, help="Port number (default: 7860)")
    ap.add_argument("--threads", type=int, default=None, help="ONNX CPU threads (default: auto)")
    ap.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    if args.threads is not None:
        engine.threads = max(1, int(args.threads))

    try:
        engine.load()
    except ModelNotReadyError as exc:
        print(f"[ERROR] {exc}")
        return 1

    url = f"http://{args.host}:{args.port}"
    print(f"[SERVER] Bangla Voice Studio running offline at {url}")
    print(f"[SERVER] Output folder: {OUTPUTS_DIR}")
    print("[SERVER] Press Ctrl+C to stop.")

    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    app.run(host=args.host, port=args.port, debug=False, threaded=True, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
