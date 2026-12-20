"""One small visual system shared by every page (same look as the author's other portfolio apps).

Every helper escapes the text it is given, so a value can never inject HTML.
"""
from html import escape

import streamlit as st

BLUE, INK, MUTED, GRID, BG = "#1D4ED8", "#0F172A", "#64748B", "#E2E8F0", "#FFFFFF"

CSS = """
<style>
.block-container {max-width: 1080px; padding-top: 2.2rem; padding-bottom: 3rem;}
footer {visibility: hidden;}
h1, h2, h3 {letter-spacing: -0.015em;}
[data-testid="stSidebar"] {border-right: 1px solid #E2E8F0;}
[data-testid="stMain"] h2, [data-testid="stMain"] h3 {color: #0F172A; font-weight: 700;}
[data-testid="stDataFrame"], [data-testid="stTable"] {border: 1px solid #E2E8F0; border-radius: 12px; overflow: hidden;}
[data-testid="stMetric"] {background: #F5F8FC; border: 1px solid #E2E8F0; border-radius: 14px; padding: 14px 16px;}
[data-testid="stAlert"] {border-radius: 12px;}
.aic-eyebrow {color: #1D4ED8; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
  margin: 1.2rem 0 0.3rem;}
.aic-h1 {font-size: clamp(2rem, 4.4vw, 3.1rem); font-weight: 750; line-height: 1.1; color: #0F172A; margin: 0.5rem 0 0.8rem;}
.aic-h1 span {color: #1D4ED8;}
.aic-sub {color: #475569; font-size: 1.1rem; line-height: 1.55; max-width: 720px; margin-bottom: 1.4rem;}
.aic-card {background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px; padding: 18px 20px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04); height: 100%; margin-bottom: 0.8rem;}
.aic-card .icon {font-size: 1.4rem; line-height: 1; margin-bottom: 0.55rem;}
.aic-card .title {font-weight: 700; color: #0F172A; font-size: 1.02rem; margin-bottom: 0.25rem;}
.aic-card .body {color: #475569; font-size: 0.92rem; line-height: 1.45;}
.aic-stat {background: #F5F8FC; border: 1px solid #E2E8F0; border-radius: 14px; padding: 16px 18px; height: 100%;
  margin-bottom: 0.8rem;}
.aic-stat .value {font-size: 1.8rem; font-weight: 750; color: #1D4ED8; line-height: 1.1;}
.aic-stat .label {color: #64748B; font-size: 0.86rem; margin-top: 0.25rem;}
.aic-page-title {font-size: 1.9rem; font-weight: 700; color: #0F172A; margin: 0;}
.aic-page-sub {color: #64748B; font-size: 0.98rem; margin: 0.2rem 0 1.2rem;}
.aic-footer {color: #64748B; font-size: 0.86rem; border-top: 1px solid #E2E8F0; padding-top: 1rem; margin-top: 2.5rem;}
.aic-footer a {color: #1D4ED8; text-decoration: none; margin-right: 1.1rem; font-weight: 600;}
.aic-footer p {margin: 0.6rem 0 0;}
.aic-brand {font-weight: 750; font-size: 1.1rem; color: #0F172A; margin-bottom: 0.1rem;}
.aic-brand-sub {color: #64748B; font-size: 0.82rem; margin-bottom: 0.6rem;}
@media (max-width: 640px) {
  .block-container {padding-top: 3.6rem;}
  .aic-sub {font-size: 1rem;}
}
</style>
"""


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def apply_style(brand, brand_sub):
    html(CSS)
    st.sidebar.markdown(f'<div class="aic-brand">{escape(brand)}</div><div class="aic-brand-sub">{escape(brand_sub)}</div>',
                        unsafe_allow_html=True)


def stat(value, label):
    return f'<div class="aic-stat"><div class="value">{escape(value)}</div><div class="label">{escape(label)}</div></div>'


def card(title, body, icon=""):
    icon_html = f'<div class="icon">{escape(icon)}</div>' if icon else ""
    return (f'<div class="aic-card">{icon_html}<div class="title">{escape(title)}</div>'
            f'<div class="body">{escape(body)}</div></div>')


def hero(eyebrow, before, highlight, after, sub):
    return (f'<div class="aic-eyebrow">{escape(eyebrow)}</div>'
            f'<div class="aic-h1">{escape(before)}<span>{escape(highlight)}</span>{escape(after)}</div>'
            f'<div class="aic-sub">{escape(sub)}</div>')


def page_header(title, subtitle):
    html(f'<div class="aic-page-title">{escape(title)}</div><div class="aic-page-sub">{escape(subtitle)}</div>')


def footer(links, note):
    anchors = "".join(f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(text)}</a>' for text, url in links)
    return f'<div class="aic-footer">{anchors}<p>{escape(note)}</p></div>'
