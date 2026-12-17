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
AI_EXPLANATION_VERSION = "v3"
AI_DISCLAIMER = (
    "AI dapat keliru. Penjelasan ini bukan diagnosis atau saran pengobatan; "
    "bicarakan hasil pemeriksaan dengan tenaga kesehatan."
)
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
        f'<section class="result-card"><div><h2>Skor prediksi</h2></div>'
        f'<div class="score-number"><span class="sr-only">{html.escape(score_text)}</span>'
        f'{rolling_value(score_text, 0)}</div></section>',
        unsafe_allow_html=True,
    )
    render_ai_assist(result)


def render_ai_assist(result: dict) -> None:
    score = float(result["score"])
    features = result.get("features") or {}
    calibration_method = result.get("calibration_method")
    explanation = (
        result.get("ai_explanation")
        if result.get("ai_explanation_version") == AI_EXPLANATION_VERSION
        else None
    )

    with st.container(border=True):
        st.markdown("#### Penjelasan umum dari AI")
        if calibration_method:
            if result.get("calibration_status") == "held_out_losses_improved":
                st.write(
                    f"Skor **{score:.0%}** adalah hasil prediksi model yang sudah dikalibrasi "
                    f"dengan metode {calibration_method}. Kalibrasi diperiksa pada data uji proyek "
                    "dan hasilnya membaik. Namun, angka ini bukan berarti kemungkinan pribadi Anda "
                    "mengalami diabetes sebesar itu dan bukan diagnosis."
                )
            elif result.get("calibration_status") == "held_out_losses_not_both_improved":
                st.write(
                    f"Skor **{score:.0%}** adalah hasil model dengan kalibrasi {calibration_method}, "
                    "tetapi pemeriksaan pada data uji belum menunjukkan hasil yang lebih baik. "
                    "Angka ini bukan berarti kemungkinan pribadi Anda mengalami diabetes sebesar itu "
                    "dan bukan diagnosis."
                )
            else:
                st.write(
                    f"Skor **{score:.0%}** adalah hasil model dengan kalibrasi {calibration_method}, "
                    "tetapi catatan pemeriksaan kalibrasinya belum tersedia. Angka ini bukan berarti "
                    "kemungkinan pribadi Anda mengalami diabetes sebesar itu dan bukan diagnosis."
                )
        else:
            st.write(
                f"Skor **{score:.0%}** adalah hasil prediksi model untuk kelas diabetes. File model "
                "yang terpasang belum mencatat proses kalibrasi. Angka ini bukan berarti kemungkinan "
                "pribadi Anda mengalami diabetes sebesar itu dan bukan diagnosis."
            )
        if features.get("smoking_history") == "current":
            st.write(
                "Anda memilih bahwa saat ini merokok. Mengurangi atau berhenti merokok dapat "
                "bermanfaat bagi kesehatan; tenaga kesehatan dapat membantu mencari dukungan."
            )
        if explanation:
            st.markdown(explanation)
        elif not cloudflare_is_configured():
            st.info("Penjelasan AI belum diaktifkan oleh pengelola.")
        else:
            try:
                with st.spinner("AI sedang menyiapkan penjelasan…"):
                    explanation = cached_general_score_explanation(
                        cloudflare_model_name(), AI_EXPLANATION_VERSION
                    )
                st.session_state.latest_result = {
                    **result,
                    "ai_explanation": explanation,
                    "ai_explanation_version": AI_EXPLANATION_VERSION,
                }
                st.markdown(explanation)
            except AIExplanationError as exc:
                st.error(str(exc), title="Penjelasan AI belum tersedia")

        st.info(AI_DISCLAIMER, icon=":material/medical_information:")


@st.cache_data(show_spinner=False, max_entries=1)
def cached_general_score_explanation(model: str, version: str) -> str:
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

    if not latest:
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

    with st.expander("Hitung BMI sederhana", expanded=False):
        st.caption(
            "Masukkan berat dan tinggi badan. BMI dihitung dengan rumus berat (kg) ÷ tinggi (m)². "
            "Kalkulator ini hanya menghitung angka BMI, bukan diagnosis."
        )
        bmi_columns = st.columns(2)
        with bmi_columns[0]:
            weight_kg = st.number_input(
                "Berat badan (kg)",
                min_value=0.0,
                max_value=300.0,
                value=0.0,
                step=0.5,
                key="bmi_calculator_weight",
            )
        with bmi_columns[1]:
            height_cm = st.number_input(
                "Tinggi badan (cm)",
                min_value=0.0,
                max_value=250.0,
                value=0.0,
                step=0.5,
                key="bmi_calculator_height",
            )
        if st.button("Hitung BMI", key="calculate_bmi", type="secondary"):
            if weight_kg <= 0 or height_cm <= 0:
                st.error("Isi berat dan tinggi badan lebih dari nol.")
            else:
                calculated_bmi = round(weight_kg / ((height_cm / 100) ** 2), 1)
                st.session_state.calculated_bmi = calculated_bmi
                bmi_limits = FEATURE_SPECS["bmi"]
                if bmi_limits["min"] <= calculated_bmi <= bmi_limits["max"]:
                    st.session_state["risk_input_bmi"] = calculated_bmi
                    st.success(
                        f"BMI Anda **{calculated_bmi:.1f}**. Nilai sudah dimasukkan ke kolom BMI di bawah."
                    )
                else:
                    st.session_state["risk_input_bmi"] = None
                    st.warning(
                        f"BMI terhitung **{calculated_bmi:.1f}**, di luar rentang masukan model "
                        f"({bmi_limits['min']}–{bmi_limits['max']}). Angka ini tidak dimasukkan ke prediksi."
                    )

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
                    number_input_args = {
                        "label": label,
                        "min_value": spec["min"],
                        "max_value": spec["max"],
                        "step": spec["step"],
                        "format": spec["format"],
                        "placeholder": "Kosongkan jika tidak tahu",
                        "help": spec["help"],
                    }
                    if feature == "bmi":
                        number_input_args["key"] = "risk_input_bmi"
                        if "risk_input_bmi" not in st.session_state:
                            number_input_args["value"] = None
                    else:
                        number_input_args["value"] = None
                    entered[feature] = st.number_input(**number_input_args)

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
                    "calibration_method": model_package.get("calibration_method"),
                    "calibration_metrics": model_package.get("calibration_metrics", {}),
                    "calibration_status": model_package.get("calibration_status"),
                    "features": entered,
                }
            except Exception as exc:
                st.error("Model belum dapat digunakan. Pengelola perlu memeriksa file model dan versinya.")
                with st.expander("Detail teknis"):
                    st.code(str(exc))

    result = st.session_state.get("latest_result")
    if result:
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
