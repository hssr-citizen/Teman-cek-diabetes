# Teman Cek Diabetes

Aplikasi edukasi berbasis Streamlit untuk menampilkan **skor prediksi model** dari informasi kesehatan yang diisi pengguna. Model dilatih di Google Colab menggunakan dataset yang dikelola pengembang dan membandingkan Logistic Regression, Random Forest, serta XGBoost bila tersedia.

## Melatih model terkalibrasi di Colab

Kalibrasi sudah disiapkan di notebook. Setiap kali model ingin diperbarui:

1. Buka notebook Colab pada bagian akhir README ini, unggah CSV yang dikelola pengembang, lalu jalankan semua sel dari atas ke bawah.
2. Periksa reliability diagram serta tabel Brier score dan log loss sebelum/sesudah kalibrasi. Angka metrik dibuat dari CSV Anda; notebook tidak mengisi hasil contoh. Brier score dan log loss yang lebih kecil membantu membandingkan prediksi pada data uji, tetapi tidak membuktikan keamanan atau ketepatan klinis.
3. Unduh `model_diabetes_terpilih.joblib` yang baru dan ganti file model di repositori proyek. Setelah perubahan model diunggah ke branch `main`, Streamlit Community Cloud akan membangun ulang aplikasi.

Notebook memakai kalibrasi sigmoid di dalam validasi silang data latih. Data uji tetap terpisah dari proses melatih kalibrator. Angka tetap merupakan estimasi model, bukan peluang pasti untuk satu orang; sebelum dipakai sebagai alat skrining nyata, model juga perlu diuji pada data independen yang mewakili pengguna dan ditinjau tenaga kesehatan.

Aplikasi saat ini memakai kembali model sebelum kalibrasi agar skor kembali ke keluaran versi sebelumnya. Karena itu angka seperti 44% adalah skor mentah model dan **bukan** peluang pribadi mengalami diabetes sebesar 44%. Jika file model hasil Colab yang sudah dikalibrasi dipasang lagi, skornya dapat berubah meskipun masukannya sama.

## Setelah model diunduh dari Colab

1. Salin `model_diabetes_terpilih.joblib` ke folder utama proyek ini, sejajar dengan `app.py`.
2. Jangan salin CSV latihan ke repositori. Aplikasi hanya memerlukan file model untuk membuat prediksi.
3. Pastikan `requirements.txt` dan `model_diabetes_terpilih.joblib` ikut tersimpan di GitHub.

Model yang disertakan dibuat dengan scikit-learn **1.6.1** dan XGBoost **3.4.1**. Versi ini dikunci di `requirements.txt` karena file model tersimpan bergantung pada versi pustaka tersebut. Jika model dilatih ulang dengan versi berbeda, samakan dependensi aplikasi dengan versi yang tercatat pada artefak baru.

## Menjalankan aplikasi di komputer

Gunakan Python 3.10 atau lebih baru. Di PowerShell, buka folder proyek lalu jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Jika `python` tidak ditemukan, instal Python dari python.org lalu buka ulang PowerShell. Perintah di atas memanggil Streamlit melalui Python yang sama dengan tempat dependensi dipasang.

## Deploy ke Streamlit Community Cloud

