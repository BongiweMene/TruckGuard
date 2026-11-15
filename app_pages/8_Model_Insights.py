"""AI model transparency."""
import pandas as pd
import streamlit as st

import config
from components import charts
from components.layout import card, esc, footer, notice, page_header, section_title, show, synthetic_notice
from components.metrics import kpi_row
from components.risk_badges import risk_text
from core import analytics
from models import predict
from models.model_evaluation import confusion_frame, metrics_available

page_header("AI Model Insights", "What the model is, what it was trained on, how it was tested and where it falls short.")
synthetic_notice()
notice("danger", "The model is trained and evaluated on SYNTHETIC data whose labels come from a hand-written rule. The figures below show how well the "
                 "model recovers that rule. They are NOT evidence of accuracy on real drivers, vehicles or accidents.", "Read this first.")

with st.spinner("Loading the model..."):
    model, meta = predict.load_model()

train = meta["training_data"]
card("Model card", [
    ("Model", "Random Forest classifier (scikit-learn)"), ("Trees", str(meta["params"]["n_estimators"])),
    ("Max depth / min leaf", f'{meta["params"]["max_depth"]} / {meta["params"]["min_samples_leaf"]}'),
    ("Classes", ", ".join(meta["classes"])), ("Training data", f'Synthetic, {train["n_samples"]:,} rows ({train["n_train"]:,} train / {train["n_test"]:,} test)'),
    ("Random seed", str(meta["seed"])), ("Trained (UTC)", esc(meta["trained_at_utc"])), ("scikit-learn version", esc(meta["sklearn_version"])),
], feature=True)

section_title("Evaluation on the held-out synthetic test set")
if metrics_available(meta):
    ev = meta["evaluation"]
    cv = meta["cross_validation_macro_f1"]
    kpi_row([
        {"label": "Accuracy", "value": f'{ev["accuracy"]:.0%}', "sub": f'majority-class baseline {ev["majority_class_baseline_accuracy"]:.0%}'},
        {"label": "Macro F1", "value": f'{ev["macro_f1"]:.2f}', "sub": "average across the three classes"},
        {"label": "Cross-validated macro F1", "value": f'{cv["mean"]:.2f}', "sub": f'\u00B1 {cv["std"]:.2f} over {cv["folds"]} folds (training split only)'},
        {"label": "Test rows", "value": f'{ev["n_test"]:,}', "sub": "never used for fitting"},
    ])
    a, b = st.columns(2)
    with a:
        st.plotly_chart(charts.confusion_heatmap(ev["confusion_matrix"], ev["labels"]), key="mi_cm")
    with b:
        rep = pd.DataFrame(ev["classification_report"]).T.loc[ev["labels"], ["precision", "recall", "f1-score", "support"]]
        st.markdown("**Per-class results**")
        st.dataframe(rep.round(2))
        st.caption("Recall for the High class is the share of truly high-risk synthetic profiles the model catches. "
                   "Small classes give noisy estimates.")
else:
    notice("warn", "No valid evaluation data is available, so no metrics are shown.")

section_title("Feature importance")
if metrics_available(meta):
    imp = pd.DataFrame(meta["evaluation"]["feature_importance"])
    labels = {f.name: f.label for f in config.FEATURES}
    t1, t2 = st.tabs(["Permutation importance (held-out)", "Impurity importance (training)"])
    with t1:
        st.plotly_chart(charts.importance_bar(imp, "permutation_importance", "Drop in macro F1 when a feature is shuffled", labels), key="mi_perm")
    with t2:
        st.plotly_chart(charts.importance_bar(imp, "impurity_importance", "Random Forest impurity importance", labels), key="mi_imp")
    notice("info", "Importance shows which inputs the model relied on, which here mirrors the synthetic scoring rule. It is not proof that these factors cause "
                   "accidents.", "Importance is not causation.")

section_title("Features")
st.dataframe(pd.DataFrame([{"Feature": f.label, "Unit": f.unit, "Supported range": f"{f.minimum:g} to {f.maximum:g}", "Description": f.description}
                           for f in config.FEATURES]), hide_index=True)
st.caption("No sensitive personal attributes (age, gender, race, nationality, etc.) are used. Inputs outside the supported range are rejected rather than silently clipped.")

section_title("Prediction examples")
d = analytics.driver_assessments()
ex = d[["name", "risk_category", "risk_index", "p_low", "p_elevated", "p_high"]].copy()
ex["risk_category"] = ex["risk_category"].map(risk_text)
st.dataframe(ex.round(2).rename(columns={"name": "Demonstration driver", "risk_category": "Category", "risk_index": "Risk index",
                                         "p_low": "P(low)", "p_elevated": "P(elevated)", "p_high": "P(high)"}), hide_index=True)

section_title("Correlation, prediction and causation")
st.markdown(
    "- **Correlation:** two things move together (for example, more harsh braking and a higher risk label).\n"
    "- **Prediction:** a model uses such patterns to guess a label for a new case. It can be useful even when it does not explain *why*.\n"
    "- **Causation:** one thing actually produces the other. A Random Forest cannot establish this. Its importance scores and the "
    "chart on the driver page describe **associations** only.\n"
    "- A prediction is not a verdict on a person. Drivers differ in routes, vehicles and conditions the model cannot see."
)

section_title("Limitations")
st.markdown(
    "1. Synthetic labels: the model can only learn the hand-written rule used to generate them.\n"
    "2. Four demonstration drivers are far too few to say anything about a real fleet.\n"
    "3. Hours driven is an exposure indicator, not a fatigue measurement. No fatigue detection exists.\n"
    "4. No route, weather, load, road-condition or vehicle-telemetry inputs are modelled.\n"
    "5. Not validated on real accident or driver data, and not suitable for operational use.\n"
    "6. Output requires human review and must not be used to penalise, dismiss or block anyone."
)

with st.expander("About the original sensor-based prototype"):
    st.markdown(
        "The original TruckGuard repository trained a Random Forest on 16 smartphone-sensor features (accelerometer, gyroscope, magnetometer "
        "and their magnitudes) from a public driver-behaviour dataset, labelling aggressive left/right turns as risk. The scripts are kept in "
        "`legacy/sensor_pipeline/`. The dataset itself is not included, so that model cannot be retrained here.\n\n"
        "Points worth knowing if you revisit it: its train/test split was by random row, so neighbouring samples from one driving session can land in both sets "
        "and make scores look better than they would on new sessions (splitting by session would be fairer); and the original app's sliders did not feed that model."
    )

section_title("Retrain")
st.caption("Regenerates the synthetic data, retrains the model and re-runs the evaluation (a few seconds).")
if st.button("Retrain model", key="mi_retrain"):
    from models.train_model import train
    with st.spinner("Training..."):
        train(save=True)
        predict.clear_model_cache()
    st.success("Model retrained.")
    st.rerun()
footer()
