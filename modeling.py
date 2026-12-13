from __future__ import annotations

from io import BytesIO
from typing import Any
from urllib.request import urlopen

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import FunctionTransformer


DATA_URL = (
    "https://raw.githubusercontent.com/jbrownlee/Datasets/master/"
    "pima-indians-diabetes.data.csv"
)
CSV_COLUMNS = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
    "Outcome",
]
FEATURES = CSV_COLUMNS[:-1]
ZERO_AS_MISSING = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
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
    "DiabetesPedigreeFunction": "Diabetes pedigree function",
    "Age": "Umur (tahun)",
}
FEATURE_SPECS: dict[str, dict[str, Any]] = {
    "Pregnancies": {"min": 0, "max": 17, "step": 1, "format": "%d", "unit": "Jumlah; boleh 0", "help": "Jumlah kehamilan yang tercatat."},
    "Glucose": {"min": 50, "max": 250, "step": 1, "format": "%d", "unit": "mg/dL", "help": "Konsentrasi glukosa plasma 2 jam; isi dari hasil pemeriksaan."},
    "BloodPressure": {"min": 30, "max": 150, "step": 1, "format": "%d", "unit": "mmHg", "help": "Tekanan darah diastolik."},
    "SkinThickness": {"min": 1, "max": 100, "step": 1, "format": "%d", "unit": "mm", "help": "Ketebalan lipatan kulit trisep."},
    "Insulin": {"min": 1, "max": 900, "step": 1, "format": "%d", "unit": "µU/mL", "help": "Insulin serum 2 jam."},
    "BMI": {"min": 10.0, "max": 70.0, "step": 0.1, "format": "%.1f", "unit": "kg/m²", "help": "Indeks massa tubuh."},
    "DiabetesPedigreeFunction": {"min": 0.0, "max": 3.0, "step": 0.001, "format": "%.3f", "unit": "Nilai indeks", "help": "Ukuran riwayat keluarga sesuai definisi dataset."},
    "Age": {"min": 21, "max": 81, "step": 1, "format": "%d", "unit": "Tahun", "help": "Rentang usia mengikuti data latihan."},
}


def _normalize_column(value: object) -> str:
    return "".join(character.lower() for character in str(value) if character.isalnum())


def _standardize_frame(frame: pd.DataFrame) -> pd.DataFrame:
    aliases = {
        "pregnancies": "Pregnancies",
        "preg": "Pregnancies",
        "glucose": "Glucose",
        "plas": "Glucose",
        "bloodpressure": "BloodPressure",
        "diastolicbloodpressure": "BloodPressure",
        "pres": "BloodPressure",
        "skinthickness": "SkinThickness",
        "tricepsskinfolddicknessthickness": "SkinThickness",
        "skin": "SkinThickness",
        "insulin": "Insulin",
        "insu": "Insulin",
        "bmi": "BMI",
        "mass": "BMI",
        "diabetespedigreefunction": "DiabetesPedigreeFunction",
        "diabetespedigree": "DiabetesPedigreeFunction",
        "pedi": "DiabetesPedigreeFunction",
        "age": "Age",
        "outcome": "Outcome",
        "class": "Outcome",
        "diabetes": "Outcome",
        "target": "Outcome",
    }
    renamed = {column: aliases.get(_normalize_column(column)) for column in frame.columns}
    if all(renamed.get(column) for column in frame.columns):
        frame = frame.rename(columns=renamed)
    if not set(CSV_COLUMNS).issubset(frame.columns) and frame.shape[1] == len(CSV_COLUMNS):
        frame.columns = CSV_COLUMNS
    missing = [column for column in CSV_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(
            "CSV harus memiliki delapan fitur standar dan satu kolom target Outcome. "
            f"Kolom yang tidak ditemukan: {', '.join(missing)}"
        )
    frame = frame[CSV_COLUMNS].copy()
    for column in CSV_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=["Outcome"])
    frame = frame[frame["Outcome"].isin([0, 1])]
    if len(frame) < 100 or frame["Outcome"].nunique() != 2:
        raise ValueError("Dataset membutuhkan setidaknya 100 baris dengan label Outcome 0 dan 1.")
    frame[FEATURES] = frame[FEATURES].replace({0: np.nan})
    # Kehamilan nol dan nilai indeks pedigree nol valid; pulihkan keduanya setelah pembersihan.
    frame["Pregnancies"] = frame["Pregnancies"].fillna(0)
    frame["DiabetesPedigreeFunction"] = frame["DiabetesPedigreeFunction"].fillna(0)
    return frame.reset_index(drop=True)


def _zero_codes_to_missing(values: Any) -> pd.DataFrame:
    if isinstance(values, pd.DataFrame):
        cleaned = values.copy()
    else:
        cleaned = pd.DataFrame(values, columns=FEATURES)
    cleaned[ZERO_AS_MISSING] = cleaned[ZERO_AS_MISSING].replace({0: np.nan})
    return cleaned


