"""Load local images as base64 data URIs so they render reliably inside Streamlit HTML (no external hosting)."""
from __future__ import annotations

import base64
import mimetypes
from functools import lru_cache
from pathlib import Path

import config


@lru_cache(maxsize=32)
def data_uri(relative_path: str) -> str | None:
    path = config.ASSETS_DIR / relative_path
    if not path.exists():
        return None
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def img_tag(relative_path: str, alt: str, css_class: str = "", style: str = "") -> str:
    """<img> with a graceful, visible fallback block if the file is missing."""
    uri = data_uri(relative_path)
    if uri is None:
        return f'<div class="img-fallback {css_class}" style="{style}" role="img" aria-label="{alt}">{alt}</div>'
    return f'<img src="{uri}" alt="{alt}" class="{css_class}" style="{style}" loading="lazy"/>'


def page_icon():
    """PIL image for st.set_page_config(page_icon=...); returns an emoji string if the file is missing."""
    path = config.ASSETS_DIR / "icons" / "favicon.png"
    if path.exists():
        try:
            from PIL import Image

            return Image.open(path)
        except Exception:
            pass
    return "\U0001F69B"
