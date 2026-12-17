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


DEFAULT_CLOUDFLARE_MODEL = "@cf/google/gemma-4-26b-a4b-it"
CLOUDFLARE_API_BASE = "https://api.cloudflare.com/client/v4/accounts"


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


def cloudflare_is_configured() -> bool:
    return bool(_setting("CLOUDFLARE_ACCOUNT_ID") and _setting("CLOUDFLARE_API_TOKEN"))


def cloudflare_model_name() -> str:
    model = _setting("CLOUDFLARE_MODEL", DEFAULT_CLOUDFLARE_MODEL)
    if not re.fullmatch(r"@[A-Za-z0-9._-]{1,40}/[A-Za-z0-9._/-]{1,100}", model):
        raise AIExplanationError("Nama model Cloudflare pada Secrets tidak valid.")
    return model


def explain_general_score_with_cloudflare(model: str) -> str:
    """Request a reusable general explanation without user-specific data."""
    account_id = _setting("CLOUDFLARE_ACCOUNT_ID")
    api_token = _setting("CLOUDFLARE_API_TOKEN")
    if not account_id or not api_token:
        raise AIExplanationError("AI assist belum diaktifkan oleh pengelola.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,64}", account_id):
        raise AIExplanationError("Account ID Cloudflare pada Secrets tidak valid.")

    endpoint = f"{CLOUDFLARE_API_BASE}/{account_id}/ai/run/{model}"
    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "Jelaskan secara umum, dengan bahasa Indonesia yang mudah dipahami orang awam, "
                    "apa arti skor keluaran model klasifikasi biner. Tekankan bahwa skor model bukan "
                    "risiko medis pribadi, bukan diagnosis, dan tidak boleh dipakai untuk menentukan "
                    "pengobatan. Sebutkan bahwa kalibrasi model perlu diperiksa sebelum skor ditafsirkan "
                    "sebagai probabilitas yang andal, dan sarankan membahas pemeriksaan dengan tenaga "
                    "kesehatan. Jangan mengarang informasi atau memberi saran medis khusus. Jawab dalam "
                    "2 sampai 3 kalimat singkat."
                ),
            },
            {
                "role": "user",
                "content": "Jelaskan secara umum bagaimana memahami skor prediksi model diabetes.",
            },
        ],
        "max_tokens": 180,
        "temperature": 0.2,
    }
    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=25) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in (401, 403):
            message = "Token atau izin Workers AI tidak valid. Pengelola perlu memeriksa Secrets."
        elif exc.code == 429:
            message = "Batas gratis Workers AI sedang tercapai. Coba lagi setelah kuota harian reset."
        else:
            message = f"Layanan AI belum dapat digunakan (HTTP {exc.code})."
        raise AIExplanationError(message) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AIExplanationError(
            "Tidak dapat terhubung ke layanan AI. Periksa koneksi atau coba lagi nanti."
        ) from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AIExplanationError("Layanan AI mengirim jawaban yang tidak dapat dibaca.") from exc

    answer = (response_data.get("result") or {}).get("response", "").strip()
    if not response_data.get("success") or not answer:
        raise AIExplanationError("AI belum menghasilkan penjelasan. Silakan coba lagi.")
    return answer
