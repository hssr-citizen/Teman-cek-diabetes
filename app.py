from __future__ import annotations

import html
from pathlib import Path
import re

import streamlit as st

from app_config import FEATURE_LABELS, FEATURE_SPECS, MODEL_LABELS


ROOT = Path(__file__).resolve().parent
STYLE_PATH = ROOT / "assets" / "style.css"
DATA_FILE = ROOT / "data" / "diabetes.csv"
PAGES = ["Ringkasan", "Cek risiko", "Evaluasi model", "Panduan"]
PAGE_KEYS = {
    "Ringkasan": "ringkasan",
    "Cek risiko": "cek_risiko",
    "Evaluasi model": "evaluasi_model",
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
    slots = st.columns([1.4, 1.0, 1.05, 1.55, 0.85, 1.05], gap="small")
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
                use_container_width=True,
                on_click=navigate_to,
                args=(destination,),
            )
    with slots[5]:
        st.markdown('<div class="privacy-pill">● Data sesi saja</div>', unsafe_allow_html=True)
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
    st.markdown(
        f'<section class="result-card {css_class}"><div><div class="eyebrow">HASIL SKOR MODEL</div>'
        f'<h2>{label}</h2><p>Rentang tampilan: {range_label}. Ini skor dari model, bukan diagnosis atau risiko klinis.</p>'
        f'<div class="result-model">Model: {result["model_label"]}</div></div>'
        f'<div class="score-number">{score:.0%}</div></section>',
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


def metric_card(label: str, value: str, note: str, icon: str, delay_ms: int = 0) -> None:
    safe_value = html.escape(value)
    animated_value = rolling_value(value, delay_ms)
    st.markdown(
        f'<div class="metric-card" style="--stagger-delay:{delay_ms}ms"><div class="metric-top"><span>{html.escape(label)}</span>'
        f'<span class="metric-icon" aria-hidden="true">{html.escape(icon)}</span></div>'
        f'<div class="metric-value"><span class="sr-only">{safe_value}</span>{animated_value}</div>'
        f'<div class="metric-note">{html.escape(note)}</div></div>',
        unsafe_allow_html=True,
    )


def navigate_to(page: str) -> None:
    st.session_state.main_navigation = page


def page_dashboard(suite: dict | None) -> None:
    latest = st.session_state.get("latest_result") if suite else None
    hero(
        "Kenali hasil skrining, lalu pilih langkah berikutnya.",
        "Cek awal yang sederhana untuk membantu Anda memahami keluaran model dan meninjau batasnya.",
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
            "Evaluasi ulang dengan data terbaru",
            type="primary",
            key="recheck_top",
            on_click=navigate_to,
            args=("Cek risiko",),
        )
    elif suite is None:
        st.markdown(
            '<div class="callout"><div><div class="eyebrow">MODE UI</div>'
            '<h2>UI siap, model sedang disiapkan</h2>'
            '<p>Semua halaman dapat dibuka. Tim pengelola akan menambahkan data latihan; Anda cukup mengisi informasi yang diminta.</p></div>'
            '<div class="callout-icon">＋</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="callout"><div><div class="eyebrow">MULAI DI SINI</div>'
            '<h2>Belum ada hasil di sesi ini</h2><p>Masukkan data yang Anda ketahui untuk melihat skor model dan saran langkah berikutnya.</p></div>'
            '<div class="callout-icon">＋</div></div>',
            unsafe_allow_html=True,
        )
        st.button(
            "Mulai cek risiko",
            type="primary",
            key="start_check",
            on_click=navigate_to,
            args=("Cek risiko",),
        )

    st.markdown("#### Gambaran model")
    if suite is None:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            metric_card("Data latihan", "—", "Sedang disiapkan", "▦", 0)
        with c2:
            metric_card("Model", "3", "Akan aktif setelah data siap", "⌘", 40)
        with c3:
            metric_card("Model awal", "—", "Belum tersedia", "✦", 80)
        with c4:
            metric_card("Hasil evaluasi", "—", "Muncul setelah data siap", "↗", 120)
        st.markdown(
            '<div class="section-card"><div class="eyebrow">LANGKAH SELANJUTNYA</div>'
            '<h3>Anda cukup mengisi informasi yang diminta</h3>'
            '<p>Data latihan dikelola oleh pengembang. Pengguna tidak perlu mengunggah atau mengatur dataset.</p></div>',
            unsafe_allow_html=True,
        )
        return

    import pandas as pd
    import plotly.express as px

    best = suite["default_model"]
    best_metrics = suite["test_metrics"][best]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Data latihan", f"{suite['n_rows']:,}", "Catatan yang dipakai model", "▦", 0)
    with c2:
        metric_card("Model", "3", "Tiga cara membaca pola", "⌘", 40)
    with c3:
        metric_card("Model awal", MODEL_LABELS[best], "Dipilih dari pemeriksaan awal", "✦", 80)
    with c4:
        metric_card("Kemampuan membedakan", f"{best_metrics['auc']:.2f}", "Nilai pemeriksaan model", "↗", 120)

    left, right = st.columns([1.3, 1])
    with left:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown("#### Tiga model, satu perbandingan")
        comparison = pd.DataFrame(
            [
                {
                    "Model": MODEL_LABELS[name],
                    "Kemampuan membedakan": suite["test_metrics"][name]["auc"],
                    "Kasus positif ditemukan": suite["test_metrics"][name]["recall"],
                    "Kasus negatif dikenali": suite["test_metrics"][name]["specificity"],
                }
                for name in suite["model_order"]
            ]
        )
        chart = px.bar(
            comparison.melt(id_vars="Model", var_name="Metrik", value_name="Nilai"),
            x="Model",
            y="Nilai",
            color="Metrik",
            barmode="group",
            color_discrete_sequence=["#68D9C2", "#D8ED88", "#8CB89C"],
            range_y=[0, 1],
        )
        chart.update_layout(
            height=300,
            margin=dict(l=4, r=4, t=8, b=8),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend_title_text="",
            font=dict(color="#173D2B"),
            yaxis_title="Nilai (0–1)",
            xaxis_title="",
        )
        st.plotly_chart(chart, use_container_width=True, config={"displayModeBar": False})
        st.markdown('</div>', unsafe_allow_html=True)
    with right:
        st.markdown(
            '<div class="section-card"><div class="eyebrow">PRIORITAS MEMBACA</div>'
            '<h3>Lihat kasus yang ditemukan dan yang terlewat</h3>'
            '<p><b>Kasus positif ditemukan</b> menghitung berapa banyak catatan positif yang dikenali model. '
            '<b>Kasus negatif dikenali</b> menghitung berapa banyak catatan negatif yang dikenali dengan benar.</p>'
            '<div class="soft-note">Metrik ini berasal dari satu pemisahan data dan tidak menjamin kinerja pada orang atau populasi lain.</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="notice"><b>Catatan cakupan data</b><br>Dataset latihan Pima Indians berisi perempuan berusia '
        '21 tahun ke atas dari kelompok Pima. Hasilnya tidak mewakili populasi Indonesia secara umum. '
        'Gunakan aplikasi ini untuk edukasi proyek, bukan keputusan kesehatan.</div>',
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
            use_container_width=True,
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


def page_evaluation(suite: dict | None) -> None:
    hero(
        "Lihat seberapa baik model mengenali pola.",
        "Bandingkan hasil tiga model dengan bahasa yang lebih sederhana.",
        "EVALUASI MODEL",
    )
    st.markdown(
        '<div class="notice"><b>Cara membaca:</b> Angka membandingkan hasil model pada data latihan yang disisihkan. '
        'Angka ini membantu melihat pola model, tetapi bukan bukti bahwa model cocok untuk pemeriksaan kesehatan.</div>',
        unsafe_allow_html=True,
    )
    if suite is None:
        st.info("Data latihan sedang disiapkan oleh tim pengelola. Hasil perbandingan akan muncul setelah model dilatih.")
        status_columns = st.columns(3)
        for column, name in zip(status_columns, MODEL_LABELS.values()):
            with column:
                st.markdown(
                    f'<div class="section-card model-status"><b>{html.escape(name)}</b>'
                    '<span>Menunggu data latihan</span></div>',
                    unsafe_allow_html=True,
                )
        return

    import pandas as pd
    import plotly.express as px
    rows = []
    for name in suite["model_order"]:
        metrics = suite["test_metrics"][name]
        rows.append(
            {
                "Algoritma": MODEL_LABELS[name],
                "Kemampuan membedakan": metrics["auc"],
                "Ketepatan keseluruhan": metrics["accuracy"],
                "Kasus positif ditemukan": metrics["recall"],
                "Kasus negatif dikenali": metrics["specificity"],
                "Ketepatan tanda positif": metrics["precision"],
                "Keseimbangan hasil": metrics["f1"],
            }
        )
    metrics_table = pd.DataFrame(rows).set_index("Algoritma")
    st.dataframe(
        metrics_table.style.format("{:.3f}"),
        use_container_width=True,
        height=165,
    )

    chart_data = metrics_table.reset_index().melt(id_vars="Algoritma", var_name="Metrik", value_name="Nilai")
    chart = px.line(
        chart_data,
        x="Metrik",
        y="Nilai",
        color="Algoritma",
        markers=True,
        color_discrete_sequence=["#68D9C2", "#D8ED88", "#B0D1A8"],
        range_y=[0, 1],
    )
    chart.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend_title_text="",
        font=dict(color="#173D2B"),
        yaxis_title="Nilai (0–1)",
        xaxis_title="",
    )
    st.plotly_chart(chart, use_container_width=True, config={"displayModeBar": False})

    st.markdown("#### Rincian hasil yang benar dan keliru")
    st.caption("Baris menunjukkan hasil sebenarnya di data latihan; kolom menunjukkan tebakan model.")
    cols = st.columns(3)
    for column, name in zip(cols, suite["model_order"]):
        counts = suite["test_metrics"][name]
        with column:
            st.markdown('<div class="section-card">', unsafe_allow_html=True)
            st.markdown(f"**{MODEL_LABELS[name]}**")
            matrix = pd.DataFrame(
                [[counts["tn"], counts["fp"]], [counts["fn"], counts["tp"]]],
                index=["Aktual: tidak", "Aktual: ya"],
                columns=["Prediksi: tidak", "Prediksi: ya"],
            )
            st.dataframe(matrix, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

    st.caption(
        f"Pemeriksaan memakai {suite['n_test']:,} catatan yang tidak dipakai saat model belajar. "
        "Angka kategori memakai batas skor 50% untuk keperluan perbandingan."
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
    elif page == "Evaluasi model":
        page_evaluation(suite)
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
