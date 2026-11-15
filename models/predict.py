"""Load the model and make validated, explainable predictions."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Mapping

import joblib
import numpy as np
import pandas as pd
import sklearn

import config
from core.validation import require_valid_features


@dataclass
class RiskResult:
    category: str
    probabilities: dict[str, float]
    risk_index: float  # 0-100 expected-risk index = sum(p_k * weight_k)

    @property
    def confidence(self) -> float:
        return self.probabilities[self.category]


def _artifact_is_current() -> bool:
    if not (config.MODEL_FILE.exists() and config.METADATA_FILE.exists()):
        return False
    try:
        meta = json.loads(config.METADATA_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return meta.get("sklearn_version") == sklearn.__version__ and meta.get("features") == config.FEATURE_NAMES


@lru_cache(maxsize=1)
def load_model() -> tuple[Any, dict]:
    """Return (model, metadata). Retrains automatically if the saved model is missing or was built with a
    different scikit-learn version (pickled models are not portable across versions)."""
    from models.train_model import train  # local import keeps module import light

    if _artifact_is_current():
        try:
            model = joblib.load(config.MODEL_FILE)
            meta = json.loads(config.METADATA_FILE.read_text(encoding="utf-8"))
            return model, meta
        except Exception:  # corrupted or incompatible file -> rebuild
            pass
    try:
        return train(save=True)
    except OSError:  # read-only folder: train in memory only
        return train(save=False)


def clear_model_cache() -> None:
    load_model.cache_clear()


def _frame(rows: list[Mapping[str, float]]) -> pd.DataFrame:
    return pd.DataFrame(rows)[config.FEATURE_NAMES]  # enforce training feature order


def _proba(model: Any, X: pd.DataFrame) -> np.ndarray:
    raw = model.predict_proba(X)
    full = np.zeros((len(X), len(config.RISK_LEVELS)))
    for column, cls in enumerate(model.classes_):
        full[:, int(cls)] = raw[:, column]
    return full


def _index(probs: np.ndarray) -> np.ndarray:
    return probs @ np.array(config.RISK_INDEX_WEIGHTS)


def predict_one(values: Mapping[str, Any]) -> RiskResult:
    clean = require_valid_features(values)
    model, _ = load_model()
    probs = _proba(model, _frame([clean]))[0]
    return RiskResult(
        category=config.RISK_LEVELS[int(np.argmax(probs))],
        probabilities={lvl: float(p) for lvl, p in zip(config.RISK_LEVELS, probs)},
        risk_index=float(_index(probs[None, :])[0]),
    )


def predict_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Predict for many rows. Rows with invalid/missing inputs get category 'Not assessed'."""
    model, _ = load_model()
    out = pd.DataFrame(index=df.index)
    out["risk_category"] = "Not assessed"
    out["risk_index"] = np.nan
    for level in config.RISK_LEVELS:
        out[f"p_{level.lower()}"] = np.nan
    valid_idx, rows = [], []
    for idx, row in df.iterrows():
        clean, errors = _safe_validate(row)
        if not errors:
            valid_idx.append(idx)
            rows.append(clean)
    if rows:
        probs = _proba(model, _frame(rows))
        out.loc[valid_idx, "risk_category"] = [config.RISK_LEVELS[int(i)] for i in probs.argmax(axis=1)]
        out.loc[valid_idx, "risk_index"] = _index(probs)
        for k, level in enumerate(config.RISK_LEVELS):
            out.loc[valid_idx, f"p_{level.lower()}"] = probs[:, k]
    return out


def _safe_validate(row: Mapping[str, Any]):
    from core.validation import validate_features

    return validate_features({name: row.get(name) for name in config.FEATURE_NAMES})


def explain_one(values: Mapping[str, Any]) -> pd.DataFrame:
    """Association-based explanation (NOT causal).

    For each feature, replace the driver's value with the typical value of low-risk training drivers and
    measure how much the 0-100 risk index falls. Positive = this feature is associated with a higher
    assessed risk for this driver.
    """
    clean = require_valid_features(values)
    model, meta = load_model()
    ref = meta["reference_values"]
    base = float(_index(_proba(model, _frame([clean])))[0])
    rows = []
    for spec in config.FEATURES:
        altered = dict(clean)
        altered[spec.name] = ref[spec.name]
        alt_index = float(_index(_proba(model, _frame([altered])))[0])
        rows.append(
            {
                "feature": spec.name,
                "label": spec.label,
                "value": clean[spec.name],
                "typical_low_risk_value": ref[spec.name],
                "unit": spec.unit,
                "contribution": base - alt_index,
            }
        )
    return pd.DataFrame(rows).sort_values("contribution", ascending=False).reset_index(drop=True)
