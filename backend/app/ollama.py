"""Only send built-in, synthetic case descriptions to an explicitly selected local model."""

from typing import get_args

import httpx
from fastapi import HTTPException

from .simulation import CASES, Mode


def call(path, payload=None):
    with httpx.Client(
        base_url="http://127.0.0.1:11434", trust_env=False, timeout=25 if payload else 2
    ) as client:
        result = client.post(path, json=payload) if payload else client.get(path)
        result.raise_for_status()
        return result.json()


def available():
    try:
        names = [
            m["name"]
            for m in call("/api/tags")["models"]
            if not m.get("remote_host") and not m.get("remote_model")
        ]
        return {
            "online": True,
            "models": [
                n for n in get_args(Mode.model_fields["model"].annotation)[1:] if n in names
            ],
        }
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return {"online": False, "models": []}


def propose(model, scenario):
    if model not in available()["models"]:
        raise HTTPException(409, "Selected local model unavailable. Switch to simulation.")
    try:
        output = call(
            "/api/generate",
            dict(
                model=model,
                stream=False,
                options={"temperature": 0, "num_predict": 24, "num_ctx": 2048},
                prompt=(
                    "Match the task title to one case. Return only its ID, without quotes.\n"
                    + "\n".join(f"{key}: {case['title']}" for key, case in CASES.items())
                    + f"\nTask: {CASES[scenario]['title']}\nID:"
                ),
            ),
        )["response"].strip()
        if output in CASES:
            return output
    except (httpx.HTTPError, KeyError, ValueError, AttributeError, TypeError):
        pass
    raise HTTPException(502, "Local model did not return a valid proposal.")
