"""Reusable, XSS-safe editorial components for SwiftShip Recon.

All dynamic strings are escaped via ``escape_user_text`` from ``src.security``.
Layout favors open hairline-ruled typography over generic boxed cards.
"""

from __future__ import annotations

import streamlit as st

from src.security import escape_user_text


def render_brand_header(
    *,
    section_label: str,
    is_simulation_mode: bool,
    env_label: str,
    admin_unlocked: bool,
) -> None:
    """Render bold editorial masthead with live mode/environment tags."""
    mode_cls = "ed-tag-warn" if is_simulation_mode else "ed-tag-volt"
    mode_txt = "SIMULATION LIVE" if is_simulation_mode else "SEED BASELINE"
    auth_txt = "ADMIN UNLOCKED" if admin_unlocked else "READ ONLY"
    safe_section = escape_user_text(section_label.upper())
    safe_env = escape_user_text(env_label.upper())

    html = (
        f'<div class="ed-hero">'
        f'  <div class="ed-hero-meta">'
        f'    <span>SWIFTSHIP LOGISTICS  //  {safe_section}</span>'
        f'    <span>DECIMAL EXACT  ·  SQLITE WAL</span>'
        f'  </div>'
        f'  <h1 class="ed-hero-title">WHERE THE <span class="ed-hero-accent">MONEY</span><br>IS LEAKING.</h1>'
        f'  <div class="ed-hero-foot">'
        f'    <p class="ed-hero-copy">'
        f'      Three disconnected systems — ERP orders, carrier tracking webhooks, and billing ledgers — '
        f'      reconciled down to the cent with immutable quarantine traceability.'
        f'    </p>'
        f'    <div class="ed-tag-row">'
        f'      <span class="ed-tag {mode_cls}">{escape_user_text(mode_txt)}</span>'
        f'      <span class="ed-tag">{escape_user_text(auth_txt)}</span>'
        f'      <span class="ed-tag">{safe_env}</span>'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_telemetry_kpis(
    *,
    gross_exposure: str,
    sla_rate: str,
    sla_meta: str,
    overcharges: str,
    overcharges_meta: str,
    quarantined: str,
    buckets: list[tuple[str, str]],
) -> None:
    """Render full-width open-grid KPI telemetry strip + disjoint bucket ticker."""
    html = (
        f'<div class="ed-stat-grid">'
        f'  <div class="ed-stat-cell">'
        f'    <p class="ed-stat-idx">01 / GROSS EXPOSURE (SYNTHETIC)</p>'
        f'    <p class="ed-stat-num ed-stat-num-volt">{escape_user_text(gross_exposure)}</p>'
        f'    <p class="ed-stat-meta">Disjoint sum · not realized savings</p>'
        f'  </div>'
        f'  <div class="ed-stat-cell">'
        f'    <p class="ed-stat-idx">02 / SLA BREACH RATE</p>'
        f'    <p class="ed-stat-num ed-stat-num-warn">{escape_user_text(sla_rate)}</p>'
        f'    <p class="ed-stat-meta">{escape_user_text(sla_meta)}</p>'
        f'  </div>'
        f'  <div class="ed-stat-cell">'
        f'    <p class="ed-stat-idx">03 / OVERCHARGES</p>'
        f'    <p class="ed-stat-num ed-stat-num-danger">{escape_user_text(overcharges)}</p>'
        f'    <p class="ed-stat-meta">{escape_user_text(overcharges_meta)}</p>'
        f'  </div>'
        f'  <div class="ed-stat-cell">'
        f'    <p class="ed-stat-idx">04 / QUARANTINED</p>'
        f'    <p class="ed-stat-num">{escape_user_text(quarantined)}</p>'
        f'    <p class="ed-stat-meta">Payloads preserved immutably</p>'
        f'  </div>'
        f'</div>'
    )
    bucket_cells = "".join(
        f'<div>'
        f'  <p class="ed-bucket-label">{escape_user_text(lbl)}</p>'
        f'  <p class="ed-bucket-val">{escape_user_text(val)}</p>'
        f'</div>'
        for lbl, val in buckets
    )
    st.markdown(html + f'<div class="ed-bucket-row">{bucket_cells}</div>', unsafe_allow_html=True)


def render_section_header(index: str, title: str, note: str | None = None) -> None:
    """Render editorial numbered section divider."""
    note_html = (
        f'<p class="ed-section-note">{escape_user_text(note)}</p>'
        if note
        else ""
    )
    st.markdown(
        f'<div class="ed-section">'
        f'  <div class="ed-section-left">'
        f'    <span class="ed-section-idx">{escape_user_text(index)}</span>'
        f'    <h2 class="ed-section-title">{escape_user_text(title)}</h2>'
        f'  </div>'
        f'  {note_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_fix_row(rank: int, title: str, value_usd: str, record_count: int, description: str) -> None:
    """Render sharp open-grid ranked remediation fix column."""
    st.markdown(
        f'<div class="ed-fix-item">'
        f'  <div class="ed-fix-idx">PRIORITY 0{int(rank)}  //  {int(record_count)} RECORDS</div>'
        f'  <p class="ed-fix-value">{escape_user_text(value_usd)}</p>'
        f'  <p class="ed-fix-title">{escape_user_text(title)}</p>'
        f'  <p class="ed-fix-desc">{escape_user_text(description)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_status_kv(label: str, value: str) -> None:
    """Render compact sharp key/value status item for Audit & Health."""
    st.markdown(
        f'<div class="ed-fix-item">'
        f'  <div class="ed-bucket-label">{escape_user_text(label)}</div>'
        f'  <p class="ed-bucket-val">{escape_user_text(value)}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )
