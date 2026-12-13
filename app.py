from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from modeling import (
    FEATURE_LABELS,
    FEATURE_SPECS,
    MODEL_LABELS,
    load_diabetes_data,
    train_model_suite,
)


ROOT = Path(__file__).resolve().parent
STYLE_PATH = ROOT / "assets" / "style.css"

st.set_page_config(
    page_title="Teman Cek Diabetes",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if STYLE_PATH.exists():
    st.markdown(f"<style>{STYLE_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def render_header() -> str:
    brand, navigation, privacy = st.columns([1.15, 3.6, 1.25])
    with brand:
        st.markdown(
            '<div class="brand"><span class="brand-mark">✓</span>'
            '<span>teman cek <b>diabetes</b></span></div>',
            unsafe_allow_html=True,
        )
    with navigation:
        page = st.radio(
            "Navigasi utama",
            ["Ringkasan", "Cek risiko", "Evaluasi model", "Panduan"],
            horizontal=True,
            label_visibility="collapsed",
            key="main_navigation",
        )
    with privacy:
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


def metric_card(label: str, value: str, note: str, icon: str) -> None:
    st.markdown(
        f'<div class="metric-card"><div class="metric-top"><span>{label}</span>'
        f'<span class="metric-icon">{icon}</span></div><div class="metric-value">{value}</div>'
        f'<div class="metric-note">{note}</div></div>',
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
            '<h2>UI siap, dataset belum diunggah</h2>'
            '<p>Semua halaman dapat dibuka. Unggah CSV di bagian Sumber data untuk melatih model dan mengaktifkan prediksi.</p></div>'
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
            metric_card("Data pembelajaran", "—", "Belum ada dataset", "▦")
        with c2:
            metric_card("Algoritma", "3", "Menunggu data untuk dilatih", "⌘")
        with c3:
            metric_card("Model awal", "—", "Belum tersedia", "✦")
        with c4:
            metric_card("AUC data uji", "—", "Muncul setelah model dilatih", "↗")
        st.markdown(
            '<div class="section-card"><div class="eyebrow">LANGKAH SELANJUTNYA</div>'
            '<h3>Tambahkan CSV saat ingin mencoba prediksi</h3>'
            '<p>UI tidak mengunduh atau menyimpan dataset secara otomatis. Unggah CSV dengan delapan fitur dan kolom target '
            '<code>Outcome</code> bernilai 0 atau 1 melalui panel Sumber data.</p></div>',
            unsafe_allow_html=True,
        )
        return

    best = suite["default_model"]
    best_metrics = suite["test_metrics"][best]
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Data pembelajaran", f"{suite['n_rows']:,}", "Catatan pada dataset publik", "▦")
    with c2:
        metric_card("Algoritma", "3", "Logistic · Forest · XGBoost", "⌘")
    with c3:
        metric_card("Model awal", MODEL_LABELS[best], "Dipilih dari validasi AUC", "✦")
    with c4:
        metric_card("AUC data uji", f"{best_metrics['auc']:.2f}", "Skor pemisahan pada data uji", "↗")

    left, right = st.columns([1.3, 1])
    with left:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.markdown("#### Tiga model, satu perbandingan")
        comparison = pd.DataFrame(
            [
                {
                    "Model": MODEL_LABELS[name],
                    "AUC": suite["test_metrics"][name]["auc"],
                    "Recall": suite["test_metrics"][name]["recall"],
                    "Spesifisitas": suite["test_metrics"][name]["specificity"],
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
            '<h3>Perhatikan kemampuan menemukan kasus positif</h3>'
            '<p><b>Recall</b> menunjukkan proporsi kasus positif di data uji yang berhasil ditandai model. '
            '<b>Spesifisitas</b> menunjukkan proporsi kasus negatif yang dikenali dengan benar.</p>'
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
        "Pilih model, isi pengukuran yang diketahui, lalu tinjau hasil beserta konteksnya.",
        "CEK RISIKO",
    )
    st.markdown(
        '<div class="notice"><b>Sebelum mulai:</b> Skor model bukan diagnosis. Saat dataset dilatih, '
        'cakupan Pima hanya perempuan berusia 21 tahun ke atas dan hasil tidak tervalidasi untuk populasi Indonesia. '
        'Data yang Anda masukkan hanya digunakan selama sesi browser ini.</div>',
        unsafe_allow_html=True,
    )

    with st.form("risk_input_form"):
        if suite is not None:
            selected_label = st.selectbox(
                "Algoritma prediksi",
                [MODEL_LABELS[name] for name in suite["model_order"]],
                index=suite["model_order"].index(suite["default_model"]),
                help="Model awal menggunakan AUC validasi untuk memilih kandidat; Anda dapat membandingkan model lain.",
            )
            selected_model = next(name for name in suite["model_order"] if MODEL_LABELS[name] == selected_label)
        else:
            selected_model = None
            st.selectbox("Algoritma prediksi", list(MODEL_LABELS.values()), disabled=True)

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
        st.info("Form ini tampil sebagai pratinjau UI. Unggah CSV pada panel Sumber data untuk melatih model dan mengaktifkan prediksi.")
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
        "Lihat cara tiga algoritma bekerja.",
        "Bandingkan hasil pada data uji yang tidak dipakai saat model belajar.",
        "EVALUASI MODEL",
    )
    st.markdown(
        '<div class="notice"><b>Cara membaca:</b> AUC merangkum pemisahan dua kelas; recall fokus pada temuan positif; '
        'spesifisitas fokus pada pengenalan negatif. Nilai ini adalah evaluasi proyek, bukan validasi klinis.</div>',
        unsafe_allow_html=True,
    )
    if suite is None:
        st.info("Belum ada dataset. Halaman evaluasi siap digunakan setelah CSV diunggah dan model selesai dilatih.")
        st.dataframe(
            pd.DataFrame(
                {
                    "Algoritma": list(MODEL_LABELS.values()),
                    "Status": ["Menunggu dataset"] * len(MODEL_LABELS),
                }
            ),
            hide_index=True,
            use_container_width=True,
        )
        return
    rows = []
    for name in suite["model_order"]:
        metrics = suite["test_metrics"][name]
        rows.append(
            {
                "Algoritma": MODEL_LABELS[name],
                "AUC": metrics["auc"],
                "Akurasi": metrics["accuracy"],
                "Recall": metrics["recall"],
                "Spesifisitas": metrics["specificity"],
                "Presisi": metrics["precision"],
                "F1": metrics["f1"],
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

    st.markdown("#### Rincian kesalahan pada data uji")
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
        f"Pemisahan stratified 60/20/20, random seed 42. Data uji: {suite['n_test']:,} baris. "
        "Skor ambang klasifikasi 0,50 digunakan hanya untuk menghitung metrik kategori."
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
                "Belum ada dataset yang dimuat atau model yang dilatih. Tambahkan CSV kapan saja melalui panel "
                "**Sumber data**. Aplikasi tidak menyertakan atau mengunduh dataset secara otomatis."
            )
        else:
            st.markdown(
                "Aplikasi mempelajari dataset publik **Pima Indians Diabetes**. Dataset memiliki "
                f"**{suite['n_rows']:,} catatan** dan delapan fitur: kehamilan, glukosa, tekanan darah, "
                "ketebalan lipatan kulit, insulin, BMI, fungsi silsilah diabetes, dan umur."
            )
        st.markdown(
            "Nilai nol pada glukosa, tekanan darah, ketebalan kulit, insulin, dan BMI diperlakukan "
            "sebagai nilai kosong lalu diimputasi dengan median dari data pelatihan."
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

    st.markdown("#### Arti fitur yang diminta")
    labels = pd.DataFrame(
        [{"Fitur": FEATURE_LABELS[key], "Satuan / keterangan": value["unit"]} for key, value in FEATURE_SPECS.items()]
    )
    st.dataframe(labels, hide_index=True, use_container_width=True)
    st.markdown(
        '<div class="notice">Masukan yang Anda ketik tidak disimpan ke file atau basis data oleh aplikasi. '
        'Skor dan nilai masukan berada di memori sesi browser selama sesi masih aktif. Pita skor '
        '&lt;35%, 35–64%, dan ≥65% hanya pembagian visual aplikasi, bukan batas klinis yang tervalidasi. '
        'Dataset: <a href="https://github.com/jbrownlee/Datasets/blob/master/pima-indians-diabetes.names" target="_blank">metadata dataset Pima Indians Diabetes</a> · '
        '<a href="https://raw.githubusercontent.com/jbrownlee/Datasets/master/pima-indians-diabetes.data.csv" target="_blank">CSV yang dimuat aplikasi</a>.</div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    page = render_header()
    with st.sidebar:
        st.markdown("### Sumber data")
        st.caption("UI dapat dibuka tanpa dataset. Unggah CSV hanya jika ingin melatih model.")
        upload = st.file_uploader("CSV dataset (opsional)", type=["csv"], key="training_dataset")

    suite = None
    if upload:
        try:
            with st.spinner("Melatih dan membandingkan tiga model…"):
                data = cached_data(upload.getvalue())
                suite = cached_model_suite(data)
        except Exception as exc:
            st.error("CSV belum dapat digunakan untuk melatih model.")
            st.caption("Gunakan CSV dengan delapan fitur numerik dan target Outcome bernilai 0/1.")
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
def cached_data(uploaded_csv: bytes) -> pd.DataFrame:
    return load_diabetes_data(uploaded_csv)


@st.cache_resource(show_spinner=False)
def cached_model_suite(data: pd.DataFrame) -> dict:
    return train_model_suite(data)


if __name__ == "__main__":
    main()