1. Push perubahan proyek ke repositori GitHub.
2. Buka [share.streamlit.io](https://share.streamlit.io/) dan masuk dengan akun GitHub yang memiliki akses ke repositori.
3. Pilih **Create app**, lalu isi repositori `hssr-citizen/Teman-cek-diabetes`, branch `main`, dan file utama `app.py`.
4. Pada **Advanced settings**, pilih Python 3.12 agar sesuai dengan lingkungan bawaan Community Cloud.
5. Pilih **Deploy** dan tunggu sampai status aplikasi berjalan. Alamat `*.streamlit.app` akan muncul setelah deploy selesai.

Perubahan yang dipush ke branch tersebut akan memicu pembaruan aplikasi. Jika deploy gagal, buka log aplikasi di Streamlit Community Cloud untuk melihat masalah pemasangan pustaka atau pemuatan model.

## Mengaktifkan AI assist

Bagian AI assist meminta Cloudflare Workers AI membuat penjelasan umum tentang arti skor model. Pertanyaan umum itu tidak menyertakan skor hasil pengguna, nama model yang dipakai, atau informasi input kesehatan. Aplikasi mengaitkan jawaban umum dengan angka skor secara lokal. Satu jawaban umum disimpan sementara dan digunakan bersama untuk mengurangi pemanggilan API berulang. Setiap sesi penjelasan menampilkan disclaimer bahwa AI dapat keliru dan bukan diagnosis atau saran pengobatan.

1. Buat akun gratis di [Cloudflare](https://dash.cloudflare.com/) dan buka **Workers AI → Use REST API** untuk membuat token Workers AI serta menyalin Account ID. Token memerlukan izin Workers AI.
2. Buka aplikasi di Streamlit Community Cloud, pilih **Manage app → Settings → Secrets**, lalu tambahkan:

   ```toml
   CLOUDFLARE_ACCOUNT_ID = "ACCOUNT_ID_ANDA"
   CLOUDFLARE_API_TOKEN = "TOKEN_ANDA"
   CLOUDFLARE_MODEL = "@cf/google/gemma-4-26b-a4b-it"
   ```

3. Simpan Secrets. Setelah pengguna menghitung skor, aplikasi akan memuat penjelasan umum AI secara otomatis. Skor dan informasi kesehatan pengguna tidak dikirim ke Cloudflare.

Token hanya disimpan di Secrets, bukan di kode atau GitHub. Untuk penggunaan lokal, simpan nilai yang sama di `.streamlit/secrets.toml`; file tersebut sudah dikecualikan dari Git. Tanpa token, penjelasan dasar tetap muncul dan AI assist memberi tahu bahwa pengelola belum mengaktifkannya. Workers AI memberi kuota gratis 10.000 Neurons per hari; jika batas tercapai, permintaan berhenti hingga kuota reset. Jawaban umum yang sama digunakan bersama selama cache aplikasi tersedia; proses aplikasi yang dimulai ulang dapat meminta jawaban baru. Cloudflare menyatakan permintaan inference standar tidak disimpan setelah diproses dan tidak digunakan untuk melatih model.

## Fitur aplikasi

- **Ringkasan:** status model dan cara memulai.
- **Cek risiko:** pengguna memasukkan informasi yang diketahui tanpa mengunggah dataset, serta menghitung BMI dari berat dan tinggi badan.
- **Panduan:** arti input dan batas hasil.
- **AI assist:** penjelasan umum opsional dari Cloudflare Workers AI; skor dan data kesehatan pengguna tidak dikirim ke layanan AI.
- HbA1c, glukosa darah, dan BMI boleh dikosongkan jika tidak diketahui. Model tetap berjalan dan mengisi nilai numerik kosong dengan median yang dipelajari saat pelatihan. Usia tetap perlu diisi.
- Kategori `unknown` tetap dianggap sebagai kategori tersendiri.

## Kolom yang diminta

`gender`, `age`, `hypertension`, `heart_disease`, `smoking_history`, `bmi`, `hba1c_level`, `blood_glucose_level`; `bmi_missing` dibuat otomatis dari apakah BMI dikosongkan.

| Kolom | Masukan |
|:--|:--|
| `gender` | female, male, atau tidak diketahui |
| `age` | Usia dalam tahun |
| `hypertension` | Ya, tidak, atau tidak diketahui |
| `heart_disease` | Ya, tidak, atau tidak diketahui |
| `smoking_history` | unknown, never, past, atau current |
| `bmi` | kg/m²; dapat dikosongkan |
| `hba1c_level` | Nilai pada hasil pemeriksaan; boleh dikosongkan |
| `blood_glucose_level` | mg/dL; boleh dikosongkan |

## Batas penggunaan

Angka yang ditampilkan adalah **skor prediksi model**, bukan peluang pribadi atau diagnosis. Model yang sedang dipakai aplikasi belum dikalibrasi. Dataset dan model hanya untuk edukasi atau skrining awal. Bicarakan hasil dengan tenaga kesehatan. Aplikasi tidak memberi saran pengobatan. Nilai masukan hanya berada di memori sesi Streamlit dan tidak ditulis ke file atau basis data.

## Notebook Colab

- [Buka notebook pelatihan di Google Colab](https://colab.research.google.com/github/hssr-citizen/Teman-cek-diabetes/blob/main/notebook_klasifikasi_diabetes.ipynb).
- Dari VS Code, jalankan `python buka_notebook_colab.py` untuk membuka tautan notebook. Pelatihan berjalan di runtime Colab, bukan di Python komputer.
- Unggah `diabetes_clean.csv` saat diminta, jalankan sel notebook berurutan, lalu unduh `model_diabetes_terpilih.joblib` dari tautan unduhan yang disediakan.

## Struktur

```text
app.py                           # Halaman dan prediksi Streamlit
app_config.py                    # Label, kategori, dan batas isian
assets/style.css                 # Tampilan responsif dan animasi
notebook_klasifikasi_diabetes.ipynb  # Pelatihan dan evaluasi di Colab
model_diabetes_terpilih.joblib   # Pipeline terlatih untuk deploy
requirements.txt                 # Pustaka aplikasi
```
