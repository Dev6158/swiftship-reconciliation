"""Tests for editorial dark/light theme tokens, Plotly theming, and Streamlit smoke render."""

from __future__ import annotations

from pathlib import Path

import plotly.express as px
from streamlit.testing.v1 import AppTest

from ui.theme import (
    DARK_THEME,
    LIGHT_THEME,
    apply_plotly_theme,
    build_theme_css,
    get_theme_tokens,
)


def test_theme_tokens_and_css_for_dark_and_light() -> None:
    assert get_theme_tokens("dark") == DARK_THEME
    assert get_theme_tokens("light") == LIGHT_THEME

    dark_css = build_theme_css(DARK_THEME)
    light_css = build_theme_css(LIGHT_THEME)
    assert DARK_THEME.background in dark_css
    assert DARK_THEME.accent in dark_css
    assert LIGHT_THEME.background in light_css
    assert "Barlow Condensed" in dark_css
    assert "JetBrains Mono" in dark_css
    assert "tabular-nums" in dark_css
    assert "color-scheme: dark" in dark_css
    assert "color-scheme: light" in light_css


def test_plotly_theme_updates_chart_surfaces() -> None:
    fig = px.bar(x=["A", "B"], y=[100, 200])
    apply_plotly_theme(fig, DARK_THEME)
    assert fig.layout.paper_bgcolor == DARK_THEME.background
    assert fig.layout.plot_bgcolor == DARK_THEME.background
    assert fig.layout.font.color == DARK_THEME.text_primary

    apply_plotly_theme(fig, LIGHT_THEME)
    assert fig.layout.paper_bgcolor == LIGHT_THEME.background
    assert fig.layout.plot_bgcolor == LIGHT_THEME.background


def test_streamlit_app_renders_both_themes_and_all_pages() -> None:
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=20).run()
    assert not at.exception, f"Default dark editorial render exception: {at.exception}"
    assert at.session_state["ui_theme_mode"] == "dark"

    # Toggle to warm bone light mode and verify rerun
    light_toggle = at.toggle(key="theme_toggle_switch")
    light_toggle.set_value(True).run()
    assert not at.exception, f"Light theme render exception: {at.exception}"
    assert at.session_state["ui_theme_mode"] == "light"

    # Render every single navigation section
    nav = at.sidebar.radio[0]
    for page in (
        "02  Reconciliation",
        "03  Financial Analysis",
        "04  Exception Diagnosis",
        "05  Dirty Data Simulator",
        "06  Quarantine",
        "07  Audit & Health",
    ):
        nav.set_value(page).run()
        assert not at.exception, f"Exception on page '{page}': {at.exception}"
