"""
groq_client.py
Standalone Groq API helper — imported by routes, NOT by app.py.
Keeps circular imports impossible.
"""

import os, json, re
from groq import Groq


# ... existing imports ...

def call_groq(prompt: str) -> dict:
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a professional medical assistant AI. "
                    "Always respond with valid JSON only. "
                    "At the end of your diagnosis text, you MUST include: "
                    "'DISCLAIMER: This is an AI-powered analysis for informational purposes only. "
                    "Not a substitute for professional medical advice.'"
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_tokens=800,
    )
    # ... rest of your parsing code ...
    raw = response.choices[0].message.content.strip()
    # Strip accidental ```json fences
    raw = re.sub(r"^```json|^```|```$", "", raw, flags=re.MULTILINE).strip()
    return json.loads(raw)
