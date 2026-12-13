from __future__ import annotations

import html
from pathlib import Path
import re

import streamlit as st

from app_config import FEATURE_LABELS, FEATURE_SPECS, MODEL_LABELS


ROOT = Path(__file__).resolve().parent
STYLE_PATH = ROOT / "assets" / "style.css"
DATA_FILE = ROOT / "data" / "diabetes.csv"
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


def risk_band(score: float) -> tuple[str, str, str]:
    if score < 0.35:
        return "Skor model lebih rendah", "band-low", "Di bawah 35%"
    if score < 0.65:
        return "Skor model menengah", "band-mid", "35–64%"
    return "Skor model lebih tinggi", "band-high", "65% ke atas"


def render_risk_result(result: dict) -> None:
    score = float(result["score"])
    label, css_class, range_label = risk_band(score)
    score_text = f"{score:.0%}"
    st.markdown(
        f'<section class="result-card {css_class}"><div><div class="eyebrow">HASIL SKOR MODEL</div>'
        f'<h2>{label}</h2><p>Rentang tampilan: {range_label}. Ini skor dari model, bukan diagnosis atau risiko klinis.</p>'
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


def page_dashboard(suite: dict | None) -> None:
    latest = st.session_state.get("latest_result") if suite else None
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
    elif suite is None:
        st.markdown(
            '<div class="callout"><div><div class="eyebrow">MODE UI</div>'
            '<h2>Cek skor sedang disiapkan</h2>'
            '<p>Tim pengelola sedang menyiapkan data latihan. Anda tidak perlu mengunggah atau mengatur data.</p></div></div>',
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
            '<h2>Belum ada hasil di sesi ini</h2><p>Masukkan informasi yang Anda ketahui untuk melihat skor model dan saran langkah berikutnya.</p></div></div>',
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


def page_prediction(suite: dict | None) -> None:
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

    with st.form("risk_input_form"):
        selected_model = suite["default_model"] if suite is not None else None
        st.caption("Masukkan nilai dari pemeriksaan atau informasi yang Anda ketahui. Kolom yang tidak diketahui boleh dikosongkan.")

        left, right = st.columns(2)
        entered: dict[str, float | None] = {}
        for index, (feature, spec) in enumerate(FEATURE_SPECS.items()):
            target = left if index % 2 == 0 else right
            with target:
                entered[feature] = st.number_input(
                    FEATURE_LABELS[feature],
                    min_value=spec["min"],
                    max_value=spec["max"],
                    value=None,
                    step=spec["step"],
                    format=spec["format"],
                    placeholder="Kosongkan jika tidak tahu",
                    help=spec["help"],
                )
        st.caption("Umur dan glukosa sebaiknya diisi. Kolom lain boleh dikosongkan; model akan memperkirakan nilai kosong dari data latihan.")
        submitted = st.form_submit_button(
            "Hitung skor model",
            type="primary",
            width="stretch",
            disabled=suite is None,
        )

    if suite is None:
        st.info("Form ini tampil sebagai pratinjau UI. Prediksi akan aktif setelah tim pengelola menyiapkan data latihan di aplikasi.")
        return

    if submitted:
        if entered["Age"] is None or entered["Glucose"] is None:
            st.error("Isi umur dan glukosa agar model dapat menghitung skor.")
        else:
            score = float(suite["models"][selected_model].predict_score(entered))
            st.session_state.latest_result = {
                "score": score,
                "model": selected_model,
                "model_label": MODEL_LABELS[selected_model],
                "features": entered,
            }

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


def page_guide(suite: dict | None) -> None:
    hero(
        "Panduan singkat sebelum memakai skor.",
        "Ketahui data, fitur, dan batas aplikasi agar hasil dibaca dengan tepat.",
        "PANDUAN & BATASAN",
    )
    left, right = st.columns(2)
    with left:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown("#### Data dan fitur")
        if suite is None:
            st.markdown(
                "Data latihan sedang disiapkan oleh tim pengelola. Pengguna tidak perlu mengunggah atau mengatur dataset. "
                "Untuk saat ini, halaman aplikasi dapat dijelajahi tanpa data tersebut."
            )
        else:
            st.markdown(
                "Aplikasi mempelajari dataset publik **Pima Indians Diabetes**. Dataset memiliki "
                f"**{suite['n_rows']:,} catatan** dan delapan fitur: kehamilan, glukosa, tekanan darah, "
                "ketebalan lipatan kulit, insulin, BMI, fungsi silsilah diabetes, dan umur."
            )
        st.markdown(
            "Jika beberapa hasil pengukuran kosong pada data latihan, aplikasi mengisinya dengan nilai tengah "
            "agar model dapat bekerja."
        )
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown("#### Batas dan penggunaan")
        st.markdown(
            "Dataset berasal dari perempuan berusia 21 tahun ke atas dari kelompok Pima. "
            "Ukuran dan cakupan dataset terbatas, serta tidak mewakili latar, sistem layanan, "
            "atau populasi Indonesia. Model belum dinilai oleh tenaga kesehatan."
        )
        st.markdown(
            "Gunakan sebagai demonstrasi pembelajaran. Hasil tidak mendiagnosis diabetes, "
            "tidak menggantikan tes laboratorium, dan tidak boleh menjadi dasar untuk memulai "
            "atau menghentikan perawatan."
        )
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("#### Arti informasi yang diminta")
    guide_rows = [
        f"| {FEATURE_LABELS[key]} | {spec['unit']} |"
        for key, spec in FEATURE_SPECS.items()
    ]
    st.markdown("| Informasi | Satuan |\n|:--|:--|\n" + "\n".join(guide_rows))
    st.markdown(
        '<div class="notice">Masukan yang Anda ketik tidak disimpan ke file atau basis data oleh aplikasi. '
        'Skor dan nilai masukan berada di memori sesi browser selama sesi masih aktif. Pita skor '
        '&lt;35%, 35–64%, dan ≥65% hanya pembagian visual aplikasi, bukan batas klinis yang tervalidasi. '
        'Contoh referensi data: <a href="https://github.com/jbrownlee/Datasets/blob/master/pima-indians-diabetes.names" target="_blank">keterangan dataset Pima Indians Diabetes</a>.</div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    page = render_header()
    suite = None
    if DATA_FILE.is_file():
        try:
            with st.spinner("Melatih dan membandingkan tiga model…"):
                data = cached_data(DATA_FILE.read_bytes())
                suite = cached_model_suite(data)
        except Exception as exc:
            st.error("Data latihan belum dapat digunakan.")
            st.caption("Pengelola perlu memeriksa file data/diabetes.csv.")
            with st.expander("Detail teknis"):
                st.code(str(exc))

    if page == "Ringkasan":
        page_dashboard(suite)
    elif page == "Cek risiko":
        page_prediction(suite)
    else:
        page_guide(suite)


@st.cache_data(show_spinner=False)
def cached_data(uploaded_csv: bytes) -> object:
    from modeling import load_diabetes_data

    return load_diabetes_data(uploaded_csv)


@st.cache_resource(show_spinner=False)
def cached_model_suite(data: object) -> dict:
    from modeling import train_model_suite

    return train_model_suite(data)


if __name__ == "__main__":
    main()
