"""Plotly charts. All figures are built from data passed in; nothing is hard-coded."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import config

FONT = dict(family="Segoe UI, Arial, sans-serif", color=config.NAVY, size=13)
RISK_COLORS = {lvl: s["color"] for lvl, s in config.RISK_STYLE.items()}
RISK_COLORS["Not assessed"] = config.GREY


def _style(fig: go.Figure, height: int = 320) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=FONT, title=dict(font=dict(size=15)), legend=dict(orientation="h", y=-0.15),
    )
    return fig


def risk_distribution(counts: dict[str, int]) -> go.Figure:
    labels = [k for k, v in counts.items() if v > 0] or list(counts)
    values = [counts[k] for k in labels]
    fig = go.Figure(go.Pie(
        labels=[f'{config.RISK_STYLE[l]["symbol"]} {l}' for l in labels], values=values, hole=0.58,
        marker=dict(colors=[RISK_COLORS[l] for l in labels], line=dict(color="white", width=2)),
        textinfo="label+value", sort=False,
    ))
    fig.update_layout(title="Assessed driver risk distribution", showlegend=False)
    return _style(fig)


def driver_risk_bars(df: pd.DataFrame) -> go.Figure:
    d = df.dropna(subset=["risk_index"]).sort_values("risk_index")
    fig = go.Figure(go.Bar(
        x=d["risk_index"], y=d["name"], orientation="h",
        marker_color=[RISK_COLORS.get(c, config.GREY) for c in d["risk_category"]],
        text=[f'{c} ({v:.0f})' for c, v in zip(d["risk_category"], d["risk_index"])], textposition="auto",
        hovertemplate="%{y}: risk index %{x:.0f}<extra></extra>",
    ))
    fig.update_xaxes(range=[0, 100], title="Risk index (0-100, model estimate)")
    fig.update_layout(title="Driver risk comparison")
    return _style(fig)


def cargo_breakdown(df: pd.DataFrame) -> go.Figure:
    fig = px.bar(df, x="load_kg", y="cargo_class", orientation="h", text="trips",
                 color_discrete_sequence=[config.BLUE], labels={"load_kg": "Total load (kg)", "cargo_class": ""})
    fig.update_traces(texttemplate="%{text} trip(s)", textposition="outside", cliponaxis=False)
    fig.update_layout(title="Cargo categories by load")
    return _style(fig)


def trip_status(df: pd.DataFrame) -> go.Figure:
    colors = {"In transit": config.BLUE, "Scheduled": config.GREY, "Completed": config.GREEN, "Delayed": config.AMBER}
    fig = px.bar(df, x="status", y="trips", color="status", color_discrete_map=colors, text="trips",
                 labels={"status": "", "trips": "Trips"})
    fig.update_layout(title="Trip status overview", showlegend=False)
    fig.update_yaxes(dtick=1)
    return _style(fig)


def probability_bars(probabilities: dict[str, float]) -> go.Figure:
    levels = list(probabilities)
    fig = go.Figure(go.Bar(
        x=[probabilities[l] * 100 for l in levels], y=levels, orientation="h",
        marker_color=[RISK_COLORS[l] for l in levels], text=[f"{probabilities[l] * 100:.0f}%" for l in levels], textposition="auto",
    ))
    fig.update_xaxes(range=[0, 100], title="Model probability (%)")
    fig.update_layout(title="Model probability by category")
    fig.update_yaxes(autorange="reversed")
    return _style(fig, 240)


def contributions(df: pd.DataFrame) -> go.Figure:
    d = df.sort_values("contribution")
    colors = [config.RED if v > 0.05 else config.GREEN if v < -0.05 else config.GREY for v in d["contribution"]]
    fig = go.Figure(go.Bar(
        x=d["contribution"], y=d["label"], orientation="h", marker_color=colors,
        text=[f"{v:+.1f}" for v in d["contribution"]], textposition="auto",
        hovertemplate="%{y}: %{x:+.1f} index points<extra></extra>",
    ))
    fig.update_layout(title="Association with this assessment (index points vs. typical low-risk value)")
    fig.update_xaxes(zeroline=True, title="Positive = associated with a higher assessed risk (not causal)")
    return _style(fig, 360)


def confusion_heatmap(matrix: list[list[int]], labels: list[str]) -> go.Figure:
    fig = go.Figure(go.Heatmap(
        z=matrix, x=[f"Predicted {l}" for l in labels], y=[f"Actual {l}" for l in labels],
        colorscale=[[0, "#F3F5F9"], [1, config.BLUE]], showscale=False,
        text=matrix, texttemplate="%{text}", textfont=dict(size=16),
    ))
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(title="Confusion matrix (held-out synthetic test set)")
    return _style(fig, 340)


def importance_bar(df: pd.DataFrame, column: str, title: str, labels: dict[str, str]) -> go.Figure:
    d = df.sort_values(column).copy()
    d["label"] = d["feature"].map(labels)
    fig = go.Figure(go.Bar(x=d[column], y=d["label"], orientation="h", marker_color=config.BLUE,
                           text=[f"{v:.3f}" for v in d[column]], textposition="auto"))
    fig.update_layout(title=title)
    return _style(fig, 360)
