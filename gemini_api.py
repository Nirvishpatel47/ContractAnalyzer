"""
gemini_api.py
Reuses your existing Gemini_Api_connection.py logic exactly.
Stubs added only for missing Security modules so the project runs standalone with max 10 files.
"""

import os
import logging
from dotenv import load_dotenv

from google import genai
from groq import Groq

load_dotenv()

# Stub for your Security.get_secretes
def load_env_from_secret(key: str) -> str:
    return os.getenv(key)

# Stub for your Security.Advance_Logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("GeminiAPI")

GEMINI_CHAT_MODEL = "gemini-2.5-flash-lite"
GEMINI_EMBEDDING_MODEL = "gemini-embedding-2"
GROQ_CHAT_MODEL = "llama-3.3-70b-versatile"


class GeminiFunctions:
    def __init__(self):
        api_key = load_env_from_secret("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env file")
        self.gemini_client = genai.Client(api_key=api_key)

        groq_key = load_env_from_secret("GROQ_API_KEY")
        if not groq_key:
            raise ValueError("GROQ_API_KEY not found in .env file")
        self.groq_client = Groq(api_key=groq_key)

    async def generate_response(self, query: str) -> str:
        """
        Primary: Gemini
        Fallback: Groq (on rate limit / quota issues)
        Exactly as in your original file.
        """
        try:
            response = self.gemini_client.models.generate_content(
                model=GEMINI_CHAT_MODEL,
                contents=query
            )
            return response.text

        except Exception as e:
            error_text = str(e).lower()
            logger.error(f"Gemini.generate_response error: {e}")

            # Broader fallback triggers: rate limits + transient server errors (503, overload, etc.)
            # This ensures Groq backup kicks in for temporary Gemini unavailability (like high demand)
            fallback_triggers = [
                "429", "rate limit", "quota", "resource exhausted", "too many requests",
                "503", "502", "500", "unavailable", "service unavailable",
                "overloaded", "high demand", "temporarily unavailable", "internal error"
            ]
            should_fallback = any(trigger in error_text for trigger in fallback_triggers)

            if not should_fallback:
                return ""
            logger.warning("Gemini unavailable / rate limited. Switching to Groq fallback.")

        try:
            completion = self.groq_client.chat.completions.create(
                model=GROQ_CHAT_MODEL,
                messages=[{"role": "user", "content": query}],
                temperature=0.7
            )
            return completion.choices[0].message.content

        except Exception as groq_error:
            logger.error(f"Groq.generate_response error: {groq_error}")
            return ""

    async def groq_response(self, query: str) -> str:
        """Direct Groq call (kept from your original for flexibility)."""
        completion = self.groq_client.chat.completions.create(
            model=GROQ_CHAT_MODEL,
            messages=[{"role": "user", "content": query}],
            temperature=0.7
        )
        return completion.choices[0].message.content


# Quick test (optional)
async def main():
    ai = GeminiFunctions()
    response = await ai.groq_response("Hello from Contract Analyzer!")
    print(response)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())