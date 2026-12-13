"""Lightweight labels and form fields shared by the UI and training code."""

MODEL_LABELS = {
    "logistic_regression": "Logistic Regression",
    "random_forest": "Random Forest",
    "xgboost": "XGBoost",
}

FEATURE_LABELS = {
    "Pregnancies": "Jumlah kehamilan",
    "Glucose": "Glukosa 2 jam (mg/dL)",
    "BloodPressure": "Tekanan diastolik (mmHg)",
    "SkinThickness": "Ketebalan lipatan kulit (mm)",
    "Insulin": "Insulin serum 2 jam (µU/mL)",
    "BMI": "Indeks massa tubuh (kg/m²)",
    "DiabetesPedigreeFunction": "Riwayat diabetes dalam keluarga (indeks)",
    "Age": "Usia (tahun)",
}

FEATURE_SPECS = {
    "Pregnancies": {"min": 0, "max": 17, "step": 1, "format": "%d", "unit": "Jumlah; boleh 0", "help": "Jumlah kehamilan yang tercatat."},
    "Glucose": {"min": 50, "max": 250, "step": 1, "format": "%d", "unit": "mg/dL", "help": "Konsentrasi glukosa plasma 2 jam; isi dari hasil pemeriksaan."},
    "BloodPressure": {"min": 30, "max": 150, "step": 1, "format": "%d", "unit": "mmHg", "help": "Tekanan darah diastolik."},
    "SkinThickness": {"min": 1, "max": 100, "step": 1, "format": "%d", "unit": "mm", "help": "Ketebalan lipatan kulit trisep."},
    "Insulin": {"min": 1, "max": 900, "step": 1, "format": "%d", "unit": "µU/mL", "help": "Insulin serum 2 jam."},
    "BMI": {"min": 10.0, "max": 70.0, "step": 0.1, "format": "%.1f", "unit": "kg/m²", "help": "Indeks massa tubuh."},
    "DiabetesPedigreeFunction": {"min": 0.0, "max": 3.0, "step": 0.001, "format": "%.3f", "unit": "Nilai indeks", "help": "Ukuran riwayat keluarga sesuai definisi dataset."},
    "Age": {"min": 21, "max": 81, "step": 1, "format": "%d", "unit": "Tahun", "help": "Rentang usia mengikuti data latihan."},
}
