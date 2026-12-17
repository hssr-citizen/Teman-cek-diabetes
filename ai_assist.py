"""AI explanation for the general meaning of a model score.

The user's score and health inputs are intentionally never passed to this module.
"""

from __future__ import annotations

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import streamlit as st


OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"
DEFAULT_OPENAI_MODEL = "gpt-6-luna"


class AIExplanationError(RuntimeError):
    """Raised when an optional AI explanation cannot be generated."""


def _setting(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value:
        return value.strip()
    try:
        value = st.secrets.get(name, default)
    except Exception:
        value = default
    return str(value).strip()


def openai_is_configured() -> bool:
    return bool(_setting("OPENAI_API_KEY"))


def openai_model_name() -> str:
    model = _setting("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", model):
        raise AIExplanationError("Nama model AI pada Secrets tidak valid.")
    return model


def explain_general_score_with_openai(model: str) -> str:
    """Request a reusable general explanation without user-specific data."""
    api_key = _setting("OPENAI_API_KEY")
    if not api_key:
        raise AIExplanationError("AI assist belum diaktifkan oleh pengelola.")

    payload = {
        "model": model,
        "instructions": (
            "Jelaskan secara umum, dengan bahasa Indonesia yang mudah dipahami orang awam, "
            "apa arti skor keluaran model klasifikasi biner. Tekankan bahwa skor model bukan "
            "risiko medis pribadi, bukan diagnosis, dan tidak boleh dipakai untuk menentukan "
            "pengobatan. Sebutkan bahwa kalibrasi model perlu diperiksa sebelum skor ditafsirkan "
            "sebagai probabilitas yang andal, dan sarankan membahas pemeriksaan dengan tenaga "
            "kesehatan. Jangan mengarang informasi atau memberi saran medis khusus. Jawab dalam "
            "2 sampai 3 kalimat singkat."
        ),
        "input": "Jelaskan secara umum bagaimana memahami skor prediksi model diabetes.",
        "max_output_tokens": 180,
    }
    request = Request(
        OPENAI_RESPONSES_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=25) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in (401, 403):
            message = "Kunci atau izin OpenAI API tidak valid. Pengelola perlu memeriksa Secrets."
        elif exc.code == 429:
            message = "Kuota atau batas penggunaan OpenAI API tercapai. Coba lagi nanti."
        else:
            message = f"Layanan AI belum dapat digunakan (HTTP {exc.code})."
        raise AIExplanationError(message) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AIExplanationError(
            "Tidak dapat terhubung ke layanan AI. Periksa koneksi atau coba lagi nanti."
        ) from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AIExplanationError("Layanan AI mengirim jawaban yang tidak dapat dibaca.") from exc

    answer_parts = []
    for item in response_data.get("output", []):
        if item.get("type") != "message":
            continue
        for part in item.get("content", []):
            if part.get("type") == "output_text" and part.get("text"):
                answer_parts.append(part["text"].strip())
    answer = "\n\n".join(part for part in answer_parts if part)
    if not answer:
        raise AIExplanationError("AI belum menghasilkan penjelasan. Silakan coba lagi.")
    return answer
