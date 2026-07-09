import os
from groq import Groq
from app.core.config import settings
from typing import Optional, Iterator

# Initialize singleton client
_client: Optional[Groq] = None

def get_groq_client() -> Groq:
    global _client
    if not _client:
        api_key = settings.GROQ_API_KEY
        if not api_key:
            # Fallback if testing without key
            api_key = "dummy"
        _client = Groq(api_key=api_key, timeout=10.0)
    return _client

def call_llm(prompt: str, system_prompt: str = "You are a helpful AI workspace assistant.", response_format: Optional[dict] = None) -> str:
    client = get_groq_client()
    try:
        kwargs = {
            "model": "llama-3.1-8b-instant",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3
        }
        if response_format:
            kwargs["response_format"] = response_format
            
        response = client.chat.completions.create(**kwargs)
        return response.choices[0].message.content
    except Exception as e:
        return f"Error connecting to LLM: {str(e)}"

def call_llm_stream(prompt: str, system_prompt: str = "You are a helpful AI workspace assistant.") -> Iterator[str]:
    client = get_groq_client()
    try:
        stream = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            stream=True
        )
        for chunk in stream:
            if chunk.choices[0].delta.content is not None:
                yield chunk.choices[0].delta.content
    except Exception as e:
        yield f"\n[Stream Error: {str(e)}]"
