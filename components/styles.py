"""Global CSS. Explicit colours are used inside custom components so they stay readable in any theme."""
import streamlit as st

import config

CSS = f"""
<style>
:root {{
  --navy:{config.NAVY}; --navy2:{config.NAVY_2}; --slate:{config.SLATE}; --orange:{config.ORANGE};
  --blue:{config.BLUE}; --green:{config.GREEN}; --amber:{config.AMBER}; --red:{config.RED}; --grey:{config.GREY};
  --card:#FFFFFF; --line:#DDE3EE; --ink:#0F1B33; --muted:#53617A;
}}
.block-container {{ padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1280px; }}
h1, h2, h3 {{ color: var(--ink); letter-spacing: -0.01em; }}
a {{ color: var(--blue); }}

/* ---- hero ---- */
.tg-hero {{ display:grid; grid-template-columns: 1.15fr 0.85fr; gap:0; background:linear-gradient(135deg,var(--navy) 0%, var(--navy2) 60%, #1B3158 100%);
  border-radius:18px; overflow:hidden; border:1px solid #223559; margin-bottom:18px; }}
.tg-hero .copy {{ padding:34px 38px; color:#EAF0FA; }}
.tg-hero .brand {{ display:flex; align-items:center; gap:12px; margin-bottom:14px; }}
.tg-hero .brand img {{ width:46px; height:46px; }}
.tg-hero .wordmark {{ font-size:1.05rem; font-weight:700; letter-spacing:.14em; color:#FFFFFF; text-transform:uppercase; }}
.tg-hero .wordmark b {{ color:var(--orange); }}
.tg-hero h1 {{ color:#FFFFFF; font-size:2.3rem; line-height:1.15; margin:0 0 10px 0; }}
.tg-hero .tagline {{ color:#FFB27A; font-weight:600; letter-spacing:.04em; margin-bottom:12px; }}
.tg-hero p {{ color:#C9D6EC; font-size:1.0rem; line-height:1.6; margin:0 0 16px 0; }}
.tg-hero .chips {{ display:flex; flex-wrap:wrap; gap:8px; }}
.tg-hero .chip {{ border:1px solid #3A5183; color:#DCE7FA; padding:5px 12px; border-radius:999px; font-size:.82rem; background:rgba(255,255,255,.04); }}
.tg-hero .pic {{ position:relative; min-height:300px; }}
.tg-hero .pic img {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; object-position:center 55%; }}
.tg-hero .pic::after {{ content:""; position:absolute; inset:0; background:linear-gradient(90deg,var(--navy) 0%, rgba(11,23,48,0) 35%); }}
@media (max-width: 900px) {{ .tg-hero {{ grid-template-columns:1fr; }} .tg-hero .pic {{ min-height:220px; }} .tg-hero .pic::after {{ background:linear-gradient(0deg,var(--navy) 0%, rgba(11,23,48,0) 40%); }} }}

/* ---- page header ---- */
.tg-pagehead {{ display:grid; grid-template-columns: 1fr 260px; background:linear-gradient(135deg,var(--navy),var(--navy2)); border-radius:16px; overflow:hidden; margin-bottom:16px; border:1px solid #223559; }}
.tg-pagehead.noimg {{ grid-template-columns:1fr; }}
.tg-pagehead .copy {{ padding:22px 28px; }}
.tg-pagehead h1 {{ color:#FFFFFF; font-size:1.7rem; margin:0 0 4px 0; }}
.tg-pagehead p {{ color:#C9D6EC; margin:0; font-size:.98rem; }}
.tg-pagehead .pic {{ position:relative; min-height:110px; }}
.tg-pagehead .pic img {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }}
.tg-pagehead .pic::after {{ content:""; position:absolute; inset:0; background:linear-gradient(90deg,var(--navy2) 0%, rgba(20,35,63,0) 60%); }}
@media (max-width: 800px) {{ .tg-pagehead {{ grid-template-columns:1fr; }} .tg-pagehead .pic {{ display:none; }} }}

/* ---- KPI cards ---- */
.kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:14px; margin:6px 0 14px 0; }}
.kpi {{ background:var(--card); border:1px solid var(--line); border-left:5px solid var(--blue); border-radius:12px; padding:14px 16px;
  box-shadow:0 1px 2px rgba(15,27,51,.05); }}
.kpi .label {{ color:var(--muted); font-size:.82rem; font-weight:600; letter-spacing:.02em; }}
.kpi .value {{ color:var(--ink); font-size:1.9rem; font-weight:750; line-height:1.2; }}
.kpi .sub {{ color:var(--muted); font-size:.8rem; }}

/* ---- cards ---- */
.card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px 18px; margin-bottom:12px; box-shadow:0 1px 2px rgba(15,27,51,.05); color:var(--ink); }}
.card h4 {{ margin:0 0 8px 0; color:var(--ink); font-size:1.02rem; }}
.card .row {{ display:flex; justify-content:space-between; gap:12px; padding:5px 0; border-bottom:1px dashed #E5EAF3; font-size:.92rem; }}
.card .row:last-child {{ border-bottom:none; }}
.card .row span:first-child {{ color:var(--muted); }}
.card .row span:last-child {{ color:var(--ink); font-weight:600; text-align:right; }}
.card.feature {{ border-top:4px solid var(--orange); }}

/* ---- badges ---- */
.badge {{ display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px; font-size:.78rem; font-weight:700; letter-spacing:.04em; border:1px solid currentColor; }}
.badge.big {{ font-size:1rem; padding:6px 16px; }}

/* ---- notices ---- */
.notice {{ border-radius:10px; padding:11px 14px; font-size:.9rem; margin:8px 0 14px 0; border:1px solid; line-height:1.5; }}
.notice.info {{ background:#E8F0FD; border-color:#B9CFF5; color:#173A7A; }}
.notice.warn {{ background:#FFF4DC; border-color:#F0D08A; color:#6B4A00; }}
.notice.danger {{ background:#FDE9E9; border-color:#F0B4B4; color:#7A1515; }}
.notice.ok {{ background:#E6F5EC; border-color:#B4DFC4; color:#145B33; }}
.notice b {{ font-weight:700; }}

/* ---- image cards ---- */
.gallery {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; margin:8px 0 16px 0; }}
.imgcard {{ position:relative; border-radius:14px; overflow:hidden; border:1px solid var(--line); background:var(--navy); }}
.imgcard img {{ display:block; width:100%; height:190px; object-fit:cover; }}
.imgcard .cap {{ padding:12px 14px; background:#FFFFFF; color:var(--ink); }}
.imgcard .cap b {{ display:block; margin-bottom:2px; }}
.imgcard .cap span {{ color:var(--muted); font-size:.86rem; }}
.img-fallback {{ display:flex; align-items:center; justify-content:center; min-height:120px; background:linear-gradient(135deg,var(--navy),var(--slate)); color:#DCE7FA; font-weight:600; padding:12px; text-align:center; }}

/* ---- section titles / legend ---- */
.section-title {{ font-size:1.15rem; font-weight:700; color:var(--ink); margin:20px 0 6px 0; padding-left:10px; border-left:4px solid var(--orange); }}
.legend {{ display:flex; flex-wrap:wrap; gap:14px; font-size:.86rem; color:var(--ink); background:#FFFFFF; border:1px solid var(--line); border-radius:10px; padding:8px 12px; margin:8px 0; }}
.legend i {{ display:inline-block; width:12px; height:12px; border-radius:50%; margin-right:6px; vertical-align:-1px; }}
.footer {{ color:var(--muted); font-size:.82rem; text-align:center; margin-top:28px; padding-top:12px; border-top:1px solid var(--line); }}
.small {{ color:var(--muted); font-size:.84rem; }}
.prob-row {{ display:flex; align-items:center; gap:10px; margin:5px 0; font-size:.9rem; color:var(--ink); }}
.prob-row .name {{ width:96px; font-weight:600; }}
.prob-row .bar {{ flex:1; background:#EDF1F8; border-radius:6px; height:14px; overflow:hidden; }}
.prob-row .bar > div {{ height:100%; }}
.prob-row .pct {{ width:52px; text-align:right; font-variant-numeric:tabular-nums; }}
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
