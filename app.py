"""Thin Streamlit entrypoint for the SwiftShip Recon dashboard.

All business logic, ingestion, reconciliation, and financial calculations live
in ``src/``. This entrypoint only ensures the local SQLite database is built
and delegates rendering to ``ui/views.py``.
"""

from __future__ import annotations

import streamlit as st

from src.config import ReconciliationConfig
from src.pipeline import run_full_pipeline
from ui.views import (
    render_charts_and_top_fixes,
    render_diagnosis_and_emails,
    render_exception_explorer,
    render_kpi_header,
    render_quarantine_view,
)


def main() -> None:
    st.set_page_config(
        page_title="SwiftShip Recon",
        page_icon="📦",
        layout="wide",
    )
    st.title("SwiftShip Recon — Logistics Reconciliation & Financial Intelligence")

    config = ReconciliationConfig()
    if not config.db_path.exists():
        with st.spinner("Initializing deterministic dataset and SQLite database..."):
            run_full_pipeline(config, regenerate_data=True)

    render_kpi_header(config.db_path)
    st.divider()

    tab_overview, tab_explorer, tab_diagnosis, tab_quarantine = st.tabs(
        ["Overview & Top 3 Fixes", "Exception Explorer", "Diagnosis & Emails", "Quarantine"]
    )
    with tab_overview:
        render_charts_and_top_fixes(config.db_path)
    with tab_explorer:
        render_exception_explorer(config.db_path)
    with tab_diagnosis:
        render_diagnosis_and_emails(config.db_path)
    with tab_quarantine:
        render_quarantine_view(config.db_path)


if __name__ == "__main__":
    main()
