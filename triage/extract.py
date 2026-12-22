"""Call a local Ollama model and validate what comes back."""
import json
import os
import time
import urllib.request
from dataclasses import dataclass

from pydantic import ValidationError

from .schema import SYSTEM_PROMPT, Extraction


@dataclass
class Result:
    extraction: Extraction | None  # None when the reply failed validation
    raw: str
    seconds: float
    prompt_tokens: int
    output_tokens: int


def ollama_chat(model: str, message: str) -> dict:
    host = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        "format": Extraction.model_json_schema(),
        "stream": False,
        "options": {"temperature": 0, "seed": 1},
    }
    request = urllib.request.Request(
        f"{host}/api/chat", data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def extract(message: str, model: str, chat=ollama_chat) -> Result:
    started = time.perf_counter()
    reply = chat(model, message)
    seconds = time.perf_counter() - started
    raw = reply["message"]["content"]
    try:
        extraction = Extraction.model_validate_json(raw)
    except ValidationError:
        extraction = None
    return Result(extraction, raw, seconds,
                  reply.get("prompt_eval_count", 0), reply.get("eval_count", 0))
