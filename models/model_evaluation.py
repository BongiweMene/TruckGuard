"""Model evaluation helpers. All figures come from a held-out test split the model never trained on."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

import config


def evaluate(model: Any, X_test: pd.DataFrame, y_test: pd.Series, y_train: pd.Series, seed: int = config.RANDOM_SEED) -> dict:
    labels = list(range(len(config.RISK_LEVELS)))
    y_pred = model.predict(X_test)

    report = classification_report(
        y_test, y_pred, labels=labels, target_names=config.RISK_LEVELS, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    majority_class = int(y_train.value_counts().idxmax())
    baseline_accuracy = float((y_test == majority_class).mean())

    perm = permutation_importance(
        model, X_test, y_test, n_repeats=10, random_state=seed, scoring="f1_macro", n_jobs=1
    )
    importance = pd.DataFrame(
        {
            "feature": list(X_test.columns),
            "impurity_importance": model.feature_importances_,
            "permutation_importance": perm.importances_mean,
            "permutation_std": perm.importances_std,
        }
    ).sort_values("permutation_importance", ascending=False)

    return {
        "n_test": int(len(y_test)),
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "macro_f1": float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        "majority_class_baseline_accuracy": baseline_accuracy,
        "classification_report": report,
        "confusion_matrix": cm.tolist(),
        "labels": config.RISK_LEVELS,
        "feature_importance": importance.to_dict(orient="records"),
    }


def metrics_available(metadata: dict | None) -> bool:
    return bool(metadata and metadata.get("evaluation", {}).get("n_test"))


def confusion_frame(evaluation: dict) -> pd.DataFrame:
    labels = evaluation["labels"]
    return pd.DataFrame(np.array(evaluation["confusion_matrix"]), index=[f"Actual {l}" for l in labels],
                        columns=[f"Predicted {l}" for l in labels])
