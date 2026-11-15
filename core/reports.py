"""Report builders: CSV (always available) and an optional one-page PDF summary (needs reportlab)."""
from __future__ import annotations

import io
from datetime import datetime

import pandas as pd

import config
from core import analytics, data_store


def _origin_note(df: pd.DataFrame) -> str:
    if "data_origin" in df.columns and not df.empty:
        origins = sorted(set(df["data_origin"].astype(str)))
        return "; ".join(origins)
    return config.ORIGIN_DEMO


def to_csv_bytes(title: str, df: pd.DataFrame) -> bytes:
    """CSV with a short commented header: title, generation time and data origin."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    header = (
        f"# {config.APP_NAME} - {title}\n"
        f"# Generated: {stamp} (local time)\n"
        f"# Data origin: {_origin_note(df)}\n"
        f"# Prototype report. Records are fictional demonstration data unless marked '{config.ORIGIN_USER}'.\n"
    )
    return (header + df.to_csv(index=False)).encode("utf-8")


def fleet_summary_frame() -> pd.DataFrame:
    f = analytics.fleet_overview()
    cols = ["truck_id", "vehicle_type", "registration", "driver_name", "status", "inspection_status", "cargo_type",
            "location_name", "destination", "last_maintenance", "mileage_km", "risk_category", "data_origin"]
    return f[cols]


def driver_risk_frame() -> pd.DataFrame:
    d = analytics.driver_assessments().copy()
    for col in ["risk_index", "p_low", "p_elevated", "p_high"]:
        d[col] = d[col].round(3)
    cols = ["driver_id", "name", "assigned_truck_id"] + config.FEATURE_NAMES + [
        "risk_category", "risk_index", "p_low", "p_elevated", "p_high", "data_origin"]
    d = d[cols]
    d["review_note"] = "Decision support only. Human review required."
    return d


def hazardous_trip_frame() -> pd.DataFrame:
    trips = data_store.load("trips")
    trips = trips[trips["is_hazardous"]]
    checks = data_store.load("cargo_checks")
    outstanding = (
        checks[checks["status"] != "Complete"].groupby("trip_id")["item"].apply(lambda s: "; ".join(s)).rename("outstanding_items")
    )
    return trips.merge(outstanding, on="trip_id", how="left").fillna({"outstanding_items": "None recorded"})


def inspection_frame() -> pd.DataFrame:
    return data_store.load("inspections")


def alert_frame() -> pd.DataFrame:
    return data_store.load("safety_alerts")


def pdf_summary_bytes() -> bytes | None:
    """One-page executive summary. Returns None if reportlab is not installed."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError:
        return None

    k = analytics.kpis()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="TruckGuard AI - Fleet safety summary", author=config.AUTHOR)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], textColor=colors.HexColor(config.NAVY), fontSize=20, alignment=0)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=colors.HexColor(config.NAVY), fontSize=12)
    body = ParagraphStyle("b", parent=styles["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor(config.GREY))

    story = [
        Paragraph("TruckGuard AI - Fleet safety summary", h1),
        Paragraph(f"Generated {datetime.now():%Y-%m-%d %H:%M} (local time). Data origin: demonstration (synthetic) unless marked user-entered.", small),
        Spacer(1, 6 * mm),
    ]
    table = Table(
        [
            ["Trucks", k["total_trucks"], "Drivers", k["total_drivers"]],
            ["Active trips", k["active_trips"], "Hazardous cargo trips", k["hazardous_trips"]],
            ["Awaiting inspection", k["awaiting_inspection"], "Open / under-review alerts", k["open_alerts"]],
            ["Drivers assessed Low", k["risk_counts"]["Low"], "Drivers assessed Elevated / High",
             f'{k["risk_counts"]["Elevated"]} / {k["risk_counts"]["High"]}'],
        ],
        colWidths=[45 * mm, 25 * mm, 60 * mm, 25 * mm],
    )
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D1DD")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F8")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EEF2F8")),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [table, Spacer(1, 6 * mm), Paragraph("Fleet", h2)]

    fleet = fleet_summary_frame()
    rows = [["Truck", "Driver", "Status", "Inspection", "Cargo", "Assessed driver risk"]] + [
        [r.truck_id, r.driver_name, r.status, r.inspection_status, r.cargo_type[:30], r.risk_category] for r in fleet.itertuples()
    ]
    ft = Table(rows, repeatRows=1, colWidths=[20 * mm, 32 * mm, 22 * mm, 24 * mm, 45 * mm, 32 * mm])
    ft.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(config.NAVY)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D1DD")), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
    ]))
    story += [ft, Spacer(1, 6 * mm), Paragraph("Important", h2),
              Paragraph(config.PROTOTYPE_NOTICE, body), Spacer(1, 2 * mm),
              Paragraph(config.SYNTHETIC_NOTICE, body), Spacer(1, 2 * mm),
              Paragraph(config.HUMAN_REVIEW_NOTICE, body)]
    doc.build(story)
    return buf.getvalue()
