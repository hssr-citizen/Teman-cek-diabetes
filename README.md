# Teman Cek Diabetes

Aplikasi web edukasi berbasis Python dan Streamlit untuk memperkirakan skor diabetes dari delapan informasi kesehatan. Model menggunakan Logistic Regression, Random Forest, atau XGBoost pada dataset Pima Indians Diabetes.

## Menjalankan aplikasi

Gunakan Python 3.10 atau lebih baru.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Jalankan perintah dengan `python.exe` dari `.venv` agar pustaka terpasang dan aplikasi berjalan pada lingkungan Python yang sama. Jika muncul pesan bahwa `streamlit` tidak dikenal, gunakan `python -m streamlit run app.py` seperti di atas, bukan `streamlit run app.py`.

UI dapat dibuka tanpa dataset dan tidak mengunduh atau menyertakan data secara otomatis. Tim pengelola dapat menambahkan file `data/diabetes.csv` untuk mengaktifkan prediksi. Pengguna cukup mengisi informasi yang diminta dan tidak perlu mengunggah dataset.

## Notebook Google Colab

- [Buka notebook di Google Colab](https://colab.research.google.com/github/hssr-citizen/Teman-cek-diabetes/blob/main/notebook_klasifikasi_diabetes.ipynb).
- Dari VS Code, jalankan `python buka_notebook_colab.py` untuk membuka notebook di browser. Pelatihan tetap berjalan pada runtime Google Colab.
- Jika diminta, unggah `diabetes_clean.csv` ke sesi Colab. Runtime Colab tidak dapat membaca langsung file dari folder lokal `C:\Tugas`.

## Alur aplikasi

- **Ringkasan:** status aplikasi, hasil terbaru di sesi ini, dan langkah berikutnya.
- **Cek risiko:** input informasi yang diketahui, skor model, dan langkah lanjutan.
- **Panduan:** arti fitur, penanganan nilai kosong, privasi sesi, dan batas penggunaan.

## Metode

- Pembagian data stratified 60% pelatihan, 20% validasi, dan 20% uji; `random_state=42`.
- Model yang digunakan dipilih berdasarkan pemeriksaan internal pada bagian validasi. Hasil pemeriksaan model tidak ditampilkan sebagai fitur untuk pengguna.
- Logistic Regression memakai imputasi median dan standardisasi. Random Forest dan XGBoost memakai imputasi median.
- Nilai nol di Glucose, BloodPressure, SkinThickness, Insulin, dan BMI dianggap kosong. Nilai kosong diimputasi dengan median dari data yang sedang digunakan untuk melatih model.
- Keluaran probabilitas model ditampilkan sebagai **skor model**, bukan risiko klinis terkalibrasi. Pita skor 35% dan 65% hanya pengelompokan visual aplikasi.

## Dataset dan batas penggunaan

Dataset Pima Indians Diabetes berisi 768 catatan historis perempuan berusia 21 tahun ke atas dari kelompok Pima. Fitur yang digunakan adalah pregnancies, glucose, blood pressure, skin thickness, insulin, BMI, diabetes pedigree function, age, dengan Outcome sebagai label.

Contoh sumber CSV yang dapat dipilih pengelola untuk data latihan: [Brownlee, Pima Indians Diabetes dataset mirror](https://raw.githubusercontent.com/jbrownlee/Datasets/master/pima-indians-diabetes.data.csv). Metadata mirror mencatat sumber pemilik asli NIDDK, 768 baris, serta batas usia dan kelompok peserta: [berkas deskripsi dataset](https://github.com/jbrownlee/Datasets/blob/master/pima-indians-diabetes.names). Penelitian awal dirujuk sebagai Smith et al. (1988), “Using the ADAP learning algorithm to forecast the onset of diabetes mellitus.” Verifikasi status lisensi dataset sebelum redistribusi di luar penggunaan pendidikan.

Dataset lama dan terbatas tersebut tidak mewakili populasi Indonesia secara umum. Aplikasi ini hanya untuk demonstrasi pembelajaran, bukan skrining klinis, diagnosis, atau saran perawatan. Skor tidak boleh menjadi dasar untuk memulai, mengubah, atau menghentikan pengobatan. Data yang dimasukkan hanya disimpan di memori sesi Streamlit dan tidak ditulis aplikasi ke file atau basis data.

## Struktur

```text
app.py             # Navigasi, ringkasan, prediksi, panduan
app_config.py      # Label UI dan kolom input
modeling.py        # Muat data, preprocessing, pelatihan, metrik, skor
assets/style.css   # Tema responsif hijau forest dan mint
.streamlit/        # Tema Streamlit
```
