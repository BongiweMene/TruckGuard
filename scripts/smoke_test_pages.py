"""Offline smoke test: executes every page script against a *stub* Streamlit/Plotly/Folium.

This catches typos, bad imports, wrong column names and logic errors in our own code, but it does NOT test the
real Streamlit, Plotly or Folium APIs or how anything looks. Always also run the real app (see README).

Run from the project root:  python scripts/smoke_test_pages.py
"""
from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Ctx:
    """Context manager / column stand-in that forwards widget calls to the stub module."""

    def __init__(self, st=None):
        self._st = st

    def __enter__(self, *a):
        return self

    def __exit__(self, *a):
        return False

    def __getattr__(self, name):
        return getattr(self._st, name) if self._st is not None else MagicMock()


def make_streamlit(submit: bool = False):
    st = types.ModuleType("streamlit")
    ctx = lambda *a, **k: Ctx(st)

    def columns(spec, **k):
        n = spec if isinstance(spec, int) else len(spec)
        return [Ctx(st) for _ in range(n)]

    def first(options, *a, index=0, **k):
        options = list(options)
        return options[index] if options else None

    st.session_state = {}
    st.columns = columns
    st.tabs = lambda labels, **k: [Ctx(st) for _ in labels]
    for name in ("form", "expander", "spinner", "sidebar", "container", "popover"):
        setattr(st, name, ctx)
    st.sidebar = Ctx(st)
    st.selectbox = lambda label, options, index=0, **k: first(options, index=index)
    st.radio = lambda label, options, index=0, **k: first(options, index=index)
    st.multiselect = lambda label, options, default=None, **k: list(default) if default else []
    st.slider = lambda label, mn=0, mx=100, value=0, step=None, **k: value
    st.number_input = lambda label, min_value=None, max_value=None, value=0, **k: value
    st.text_input = lambda label, value="", **k: value
    st.text_area = lambda label, value="", **k: value
    st.date_input = lambda label, value=None, **k: value
    st.checkbox = lambda *a, **k: False
    st.button = lambda *a, **k: False
    st.form_submit_button = lambda *a, **k: submit
    st.download_button = lambda *a, **k: False
    st.stop = lambda: (_ for _ in ()).throw(SystemExit)
    st.rerun = lambda: None
    for name in ("markdown", "write", "caption", "dataframe", "plotly_chart", "progress", "success", "error", "warning", "info",
                 "toast", "divider", "set_page_config", "title", "header", "subheader", "metric", "image", "table"):
        setattr(st, name, MagicMock())
    st.Page = MagicMock()
    st.navigation = MagicMock()
    return st


def install_stubs(submit: bool = False):
    sys.modules["streamlit"] = make_streamlit(submit)
    for mod in ("plotly", "plotly.express", "plotly.graph_objects", "folium", "streamlit_folium"):
        sys.modules[mod] = MagicMock()
    sys.modules["plotly"].express = sys.modules["plotly.express"]
    sys.modules["plotly"].graph_objects = sys.modules["plotly.graph_objects"]


def run_all() -> int:
    failures = 0
    for submit in (False, True):
        for name in list(sys.modules):
            if name.startswith(("components", "core", "models")):
                del sys.modules[name]
        install_stubs(submit)
        mode = "form submitted" if submit else "initial render"
        for page in sorted((ROOT / "app_pages").glob("*.py"), key=lambda p: int(p.name.split("_")[0])):
            try:
                runpy.run_path(str(page), run_name="__main__")
                print(f"OK   [{mode}] {page.name}")
            except SystemExit:
                print(f"OK   [{mode}] {page.name} (stopped early by design)")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL [{mode}] {page.name}: {type(exc).__name__}: {exc}")
    return failures


if __name__ == "__main__":
    # Use a throw-away user_data folder so form-submit runs never touch real data.
    import tempfile

    import config

    tmp = tempfile.mkdtemp(prefix="truckguard_smoke_")
    config.USER_DATA_DIR = Path(tmp) / "user_data"
    original = config.USER_DATA_DIR
    code = run_all()
    sys.exit(1 if code else 0)
