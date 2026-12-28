# বাংলা ভয়েস স্টুডিও (Bangla Voice Studio)

A **100% free, local, offline** Bengali (বাংলা) Text-to-Speech web panel built with Python, Flask, and **Indic Tiny TTS (Bengali)** running via **ONNX Runtime** (no GPU, no PyTorch, no API keys, no internet needed after setup).

## Features

- **Natural Bengali speech (24 kHz)** — powered by `sulabhkatiyar/indic-tiny-tts-bengali` (22.5M parameters, ~90 MB total, 2.10% CER on FLORES-200 news).
- **Male & Female voices** — switch between `নারী কণ্ঠ (Female)` and `পুরুষ কণ্ঠ (Male)`.
- **Runs fast on CPU** — optimized ONNX Runtime execution, no NVIDIA GPU required.
- **100% offline** — model files live inside `./model/` and all CSS/JS/icons are local (no CDNs). Runtime sets `HF_HUB_OFFLINE=1`.
- **Smart Bengali text handling** — automatically reads numbers, dates (`12/05/2026`), times (`10:30`), decimals, percentages, English words, and long multi-paragraph scripts.
- **Banglish mode (opt-in)** — `Auto` converts romanised Bengali words while keeping English words in mixed text; `Native` converts romanised Bengali lines.
- **Export WAV, MP3, or OGG** — WAV works natively via Python stdlib; MP3/OGG use your local `ffmpeg` when installed.
- **File input & output history** — import UTF-8 `.txt` files, preview how text will be read aloud, play/scrub generated audio, download files, open the `outputs/` folder, or delete old clips.
- **Clean local studio panel** — automatic light/dark theme matching your OS (plus a manual toggle), responsive layout, keyboard shortcut (`Ctrl+Enter` to generate).

## Quick Start (Windows)

Just double-click **`start.bat`**, or run in PowerShell:

```powershell
.\.venv\Scripts\python.exe app.py
```

Then open **http://127.0.0.1:7860** (opens automatically unless you pass `--no-browser`).

## First-Time Setup (if moving to another PC)

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe download_model.py
```

After `download_model.py` finishes (~90 MB), you can disconnect from the internet permanently.

## Tips for the Most Natural Output

- Use **Bengali script** (বাংলা) and natural punctuation (`।`, `,`, `?`, `!`) — commas and `।` create realistic breathing pauses.
- Adjust **Speed** (`0.85x–1.15x` sounds very natural for narration), **Quality Steps** (`4` default is very fast; try `8–12` for extra polish), **Variation** (temperature), and **Sentence Pause**.
- Click **Preview reading** to verify how dates, numbers, English words, or Banglish words are expanded before generating.
- For clock times with a suffix, write `১০টা ৩০ মিনিটে` instead of `১০:৩০ মিনিটে` (since `১০:৩০` already expands to `দশটা ত্রিশ মিনিট`).
- Use a fixed **Seed** number when you want repeatable takes.
- Press **`Ctrl + Enter`** inside the text box to generate immediately.

## CLI Options

```powershell
.\.venv\Scripts\python.exe app.py --port 8080 --threads 4 --no-browser
```

## Model Credits & License

This app uses [`sulabhkatiyar/indic-tiny-tts-bengali`](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-bengali):
- Acoustic model weights: **CC-BY-4.0** (credit: Sulabh Katiyar; trained on **AI4Bharat Rasa**, CC-BY-4.0).
- Vocoder weights: **Vocos** (`charactr/vocos-mel-24khz`), **MIT License**.
- Runtime package (`indic_tiny_tts/`): **MIT License** (romanised-input tables under `textnorm/_data/romanised/` are derived from Dakshina v1.0 / Aksharantar, **CC BY-SA 4.0**).

See `model/LICENSE.md` for full third-party notices.

## Note on Voice Style & Alternatives

`indic-tiny-tts-bengali` delivers a clean, calm reading voice ideal for CPU-only PCs with ~8 GB RAM. If you later move to a PC with a dedicated NVIDIA GPU and want expressive voice cloning or Bangladeshi-dialect fine-tunes, heavier open-source options exist on Hugging Face (such as `ai4bharat/IndicF5`, `actorcritic/IndicF5_Bangladeshi`, `EMTIAZZ/bangladeshi-bangla-tts-vits`, and `ai4bharat/indic-parler-tts`).
