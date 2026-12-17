from __future__ import annotations

import html
from pathlib import Path
import re

import joblib
import streamlit as st

from ai_assist import (
    AIExplanationError,
    cloudflare_is_configured,
    cloudflare_model_name,
    explain_general_score_with_cloudflare,
)

from app_config import (
    BINARY_FEATURES,
    BINARY_LABELS,
    CATEGORY_LABELS,
    CATEGORICAL_FALLBACKS,
    FEATURE_LABELS,
    FEATURE_SPECS,
)


ROOT = Path(__file__).resolve().parent
STYLE_PATH = ROOT / "assets" / "style.css"
MODEL_FILE = ROOT / "model_diabetes_terpilih.joblib"
PAGES = ["Ringkasan", "Cek risiko", "Panduan"]
PAGE_KEYS = {
    "Ringkasan": "ringkasan",
    "Cek risiko": "cek_risiko",
    "Panduan": "panduan",
}

st.set_page_config(
    page_title="Teman Cek Diabetes",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if STYLE_PATH.exists():
    st.markdown(f"<style>{STYLE_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_header() -> str:
    slots = st.columns([1.5, 1.15, 1.15, 1.15], gap="small")
    page = st.session_state.get("main_navigation", "Ringkasan")
    with slots[0]:
        st.markdown(
            '<div class="brand"><span class="brand-mark">✓</span>'
            '<span>teman cek <b>diabetes</b></span></div>',
            unsafe_allow_html=True,
        )
    for index, destination in enumerate(PAGES, start=1):
        with slots[index]:
            st.button(
                destination,
                key=f"nav_{PAGE_KEYS[destination]}",
                type="primary" if page == destination else "secondary",
                width="stretch",
                on_click=navigate_to,
                args=(destination,),
            )
    return page


def hero(title: str, subtitle: str, eyebrow: str = "TEMAN CEK DIABETES") -> None:
    st.markdown(
        f'<section class="hero"><div class="eyebrow">{eyebrow}</div>'
        f'<h1>{title}</h1><p>{subtitle}</p></section>',
        unsafe_allow_html=True,
    )


def render_risk_result(result: dict) -> None:
    score = float(result["score"])
    score_text = f"{score:.0%}"
    st.markdown(
        f'<section class="result-card"><div><div class="eyebrow">HASIL ANDA</div>'
        f'<h2>Skor prediksi model</h2><p>Angka ini adalah keluaran model, bukan persentase risiko medis atau diagnosis. '
        f'Keandalannya sebagai probabilitas perlu diperiksa terlebih dahulu.</p>'
        f'<div class="result-model">Model: {result["model_label"]}</div></div>'
        f'<div class="score-number"><span class="sr-only">{html.escape(score_text)}</span>'
        f'{rolling_value(score_text, 0)}</div></section>',
        unsafe_allow_html=True,
    )
    st.info(
        "Langkah berikutnya: bila Anda khawatir atau memiliki faktor risiko, bicarakan hasil ini "
        "dengan tenaga kesehatan dan tanyakan pemeriksaan gula darah yang sesuai. Jangan mengubah "
        "obat atau perawatan berdasarkan skor aplikasi."
    )
    render_ai_assist(result)


def render_ai_assist(result: dict) -> None:
    score = float(result["score"])

    with st.container(border=True):
        st.markdown("#### Arti skor ini")
        st.write(
            f"Skor **{score:.0%}** adalah keluaran model untuk kelas diabetes. "
            "Angka ini bukan berarti peluang pribadi Anda terkena diabetes sebesar angka tersebut. "
            "Model belum dipastikan terkalibrasi sebagai probabilitas medis dan tidak dapat "
            "menentukan diagnosis."
        )
        st.markdown("#### AI assist")
        st.caption(
            "AI akan menjelaskan makna umum skor model. Pertanyaan umum dikirim ke Cloudflare Workers AI; "
            "angka skor, nama model, dan informasi yang Anda isi tidak dikirim. Penggunaan API "
            "menggunakan jatah gratis harian Cloudflare."
        )

        if not cloudflare_is_configured():
            st.info(
                "AI assist belum diaktifkan oleh pengelola. Penjelasan dasar di atas tetap dapat "
                "digunakan."
            )
            return

        minor_permission = st.checkbox(
            "Saya berusia 18 tahun atau lebih, atau menggunakan AI ini dengan izin orang tua/wali.",
            key="ai_assist_age_permission",
        )
        if st.button(
            "Buat penjelasan umum dengan AI",
            key="explain_score_with_ai",
            icon=":material/auto_awesome:",
            type="secondary",
            width="stretch",
            disabled=bool(result.get("ai_explanation")) or not minor_permission,
        ):
            try:
                with st.spinner("AI sedang menyiapkan penjelasan…"):
                    explanation = cached_general_score_explanation(cloudflare_model_name())
                st.session_state.latest_result = {
                    **result,
                    "ai_explanation": explanation,
                }
                result = st.session_state.latest_result
            except AIExplanationError as exc:
                st.error(str(exc), title="Penjelasan AI belum tersedia")

        if explanation := result.get("ai_explanation"):
            st.markdown("**Penjelasan dari AI**")
            st.markdown(explanation)
            st.caption(
                "AI dapat keliru. Penjelasan ini bukan diagnosis atau saran pengobatan; "
                "bicarakan hasil pemeriksaan dengan tenaga kesehatan."
            )


@st.cache_data(show_spinner=False, max_entries=1)
def cached_general_score_explanation(model: str) -> str:
    """Reuse one generic explanation across visitors to limit API usage."""
    return explain_general_score_with_cloudflare(model)


def rolling_value(value: str, delay_ms: int) -> str:
    if not re.fullmatch(r"[\d,.%]+", value):
        return html.escape(value)

    parts = []
    digit_index = 0
    for character in value:
        if character.isdigit():
            stack = "".join(f"<span>{digit}</span>" for digit in range(10))
            parts.append(
                f'<span class="roll-clip"><span class="roll-track" '
                f'style="--roll-digit:{character};--roll-delay:{delay_ms + digit_index * 40}ms">'
                f'{stack}</span></span>'
            )
            digit_index += 1
        else:
            parts.append(f'<span class="roll-symbol">{html.escape(character)}</span>')
    return '<span class="rolling-value" aria-hidden="true">' + "".join(parts) + "</span>"


def navigate_to(page: str) -> None:
    st.session_state.main_navigation = page


def page_dashboard(model_available: bool) -> None:
    latest = st.session_state.get("latest_result") if model_available else None
    hero(
        "Mulai dengan langkah yang mudah dipahami.",
        "Isi informasi pemeriksaan yang Anda ketahui untuk melihat skor model dan saran langkah berikutnya.",
        "RUANG CEK KESEHATAN",
    )

    if latest:
        render_risk_result(latest)
        st.markdown("#### Prioritas Anda")
        st.markdown(
            '<div class="priority-row"><span class="priority-number">01</span>'
            '<div><b>Tinjau skor bersama tenaga kesehatan</b><p>Skor model belum menggantikan pemeriksaan dan penilaian klinis.</p></div>'
            '<span class="status-tag">Langkah lanjutan</span></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Cek kembali dengan data baru",
            type="primary",
            key="recheck_top",
            on_click=navigate_to,
            args=("Cek risiko",),
        )
    elif not model_available:
        st.markdown(
            '<div class="callout"><div><div class="eyebrow">MODE UI</div>'
            '<h2>Model prediksi belum tersedia</h2>'
            '<p>Pengelola perlu menambahkan file model terlatih. CSV latihan tidak perlu disimpan di aplikasi.</p></div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Baca panduan",
            key="open_guide",
            on_click=navigate_to,
            args=("Panduan",),
        )
    else:
        st.markdown(
            '<div class="callout"><div><div class="eyebrow">MULAI DI SINI</div>'
            '<h2>Model siap digunakan</h2><p>Masukkan informasi yang Anda ketahui untuk melihat skor prediksi model dan saran langkah berikutnya.</p></div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Mulai cek risiko",
            type="primary",
            key="start_check",
            on_click=navigate_to,
            args=("Cek risiko",),
        )

    st.markdown(
        '<div class="notice"><b>Perlu diingat</b><br>Skor aplikasi bukan diagnosis dan tidak menggantikan pemeriksaan tenaga kesehatan. '
        'Bila khawatir dengan kesehatan Anda, bicarakan langkah selanjutnya dengan tenaga kesehatan.</div>',
        unsafe_allow_html=True,
    )


def page_prediction(model_available: bool) -> None:
    hero(
        "Cek skor dari data yang Anda punya.",
        "Isi informasi yang Anda ketahui, lalu tinjau hasil beserta penjelasannya.",
        "CEK RISIKO",
    )
    st.markdown(
        '<div class="notice"><b>Sebelum mulai:</b> Hasil aplikasi bukan diagnosis. Data latihan disiapkan pengelola. '
        'Data yang Anda masukkan hanya digunakan selama sesi browser ini.</div>',
        unsafe_allow_html=True,
    )

    st.caption("Nilai yang tidak diketahui boleh dikosongkan. Skor ini hanya keluaran model.")
    if not model_available:
        st.warning("Form aktif setelah pengelola menambahkan model terlatih ke aplikasi.")

    feature_order = [
        "gender",
        "age",
        "hypertension",
        "heart_disease",
        "smoking_history",
        "bmi",
        "hba1c_level",
        "blood_glucose_level",
    ]
    entered: dict[str, object] = {}
    with st.form("risk_input_form"):
        columns = st.columns(2)
        for index, feature in enumerate(feature_order):
            column = columns[index % 2]
            label = FEATURE_LABELS[feature]
            with column:
                if feature in CATEGORICAL_FALLBACKS:
                    options = list(CATEGORICAL_FALLBACKS[feature])
                    if feature == "smoking_history":
                        options.remove("unknown")
                        options.insert(0, "unknown")
                    else:
                        options.insert(0, None)
                    entered[feature] = st.selectbox(
                        label,
                        options,
                        format_func=lambda value: (
                            "Tidak diketahui" if value is None else CATEGORY_LABELS.get(value, value)
                        ),
                        help="Pilih yang paling sesuai. Jika tidak tahu, pilih Tidak diketahui.",
                    )
                elif feature in BINARY_FEATURES:
                    entered[feature] = st.selectbox(
                        label,
                        [None, 0, 1],
                        format_func=lambda value: "Tidak diketahui" if value is None else BINARY_LABELS[value],
                        help="Pilih Ya atau Tidak berdasarkan informasi yang Anda ketahui.",
                    )
                else:
                    spec = FEATURE_SPECS[feature]
                    entered[feature] = st.number_input(
                        label,
                        min_value=spec["min"],
                        max_value=spec["max"],
                        value=None,
                        step=spec["step"],
                        format=spec["format"],
                        placeholder="Kosongkan jika tidak tahu",
                        help=spec["help"],
                    )

        st.caption("Isi usia. HbA1c dan kadar glukosa darah boleh dikosongkan jika tidak diketahui.")
        submitted = st.form_submit_button(
            "Hitung skor model",
            type="primary",
            width="stretch",
            disabled=not model_available,
        )

    if submitted:
        if entered["age"] is None:
            st.error("Isi usia agar model dapat menghitung skor.")
        else:
            try:
                model_package = load_model_package(str(MODEL_FILE), MODEL_FILE.stat().st_mtime)
                feature_names = model_package["feature_names"]
                values = {
                    feature: (
                        int(entered["bmi"] is None)
                        if feature == "bmi_missing"
                        else (float("nan") if entered.get(feature) is None else entered.get(feature))
                    )
                    for feature in feature_names
                }

                import pandas as pd

                input_row = pd.DataFrame([values], columns=feature_names)
                pipeline = model_package["pipeline"]
                if not hasattr(pipeline, "predict_proba"):
                    raise ValueError("Model terpilih tidak menyediakan skor kelas 1.")

                score = float(pipeline.predict_proba(input_row)[0, 1])
                st.session_state.latest_result = {
                    "score": score,
                    "model_label": model_package.get("selected_model", "Model terlatih"),
                    "features": entered,
                }
            except Exception as exc:
                st.error("Model belum dapat digunakan. Pengelola perlu memeriksa file model dan versinya.")
                with st.expander("Detail teknis"):
                    st.code(str(exc))

    result = st.session_state.get("latest_result")
    if result:
        st.markdown("#### Hasil terbaru")
        render_risk_result(result)
        st.button(
            "Kembali ke ringkasan",
            key="back_to_summary",
            on_click=navigate_to,
            args=("Ringkasan",),
        )


def page_guide(model_available: bool) -> None:
    hero(
        "Panduan singkat sebelum memakai skor.",
        "Ketahui data, fitur, dan batas aplikasi agar hasil dibaca dengan tepat.",
        "PANDUAN & BATASAN",
    )
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.markdown("#### Data dan fitur")
            st.markdown(
                "Data latihan dan model disiapkan oleh pengelola. Anda cukup mengisi informasi yang diminta; "
                "tidak perlu mengunggah atau memilih dataset."
            )
            st.markdown(
                "Jika suatu angka tidak diketahui, Anda boleh mengosongkannya. Model akan mengisi nilai kosong "
                "dengan cara yang sama seperti saat model dilatih."
            )
            st.markdown(
                "Status model: **siap digunakan**." if model_available else "Status model: **belum dipasang**."
            )
    with right:
        with st.container(border=True):
            st.markdown("#### Batas dan penggunaan")
            st.markdown(
                "Aplikasi ini untuk edukasi dan skrining awal. Hasilnya bukan diagnosis, bukan saran pengobatan, "
                "dan tidak menggantikan pemeriksaan tenaga kesehatan."
            )
            st.markdown(
                "Bicarakan hasil atau kekhawatiran kesehatan Anda dengan tenaga kesehatan. Jangan memulai, "
                "mengubah, atau menghentikan obat berdasarkan skor aplikasi."
            )

    st.markdown("#### Arti informasi yang diminta")
    guide_rows = [
        f"| {FEATURE_LABELS[key]} | {spec['unit']} |"
        for key, spec in FEATURE_SPECS.items()
    ]
    guide_rows.extend([
        f"| {FEATURE_LABELS['gender']} | Perempuan, laki-laki, atau tidak diketahui |",
        f"| {FEATURE_LABELS['hypertension']} | Ya, tidak, atau tidak diketahui |",
        f"| {FEATURE_LABELS['heart_disease']} | Ya, tidak, atau tidak diketahui |",
        f"| {FEATURE_LABELS['smoking_history']} | Tidak pernah, pernah sebelumnya, saat ini, atau tidak diketahui |",
    ])
    st.markdown("| Informasi | Satuan/pilihan |\n|:--|:--|\n" + "\n".join(guide_rows))
    st.markdown(
        '<div class="notice">Masukan yang Anda ketik tidak disimpan ke file atau basis data oleh aplikasi. '
        'Nilai masukan hanya berada di memori sesi browser selama sesi masih aktif. Skor prediksi model belum tentu '
        'terkalibrasi sebagai probabilitas yang andal dan tidak boleh dibaca sebagai persentase risiko medis.</div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    page = render_header()
    model_available = MODEL_FILE.is_file()

    if page == "Ringkasan":
        page_dashboard(model_available)
    elif page == "Cek risiko":
        page_prediction(model_available)
    else:
        page_guide(model_available)


@st.cache_resource(show_spinner="Menyiapkan model prediksi…")
def load_model_package(model_path: str, modified_at: float) -> dict:
    del modified_at  # Change time invalidates the cache when the model file is replaced.
    return joblib.load(model_path)


if __name__ == "__main__":
    main()
