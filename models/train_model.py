"""Train the demonstration driver-risk Random Forest.

Run from the project root:
    python -m models.train_model            (uses defaults)
    python -m models.train_model --samples 6000 --seed 7

The model is trained on SYNTHETIC data (see models/synthetic_data.py) with a stratified train/test split.
Evaluation uses only the held-out test split; cross-validation is run on the training split only, so no test
information leaks into model fitting or tuning.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

import config
from models.model_evaluation import evaluate
from models.synthetic_data import generate

MODEL_PARAMS = dict(
    n_estimators=300,
    max_depth=8,
    min_samples_leaf=3,
    class_weight="balanced",
    n_jobs=1,
)


def train(n_samples: int = 4000, seed: int = config.RANDOM_SEED, save: bool = True) -> tuple[RandomForestClassifier, dict]:
    data = generate(n_samples=n_samples, seed=seed)
    X = data[config.FEATURE_NAMES]
    y = data["risk_level"]

    # Split FIRST; nothing below touches the test rows until final evaluation.
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=seed, stratify=y)

    model = RandomForestClassifier(random_state=seed, **MODEL_PARAMS)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    cv_scores = cross_val_score(
        RandomForestClassifier(random_state=seed, **MODEL_PARAMS), X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=1
    )

    model.fit(X_train, y_train)
    evaluation = evaluate(model, X_test, y_test, y_train, seed=seed)

    low_rows = X_train[y_train == 0]
    metadata = {
        "model_name": "RandomForestClassifier",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "pandas_version": pd.__version__,
        "seed": seed,
        "params": {**MODEL_PARAMS, "random_state": seed},
        "training_data": {
            "kind": "synthetic",
            "n_samples": int(n_samples),
            "n_train": int(len(X_train)),
            "n_test": int(len(X_test)),
            "class_counts_train": {config.RISK_LEVELS[int(k)]: int(v) for k, v in y_train.value_counts().sort_index().items()},
        },
        "features": config.FEATURE_NAMES,
        "classes": config.RISK_LEVELS,
        "reference_values": {c: float(low_rows[c].median()) for c in config.FEATURE_NAMES},
        "cross_validation_macro_f1": {"mean": float(cv_scores.mean()), "std": float(cv_scores.std()), "folds": int(len(cv_scores))},
        "evaluation": evaluation,
        "caveat": (
            "Trained and evaluated on synthetic data whose labels come from a hand-written rule. Scores show "
            "how well the model recovers that rule, not real-world predictive accuracy."
        ),
    }

    if save:
        config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, config.MODEL_FILE, compress=3)
        config.METADATA_FILE.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return model, metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the TruckGuard AI demonstration model.")
    parser.add_argument("--samples", type=int, default=4000, help="synthetic training rows (default 4000)")
    parser.add_argument("--seed", type=int, default=config.RANDOM_SEED, help="random seed (default 42)")
    args = parser.parse_args()

    print("Training TruckGuard AI demonstration model on SYNTHETIC data ...")
    _, meta = train(n_samples=args.samples, seed=args.seed)
    ev = meta["evaluation"]
    print(f"Test rows: {ev['n_test']}")
    print(f"Accuracy: {ev['accuracy']:.3f}  (majority-class baseline {ev['majority_class_baseline_accuracy']:.3f})")
    print(f"Macro F1: {ev['macro_f1']:.3f}")
    print("Note: these figures measure agreement with the synthetic labelling rule, not real-world accuracy.")
    print(f"Saved: {config.MODEL_FILE}")


if __name__ == "__main__":
    main()
