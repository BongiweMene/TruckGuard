"""KPI cards."""
from __future__ import annotations

from components.layout import esc, show


def kpi_row(items: list[dict]) -> None:
    """items: [{label, value, sub?, color?}]"""
    cards = []
    for item in items:
        color = item.get("color", "#2F6FDB")
        sub = f'<div class="sub">{esc(item["sub"])}</div>' if item.get("sub") else ""
        cards.append(
            f'<div class="kpi" style="border-left-color:{color}"><div class="label">{esc(item["label"])}</div>'
            f'<div class="value">{esc(item["value"])}</div>{sub}</div>'
        )
    show(f'<div class="kpi-grid">{"".join(cards)}</div>')
