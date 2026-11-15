"""Small layout helpers (HTML snippets)."""
from __future__ import annotations

import html as _html

import streamlit as st

import config
from components.images import img_tag


def clean(markup: str) -> str:
    """Strip indentation/blank lines so Markdown never treats the HTML as a code block."""
    return "\n".join(line.strip() for line in markup.splitlines() if line.strip())


def show(markup: str) -> None:
    st.markdown(clean(markup), unsafe_allow_html=True)


def esc(value) -> str:
    return _html.escape(str(value))


def page_header(title: str, subtitle: str, image: str | None = None, alt: str = "") -> None:
    pic = f'<div class="pic">{img_tag(image, alt or title)}</div>' if image else ""
    cls = "tg-pagehead" if image else "tg-pagehead noimg"
    show(f'<div class="{cls}"><div class="copy"><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>{pic}</div>')


def notice(kind: str, text: str, title: str | None = None) -> None:
    head = f"<b>{esc(title)}</b> " if title else ""
    show(f'<div class="notice {kind}" role="note">{head}{esc(text)}</div>')


def prototype_notice() -> None:
    notice("info", config.PROTOTYPE_NOTICE, "Prototype.")


def synthetic_notice() -> None:
    notice("warn", config.SYNTHETIC_NOTICE, "Demonstration data.")


def human_review_notice() -> None:
    notice("warn", config.HUMAN_REVIEW_NOTICE, "Human review required.")


def section_title(text: str) -> None:
    show(f'<div class="section-title">{esc(text)}</div>')


def card(title: str, rows: list[tuple[str, str]], feature: bool = False) -> None:
    body = "".join(f'<div class="row"><span>{esc(k)}</span><span>{v}</span></div>' for k, v in rows)
    cls = "card feature" if feature else "card"
    show(f'<div class="{cls}"><h4>{esc(title)}</h4>{body}</div>')


def footer() -> None:
    show(f'<div class="footer">{config.APP_NAME} &middot; AI-assisted safety decision-support prototype &middot; '
         f'Demonstration data only &middot; Built by {config.AUTHOR}</div>')
