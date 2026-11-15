"""Driver risk assessment: demonstration drivers and what-if assessment (decision support only)."""
import pandas as pd
import streamlit as st

import config
from components import charts
from components.layout import card, esc, footer, human_review_notice, notice, page_header, section_title, show, synthetic_notice
from components.risk_badges import risk_badge, risk_text
from core import analytics
from core.validation import validate_features
from models import predict

page_header("Driver Risk Assessment", "A Random Forest model estimates a risk category from recent driving and vehicle indicators.")
synthetic_notice()
human_review_notice()

drivers = analytics.driver_assessments()
tab_demo, tab_whatif = st.tabs(["Demonstration drivers", "What-if assessment"])


def probability_html(probs: dict[str, float]) -> str:
    rows = []
    for level, p in probs.items():
        style = config.RISK_STYLE[level]
        rows.append(f'<div class="prob-row"><span class="name">{style["symbol"]} {level}</span><div class="bar">'
                    f'<div style="width:{p * 100:.0f}%;background:{style["color"]}"></div></div><span class="pct">{p * 100:.0f}%</span></div>')
    return "".join(rows)


def show_result(values: dict, key: str, title: str) -> None:
    result = predict.predict_one(values)
    contrib = predict.explain_one(values)
    a, b = st.columns([1, 1.2])
    with a:
        show(f'<div class="card feature"><h4>{esc(title)}</h4>{risk_badge(result.category, big=True)}'
             f'<div style="margin:10px 0 4px 0">Model risk index: <b>{result.risk_index:.0f} / 100</b></div>'
             f'{probability_html(result.probabilities)}'
             f'<div class="small" style="margin-top:8px">{esc(analytics.risk_score_to_text(result.category))}</div></div>')
    with b:
        st.plotly_chart(charts.contributions(contrib), key=f"{key}_contrib")
    top = contrib[contrib["contribution"] > 0.5].head(3)
    if top.empty:
        st.info("No input stands out as raising the assessment compared with a typical low-risk profile.")
    else:
        lines = [f'{r.label}: {r.value:g} {r.unit} (typical low-risk value {r.typical_low_risk_value:g})' for r in top.itertuples()]
        st.markdown("**Inputs most associated with this assessment**\n\n" + "\n".join(f"- {l}" for l in lines))
    with st.expander("How to read this result, and its limits"):
        st.markdown(
            "- The model was trained on **synthetic** data whose labels come from a hand-written rule, so it reflects that rule, not real accident outcomes.\n"
            "- The chart compares this profile with a typical low-risk profile. It shows **association**, not cause.\n"
            "- The result is **decision support**. It must not be used on its own to penalise, dismiss or block a driver.\n"
            "- Some factors, such as hours driven, are exposure indicators, not measures of fatigue."
        )


with tab_demo:
    if drivers.empty:
        notice("info", "No drivers in the data.")
    else:
        chosen = st.selectbox("Select a demonstration driver", drivers["driver_id"].tolist(), key="dr_pick",
                              format_func=lambda d: f'{d} \u2013 {drivers.loc[drivers["driver_id"] == d, "name"].iloc[0]}')
        d = drivers[drivers["driver_id"] == chosen].iloc[0]
        a, b = st.columns([1, 2])
        with a:
            card("Driver profile (fictional)", [
                ("Name", esc(d["name"])), ("Driver ID", esc(d["driver_id"])),
                ("Assigned truck", esc(d["assigned_truck_id"] or "Unassigned")), ("Record origin", esc(d["data_origin"])),
            ])
            st.caption("No personal attributes such as age, gender, race or nationality are used by the model.")
        with b:
            section_title("Inputs (30-day summary)")
            table = pd.DataFrame([{"Indicator": s.label, "Value": f"{d[s.name]:g}", "Unit": s.unit} for s in config.FEATURES])
            st.dataframe(table, hide_index=True)
        if d["risk_category"] == "Not assessed":
            notice("warn", "This driver cannot be assessed because one or more inputs are missing or invalid.")
        else:
            show_result({n: d[n] for n in config.FEATURE_NAMES}, f'dr_{chosen}', f'Assessment for {d["name"]}')
        section_title("All demonstration drivers")
        comparison = drivers[["driver_id", "name", "risk_category", "risk_index", "p_low", "p_elevated", "p_high"]].copy()
        comparison["risk_category"] = comparison["risk_category"].map(risk_text)
        comparison = comparison.rename(columns={"risk_index": "risk index", "p_low": "P(low)", "p_elevated": "P(elevated)", "p_high": "P(high)"})
        st.dataframe(comparison.round(2), hide_index=True)

with tab_whatif:
    st.markdown("Enter hypothetical values to see how the model responds. Nothing here is saved or attached to a real person.")
    starts = ["Typical defaults"] + drivers["driver_id"].tolist()
    start = st.selectbox("Start from", starts, key="wi_start")
    base = {s.name: s.default for s in config.FEATURES}
    if start != "Typical defaults":
        row = drivers[drivers["driver_id"] == start].iloc[0]
        base = {n: float(row[n]) if pd.notna(row[n]) else config.FEATURE_BY_NAME[n].default for n in config.FEATURE_NAMES}
    with st.form(f"wi_form_{start}"):
        cols = st.columns(2)
        entered = {}
        for i, spec in enumerate(config.FEATURES):
            with cols[i % 2]:
                step = 1.0 if spec.integer else 0.5
                entered[spec.name] = st.number_input(
                    f"{spec.label} ({spec.unit})", min_value=float(spec.minimum), max_value=float(spec.maximum),
                    value=float(min(max(base[spec.name], spec.minimum), spec.maximum)), step=step, help=spec.description,
                    key=f"wi_{start}_{spec.name}")
        run = st.form_submit_button("Run assessment")
    if run:
        clean, errors = validate_features(entered)
        if errors:
            for e in errors:
                st.error(e)
        else:
            with st.spinner("Running the model..."):
                show_result(clean, "wi", "Hypothetical assessment")
footer()
