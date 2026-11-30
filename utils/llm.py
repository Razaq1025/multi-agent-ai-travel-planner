import os
import time
from typing import Type, TypeVar
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv(override=True)

T = TypeVar("T", bound=BaseModel)


def get_gemini_client() -> genai.Client:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing from environment variables (.env).")
    return genai.Client(api_key=api_key)


def generate_structured(
    prompt: str,
    response_schema: Type[T],
    system_instruction: str = "",
    retries: int = 2,
) -> T:
    """
    Calls Gemini with Pydantic schema enforcement and automatic fallback
    if the primary model experiences transient 503 high-demand spikes.
    """
    client = get_gemini_client()
    primary_model = (os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite").strip()
    models_to_try = [primary_model]
    for fallback in ("gemini-3.8-flash", "gemini-3.1-flash-lite"):
        if fallback not in models_to_try:
            models_to_try.append(fallback)

    config = types.GenerateContentConfig(
        system_instruction=system_instruction or None,
        response_mime_type="application/json",
        response_schema=response_schema,
        temperature=0.3,
    )

    last_error: Exception | None = None
    for model_name in models_to_try:
        for attempt in range(retries + 1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                if response.parsed is not None:
                    return response.parsed
                return response_schema.model_validate_json(response.text)
            except Exception as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(1.0 * (attempt + 1))

    raise RuntimeError(f"Gemini structured generation failed after retries: {last_error}")