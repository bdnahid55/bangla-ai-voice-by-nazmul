# বাংলা ভয়েস স্টুডিও (Bangla Voice Studio)

A **free, combined Offline + Online Bengali (বাংলা) Text-to-Speech Studio** built with Python, Flask, ONNX Runtime, Edge Neural, ElevenLabs, Google Gemini TTS, and an optional Custom GPU endpoint—complete with an **Admin & Keys** panel, live setting impact guides, recommended presets, dialogue mode, and long-script progress tracking.

## Available Voice Engines (Switchable in the Panel)

### Offline (100% Free · Local CPU · Zero Internet)
1. **Indic Tiny TTS (Bengali)** — `model/` (95.5 MB ONNX)
   - Best offline pronunciation (**2.1% CER**), **Male & Female** Kolkata voices, **24 kHz**, **25–30× faster than real time** on CPU, built-in Bengali numbers/dates/Banglish conversion.
2. **Piper `bn_BD` (16 Bangladeshi Voices)** — `models_piper/` (73.2 MB ONNX)
   - **16 distinct Bangladeshi (`bn_BD`) speakers** (`0–15`), ultra-fast offline CPU inference. Downloadable/checkable inside **Admin & Keys**.

### Online (Internet Required · Optional)
3. **Edge Neural (Free, No API Key)**
   - Genuine neural **Bangladeshi** voices (`bn-BD-NabanitaNeural` Female, `bn-BD-PradeepNeural` Male) plus West Bengal (`bn-IN-TanishaaNeural`, `bn-IN-BashkarNeural`). Much more natural prosody than small offline CPU models. *(Uses Microsoft Edge's unofficial Read Aloud endpoint — no SLA.)*
4. **ElevenLabs (API Key)**
   - Manage your API key, **Model ID** (`eleven_v4`, `eleven_v4_turbo`, or `eleven_v3` — note v2 does **not** support Bengali), **Voice ID**, stability, and similarity boost directly inside **Admin & Keys**. Includes **Test & Load Voices**.
5. **Google Gemini TTS (API Key)**
   - Works with a free-tier Google AI Studio API key (`gemini-3.8-flash-tts`, editable). Set a delivery instruction (e.g., `"Speak naturally in standard Bangladeshi Bengali."`) in **Admin & Keys**.
6. **Custom Colab / GPU Endpoint**
   - Connect a free Google Colab T4 GPU running heavy open-source models like `EMTIAZZ/bangladeshi-bangla-tts-chatterbox-888k` or `actorcritic/IndicF5_Bangladeshi` (see [colab_endpoint_guide.md](colab_endpoint_guide.md)).

## Quick Start (Windows)

Double-click **`start.bat`**, or run:

```powershell
.\.venv\Scripts\python.exe app.py
```

Open **`http://127.0.0.1:7860`**.

## Key Features

- **Admin & Keys Tab**: Update/mask/clear API keys (`config/settings.json`, gitignored), test connections, load ElevenLabs voices, toggle **Offline Mode Lock** (blocks all outbound requests), change default engine, tune CPU threads (`1–12`), raise max script length up to **100,000 characters**, download Piper `bn_BD`, and clean up `outputs/`.
- **Live Setting Guides & Best Presets**: Every slider and dropdown explains in plain text what happens when changed. Click **Natural Narration**, **News Reader**, **Audiobook (Long)**, **Expressive Story**, or **Fast Draft** to apply recommended values immediately.
- **Long-Script Engine & Progress Bar**: Smart paragraph/sentence/clause chunking, live progress (`Chunk X / Y`, elapsed time, ETA), **Cancel** button, lossless volume balancing (`−1 dBFS`), and seamless WAV/MP3/OGG export via `ffmpeg`.
- **Multi-Voice Dialogue Mode**: Turn on **Multi-voice dialogue tags** and write lines with `[female]:`, `[male]:`, `[nabanita]:`, `[pradeep]:`, or `[speaker 0]:` to generate multi-speaker scripts automatically.
- **Tips for Bengali Clock Times**: Write `১০টা ৩০ মিনিটে` instead of `১০:৩০ মিনিটে` when using Indic Tiny TTS (since `১০:৩০` already expands to `দশটা ত্রিশ মিনিট`).

## Security & Licenses

- API keys are stored only locally inside `config/settings.json` (excluded by `.gitignore`) and are never echoed back in plaintext to the browser (masked previews only).
- **Indic Tiny TTS (`sulabhkatiyar/indic-tiny-tts-bengali`)**: acoustic weights CC-BY-4.0 (AI4Bharat Rasa); Vocos vocoder & runtime code MIT.
- **Piper `bn_BD` (`rhasspy/piper-voices`)**: MIT License.
