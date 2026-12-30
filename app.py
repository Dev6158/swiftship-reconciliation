"""Thin Streamlit entrypoint for SwiftShip Recon.

Editorial telemetry aesthetic inspired by high-contrast motorsport design:
deep olive-charcoal canvas, acid lime accent, warm off-white typography,
condensed display headlines, and sharp hairline-ruled layouts.
"""

from __future__ import annotations

import streamlit as st

from src.config import ReconciliationConfig
from src.db import init_db
from src.pipeline import run_full_pipeline
from src.security import (
    format_safe_error,
    get_app_env,
    get_configured_admin_token,
    verify_admin_token,
)
from src.simulator import has_active_simulation
from ui.components import render_brand_header
from ui.theme import (
    THEME_STATE_KEY,
    build_theme_css,
    get_active_theme,
    set_active_theme,
)
from ui.views import (
    render_audit_and_health,
    render_charts_and_top_fixes,
    render_diagnosis_and_emails,
    render_dirty_data_simulator,
    render_exception_explorer,
    render_kpi_section,
    render_quarantine_management,
)


NAV_ITEMS: tuple[str, ...] = (
    "01  Overview",
    "02  Reconciliation",
    "03  Financial Analysis",
    "04  Exception Diagnosis",
    "05  Dirty Data Simulator",
    "06  Quarantine",
    "07  Audit & Health",
)


def _render_sidebar() -> tuple[str, str | None]:
    """Render minimal editorial sidebar navigation and fail-closed admin gate."""
    with st.sidebar:
        st.markdown(
            '<div class="ed-side-brand">SWIFTSHIP<br>RECON</div>'
            '<div class="ed-side-sub">FREIGHT INTELLIGENCE</div>',
            unsafe_allow_html=True,
        )
        selected_page = st.radio(
            "Navigation",
            options=NAV_ITEMS,
            index=0,
            label_visibility="collapsed",
        )

        st.divider()
        st.caption("ADMIN ACCESS")
        admin_token: str | None = None
        if not get_configured_admin_token():
            st.caption(
                "Locked. Set `SWIFTSHIP_ADMIN_TOKEN` via environment or Streamlit Secrets to unlock mutations."
            )
        else:
            token_input = st.text_input(
                "Admin Token",
                type="password",
                help="Required for Simulator, Reset, and Quarantine mutations.",
            )
            if token_input and verify_admin_token(token_input):
                st.success("Session authenticated.")
                admin_token = token_input
            elif token_input:
                st.error("Invalid token.")
            else:
                st.caption("Enter token to unlock mutating controls.")

        st.divider()
        st.caption(f"ENV: `{get_app_env().upper()}`")
        st.caption("MATH: `DECIMAL`  ·  DB: `SQLITE WAL`")

    return selected_page, admin_token


def _render_top_toggle() -> None:
    """Render top-right editorial theme polarity toggle (dark default)."""
    current = get_active_theme()
    _, right = st.columns([5.8, 1.2], vertical_alignment="center")
    with right:
        is_light = st.toggle(
            "Light mode",
            value=(current.name == "light"),
            key="theme_toggle_switch",
            help="Toggle between signature olive-charcoal dark mode and warm bone light mode.",
        )
        target_mode = "light" if is_light else "dark"
        if st.session_state.get(THEME_STATE_KEY, "dark") != target_mode:
            set_active_theme(target_mode)
            st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="SwiftShip Recon",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    if THEME_STATE_KEY not in st.session_state:
        set_active_theme("dark")

    tokens = get_active_theme()
    st.markdown(build_theme_css(tokens), unsafe_allow_html=True)

    config = ReconciliationConfig()
    try:
        if not config.db_path.exists():
            with st.spinner("Initializing deterministic dataset and SQLite database..."):
                run_full_pipeline(config, regenerate_data=True)
        else:
            init_db(config.db_path)
    except Exception as exc:
        st.error(format_safe_error(exc, "database initialization"))
        st.stop()

    selected_page, admin_token = _render_sidebar()
    is_sim_mode = has_active_simulation(config.db_path)

    _render_top_toggle()
    page_label = selected_page.split("  ", 1)[1] if "  " in selected_page else selected_page
    render_brand_header(
        section_label=page_label,
        is_simulation_mode=is_sim_mode,
        env_label=get_app_env(),
        admin_unlocked=bool(admin_token),
    )

    if is_sim_mode:
        st.warning(
            "**Simulation Mode Active** — Simulated dirty-feed records (`data_origin='SIMULATED'`) "
            "are included in live totals. Reset via **05 Dirty Data Simulator** to restore baseline seed data."
        )

    if page_label == "Overview":
        render_kpi_section(config.db_path)
        render_charts_and_top_fixes(config.db_path, tokens)
    elif page_label == "Reconciliation":
        render_kpi_section(config.db_path)
        render_exception_explorer(config.db_path)
    elif page_label == "Financial Analysis":
        render_kpi_section(config.db_path)
        render_charts_and_top_fixes(config.db_path, tokens)
    elif page_label == "Exception Diagnosis":
        render_diagnosis_and_emails(config.db_path)
    elif page_label == "Dirty Data Simulator":
        render_dirty_data_simulator(config, admin_token)
    elif page_label == "Quarantine":
        render_quarantine_management(config, admin_token)
    elif page_label == "Audit & Health":
        render_audit_and_health(config)


if __name__ == "__main__":
    main()
