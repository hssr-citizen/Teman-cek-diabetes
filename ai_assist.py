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
                    "Jelaskan arti skor prediksi model diabetes dengan bahasa Indonesia yang mudah "
                    "dipahami orang awam. Terangkan bahwa skor bukan berarti peluang pribadi seseorang "
                    "terkena diabetes sebesar angka itu. Bila model diuji dan dikalibrasi dengan data "
                    "yang sesuai, skor dapat membantu membandingkan kelompok dengan skor sejenis, tetapi "
                    "bukan kepastian atau diagnosis untuk seorang individu. Jika kalibrasi belum diketahui, "
                    "katakan bahwa skor belum dapat dianggap sebagai peluang yang andal. "
                    "Jangan mengulang atau mengarang angka, jangan menyebut seseorang kemungkinan besar "
                    "terkena diabetes, jangan memberi kategori risiko, dan jangan memberi saran pengobatan. "
                    "Jawab 2 kalimat singkat."
                ),
            },
            {
                "role": "user",
                "content": "Jelaskan secara umum bagaimana memahami skor prediksi model diabetes.",
            },
        ],
        "chat_template_kwargs": {"enable_thinking": False},
        "max_tokens": 240,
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
        try:
            error_payload = json.loads(exc.read().decode("utf-8"))
            api_errors = error_payload.get("errors") or []
            api_error = api_errors[0] if api_errors and isinstance(api_errors[0], dict) else {}
            api_code = api_error.get("code")
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
            api_error = {}
            api_code = None
        if api_code == 3036:
            message = "Kuota gratis Workers AI hari ini sudah habis. Coba lagi setelah kuota reset."
        elif api_code == 3040:
            message = "Layanan AI sedang penuh. Coba lagi beberapa saat lagi."
        if exc.code in (401, 403):
            message = "Token atau izin Workers AI tidak valid. Pengelola perlu memeriksa Secrets."
        elif exc.code == 429 and api_code not in (3036, 3040):
            message = "Workers AI membatasi permintaan sementara. Tunggu sebentar lalu coba lagi."
        elif exc.code != 429 and exc.code not in (401, 403):
            message = f"Layanan AI belum dapat digunakan (HTTP {exc.code})."
        raise AIExplanationError(message) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise AIExplanationError(
            "Tidak dapat terhubung ke layanan AI. Periksa koneksi atau coba lagi nanti."
        ) from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AIExplanationError("Layanan AI mengirim jawaban yang tidak dapat dibaca.") from exc

    if not response_data.get("success"):
        errors = response_data.get("errors") or []
        error = errors[0] if errors and isinstance(errors[0], dict) else {}
        code = error.get("code")
        if code == 3036:
            raise AIExplanationError(
                "Kuota gratis Workers AI hari ini sudah habis. Coba lagi setelah kuota reset."
            )
        if code == 3040:
            raise AIExplanationError(
                "Layanan AI sedang penuh. Coba lagi beberapa saat lagi."
            )
        detail = str(error.get("message") or "Permintaan tidak diterima oleh Cloudflare.")[:240]
        suffix = f" (kode {code})" if code is not None else ""
        raise AIExplanationError(f"Workers AI menolak permintaan{suffix}: {detail}")

    result = response_data.get("result") or {}
    answer = result.get("response", "") if isinstance(result, dict) else ""
    if not answer and isinstance(result, dict):
        choices = result.get("choices") or []
        for choice in choices:
            if not isinstance(choice, dict):
                continue
            message = choice.get("message") or {}
            answer = message.get("content", "") if isinstance(message, dict) else ""
            if answer:
                break
    if isinstance(answer, list):
        answer = " ".join(
            item.get("text", "")
            for item in answer
            if isinstance(item, dict) and isinstance(item.get("text"), str)
        )
    answer = answer.strip() if isinstance(answer, str) else ""
    if not answer:
        raise AIExplanationError(
            "Cloudflare menerima permintaan, tetapi format teks jawabannya tidak dikenali. "
            "Pengelola perlu memeriksa versi model atau log aplikasi."
        )
    return answer
