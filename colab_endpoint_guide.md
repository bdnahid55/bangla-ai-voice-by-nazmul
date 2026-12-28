# Free GPU Endpoint Guide (Optional — For Near-ElevenLabs Bangla Voice Cloning)

Your local PC (AMD Ryzen 5 5600G, 7.4 GB RAM, CPU-only) runs **Indic Tiny TTS (offline)** and **Piper bn_BD (offline)** blazingly fast, and **Edge Neural (free online)** gives you natural Bangladeshi `Nabanita` and `Pradeep` voices with zero API keys.

If you ever want **near-ElevenLabs expressive voice cloning** using heavy GPU models like:
- `EMTIAZZ/bangladeshi-bangla-tts-chatterbox-888k` (MIT, ~2.16 GB+ weights)
- `actorcritic/IndicF5_Bangladeshi` (MIT, ~5.39 GB weights)
- `kawshikbuet17/bengali-cosyvoice3-tts` (Apache 2.0)

you can run that model on a **free Google Colab T4 GPU** (or any PC with an NVIDIA GPU) and expose a tiny HTTP endpoint that connects directly to **Admin & Keys → Custom GPU Endpoint** inside Bangla Voice Studio!

## Expected HTTP Contract

Bangla Voice Studio sends a `POST` request to your configured **Endpoint URL** with:

- Optional Header: `Authorization: Bearer <your-api-key>`
- Header: `Content-Type: application/json`
- Body:
  ```json
  {
    "text": "আপনার বাংলা লেখা",
    "voice": "default",
    "speed": 1.0,
    "seed": 42
  }
  ```

Your endpoint can return **either**:
1. Raw audio bytes (`Content-Type: audio/wav` or `audio/mpeg`), **or**
2. JSON: `{ "audio_base64": "<base64 wav or mp3>", "format": "wav" }`

## Minimal FastAPI Server Snippet (Run on your GPU machine / Colab)

```python
import io, secrets
import soundfile as sf
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

API_KEY = secrets.token_urlsafe(24)  # paste this into Admin & Keys
print("API_KEY:", API_KEY)

app = FastAPI()

class Req(BaseModel):
    text: str
    voice: str = "default"
    speed: float = 1.0
    seed: int | None = None

@app.post("/synthesize")
def synthesize(req: Req, authorization: str = Header(default="")):
    if authorization != f"Bearer {API_KEY}":
        raise HTTPException(status_code=401, detail="Invalid token")
    # Call your loaded IndicF5 / Chatterbox / CosyVoice3 model here:
    # wav, sr = model_synthesize(req.text, voice=req.voice, speed=req.speed, seed=req.seed)
    buf = io.BytesIO()
    sf.write(buf, wav, sr, format="WAV")
    return Response(content=buf.getvalue(), media_type="audio/wav")
```

Expose port `8000` with Cloudflare Tunnel / ngrok, then paste `https://<your-tunnel>/synthesize` and the `API_KEY` into **Admin & Keys → Custom Colab / GPU Endpoint** in Bangla Voice Studio.
