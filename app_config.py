"""Labels and input ranges for the diabetes risk score interface."""

FEATURE_LABELS = {
    "gender": "Jenis kelamin",
    "age": "Usia (tahun)",
    "hypertension": "Tekanan darah tinggi",
    "heart_disease": "Riwayat penyakit jantung",
    "smoking_history": "Riwayat merokok",
    "bmi": "Indeks massa tubuh (BMI)",
    "hba1c_level": "Kadar HbA1c",
    "blood_glucose_level": "Kadar glukosa darah",
    "bmi_missing": "Penanda BMI kosong",
}

FEATURE_SPECS = {
    "age": {
        "min": 0,
        "max": 120,
        "step": 1,
        "format": "%d",
        "unit": "tahun",
        "help": "Masukkan usia dalam tahun.",
    },
    "bmi": {
        "min": 8.0,
        "max": 90.0,
        "step": 0.1,
        "format": "%.1f",
        "unit": "kg/m²",
        "help": "Indeks massa tubuh. Kosongkan bila tidak diketahui.",
    },
    "hba1c_level": {
        "min": 2.0,
        "max": 20.0,
        "step": 0.1,
        "format": "%.1f",
        "unit": "sesuai hasil pemeriksaan",
        "help": "Isi angka HbA1c dari hasil pemeriksaan.",
    },
    "blood_glucose_level": {
        "min": 20,
        "max": 700,
        "step": 1,
        "format": "%d",
        "unit": "mg/dL",
        "help": "Isi kadar glukosa darah dari hasil pemeriksaan.",
    },
}

BINARY_FEATURES = ("hypertension", "heart_disease")
CATEGORICAL_FEATURES = ("gender", "smoking_history")

CATEGORICAL_FALLBACKS = {
    "gender": ("female", "male"),
    "smoking_history": ("unknown", "never", "past", "current"),
}

CATEGORY_LABELS = {
    "female": "Perempuan",
    "male": "Laki-laki",
    "never": "Tidak pernah",
    "past": "Pernah merokok sebelumnya",
    "current": "Saat ini merokok",
    "unknown": "Tidak diketahui",
}

BINARY_LABELS = {0: "Tidak", 1: "Ya"}