def load_diabetes_data(uploaded_csv: bytes | None = None) -> pd.DataFrame:
    if uploaded_csv:
        try:
            source = pd.read_csv(BytesIO(uploaded_csv))
            normalized = {_normalize_column(column) for column in source.columns}
            if not normalized.intersection({"outcome", "class", "diabetes", "target"}):
                source = pd.read_csv(BytesIO(uploaded_csv), header=None, names=CSV_COLUMNS)
            return _standardize_frame(source)
        except Exception as exc:
            raise ValueError(f"CSV unggahan tidak sesuai format: {exc}") from exc

    try:
        with urlopen(DATA_URL, timeout=20) as response:
            payload = response.read()
    except Exception as exc:
        raise RuntimeError(
            "Koneksi ke sumber dataset publik gagal. Sambungkan internet atau unggah CSV dataset."
        ) from exc
    source = pd.read_csv(BytesIO(payload), header=None, names=CSV_COLUMNS)
    return _standardize_frame(source)


def _build_preprocessor(scale: bool) -> ColumnTransformer:
    missing_handler = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
            *(([("scaler", StandardScaler())]) if scale else []),
        ]
    )
    zero_to_nan = FunctionTransformer(_zero_codes_to_missing, feature_names_out="one-to-one")
    return ColumnTransformer(
        [("medical_features", Pipeline([("zero_as_missing", zero_to_nan), ("impute_scale", missing_handler)]), FEATURES)],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def _build_models() -> dict[str, Pipeline]:
    try:
        from xgboost import XGBClassifier
    except ImportError as exc:
        raise RuntimeError("Pustaka XGBoost belum terpasang. Jalankan pip install -r requirements.txt.") from exc

    return {
        "logistic_regression": Pipeline(
            [
                ("preprocess", _build_preprocessor(scale=True)),
                ("classifier", LogisticRegression(max_iter=1500, random_state=42)),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("preprocess", _build_preprocessor(scale=False)),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=400,
                        min_samples_leaf=3,
                        max_features="sqrt",
                        random_state=42,
                        n_jobs=1,
                    ),
                ),
            ]
        ),
        "xgboost": Pipeline(
            [
                ("preprocess", _build_preprocessor(scale=False)),
                (
                    "classifier",
                    XGBClassifier(
                        n_estimators=250,
                        max_depth=3,
                        learning_rate=0.04,
                        subsample=0.9,
                        colsample_bytree=0.9,
                        reg_lambda=1.0,
                        eval_metric="logloss",
                        random_state=42,
                        n_jobs=1,
                        verbosity=0,
                    ),
                ),
            ]
        ),
    }


def _probabilities(model: Pipeline, values: pd.DataFrame) -> np.ndarray:
    return model.predict_proba(values)[:, 1]


def _metrics(y_true: pd.Series, probabilities: np.ndarray) -> dict[str, float | int]:
    predictions = (probabilities >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, predictions, labels=[0, 1]).ravel()
    return {
        "auc": float(roc_auc_score(y_true, probabilities)),
        "accuracy": float(accuracy_score(y_true, predictions)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "specificity": float(tn / (tn + fp)) if tn + fp else 0.0,
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


class ScoredPipeline:
    def __init__(self, pipeline: Pipeline):
        self.pipeline = pipeline

    def predict_score(self, features: dict[str, float | None]) -> float:
        row = pd.DataFrame([{name: features.get(name) for name in FEATURES}], columns=FEATURES)
        return float(_probabilities(self.pipeline, row)[0])


def train_model_suite(data: pd.DataFrame) -> dict[str, Any]:
    frame = _standardize_frame(data)
    X = frame[FEATURES]
    y = frame["Outcome"].astype(int)

    X_development, X_test, y_development, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_development,
        y_development,
        test_size=0.25,
        random_state=42,
        stratify=y_development,
    )

    candidates = _build_models()
    final_candidates = _build_models()
    models: dict[str, Pipeline] = {}
    validation_auc: dict[str, float] = {}
    test_metrics: dict[str, dict[str, float | int]] = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        validation_auc[name] = float(roc_auc_score(y_validation, _probabilities(model, X_validation)))
        models[name] = model

        # Refit on train+validation only after model selection; the test partition stays untouched.
        final_model = final_candidates[name]
        final_model.fit(X_development, y_development)
        models[name] = final_model
        test_metrics[name] = _metrics(y_test, _probabilities(final_model, X_test))

    default_model = max(validation_auc, key=validation_auc.get)
    return {
        "models": {name: ScoredPipeline(model) for name, model in models.items()},
        "model_order": list(MODEL_LABELS),
        "default_model": default_model,
        "validation_auc": validation_auc,
        "test_metrics": test_metrics,
        "n_rows": int(len(frame)),
        "n_test": int(len(X_test)),
        "positive_rate": float(y.mean()),
    }
