"""Lists Gemini models your key can call. Pick one that supports generateContent, set FC_MODEL."""
from google import genai
for m in genai.Client().models.list():
    if "generateContent" in (m.supported_actions or []): print(m.name.removeprefix("models/"))
