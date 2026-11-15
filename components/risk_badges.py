"""Badges that always carry a text label and a symbol, so meaning never depends on colour alone."""
from __future__ import annotations

import config
from components.layout import esc

NEUTRAL = {"color": config.GREY, "bg": "#EEF1F6", "symbol": "\u25C7", "word": "N/A"}
STATUS_STYLE = {
    "Open": {"color": config.RED, "bg": "#FDE7E7", "symbol": "\u25CF"},
    "Under review": {"color": config.AMBER, "bg": "#FFF1D6", "symbol": "\u25D0"},
    "Reviewed": {"color": config.BLUE, "bg": "#E6EEFB", "symbol": "\u2714"},
    "Resolved": {"color": config.GREEN, "bg": "#E5F4EA", "symbol": "\u2714"},
    "Complete": {"color": config.GREEN, "bg": "#E5F4EA", "symbol": "\u2714"},
    "Pending": {"color": config.AMBER, "bg": "#FFF1D6", "symbol": "\u25D0"},
    "Missing": {"color": config.RED, "bg": "#FDE7E7", "symbol": "\u2716"},
    "Passed": {"color": config.GREEN, "bg": "#E5F4EA", "symbol": "\u2714"},
    "Failed": {"color": config.RED, "bg": "#FDE7E7", "symbol": "\u2716"},
    "Incomplete": {"color": config.AMBER, "bg": "#FFF1D6", "symbol": "\u25D0"},
    "Due": {"color": config.AMBER, "bg": "#FFF1D6", "symbol": "\u25B2"},
    "Overdue": {"color": config.RED, "bg": "#FDE7E7", "symbol": "\u25A0"},
    "Active": {"color": config.GREEN, "bg": "#E5F4EA", "symbol": "\u25CF"},
    "In transit": {"color": config.BLUE, "bg": "#E6EEFB", "symbol": "\u25B6"},
    "Scheduled": {"color": config.GREY, "bg": "#EEF1F6", "symbol": "\u25F7"},
    "Maintenance": {"color": config.AMBER, "bg": "#FFF1D6", "symbol": "\u2699"},
    "Out of service": {"color": config.RED, "bg": "#FDE7E7", "symbol": "\u2716"},
    "Delayed": {"color": config.AMBER, "bg": "#FFF1D6", "symbol": "\u25B2"},
}


def _badge(style: dict, text: str, big: bool = False) -> str:
    cls = "badge big" if big else "badge"
    return (f'<span class="{cls}" style="color:{style["color"]};background:{style["bg"]}">'
            f'<span aria-hidden="true">{style["symbol"]}</span>{esc(text)}</span>')


def risk_badge(category: str, big: bool = False) -> str:
    style = config.RISK_STYLE.get(category, NEUTRAL)
    word = f'{style["word"]} RISK' if category in config.RISK_STYLE else str(category).upper()
    return _badge(style, word, big)


def severity_badge(severity: str) -> str:
    style = config.SEVERITY_STYLE.get(severity, NEUTRAL)
    return _badge(style, style["word"] if severity in config.SEVERITY_STYLE else str(severity).upper())


def status_badge(status: str) -> str:
    style = STATUS_STYLE.get(status, NEUTRAL)
    return _badge(style, str(status).upper())


def risk_text(category: str) -> str:
    """Plain-text version, safe for dataframes and CSV."""
    style = config.RISK_STYLE.get(category)
    return f'{style["symbol"]} {style["word"]}' if style else str(category)


def severity_text(severity: str) -> str:
    style = config.SEVERITY_STYLE.get(severity)
    return f'{style["symbol"]} {style["word"]}' if style else str(severity)
