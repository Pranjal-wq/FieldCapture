"""Lists Gemini models your key can call. Pick one that supports generateContent, set FC_MODEL."""
import backend  # loads .env
from google import genai

client = genai.Client()  # keep a reference: a temporary client is closed by GC mid-iteration
for m in client.models.list():
    if "generateContent" in (m.supported_actions or []): print(m.name.removeprefix("models/"))
