import os
import json
import logging
import httpx
from typing import Dict, Any, Optional, List
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIProvider:
    def __init__(self):
        self.groq_api_key = settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
        self.groq_model = settings.GROQ_MODEL or "llama-3.3-70b-versatile"
        self.ollama_base_url = settings.OLLAMA_BASE_URL
        self.ollama_model = settings.OLLAMA_MODEL

    async def generate_text(self, prompt: str, system_prompt: str = "You are an elite academic AI assistant at EduAI University.") -> str:
        # Check Groq API Key
        if self.groq_api_key:
            try:
                headers = {
                    "Authorization": f"Bearer {self.groq_api_key}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": self.groq_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.4,
                    "max_tokens": 4096
                }
                async with httpx.AsyncClient(timeout=45.0) as client:
                    resp = await client.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        return data["choices"][0]["message"]["content"]
                    else:
                        logger.warning(f"Groq API returned status {resp.status_code}: {resp.text}")
            except Exception as e:
                logger.error(f"Groq API request failed: {e}")

        # Try Ollama Fallback
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.ollama_base_url}/api/chat",
                    json={
                        "model": self.ollama_model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": prompt}
                        ],
                        "stream": False
                    }
                )
                if resp.status_code == 200:
                    return resp.json()["message"]["content"]
        except Exception:
            pass

        # Return fallback heuristic output
        return ""

    async def generate_json(self, prompt: str, system_prompt: str) -> Optional[Dict[str, Any]]:
        raw_text = await self.generate_text(
            prompt=f"{prompt}\n\nIMPORTANT: Respond with ONLY a valid, parseable JSON object. Do not enclose in backticks or markdown if possible.",
            system_prompt=f"{system_prompt}\nYou are a strict JSON generator. Never include conversational text outside the JSON."
        )
        if not raw_text:
            return None

        # Clean JSON if wrapped in markdown code fence
        cleaned = raw_text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Repair attempt: locate first { and last }
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1:
                try:
                    return json.loads(cleaned[start:end+1])
                except json.JSONDecodeError:
                    pass
            logger.error("Failed to parse JSON response from LLM")
            return None

ai_provider = AIProvider()
