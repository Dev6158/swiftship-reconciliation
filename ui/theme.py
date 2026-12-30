"""Eye-friendly editorial telemetry design system for SwiftShip Recon.

Soothing muted olive-charcoal dark canvas paired with restrained sage-lime
accents, warm cream typography (never harsh pure white), and explicit paired
foreground/background colors on every input, popover, dropdown, and table.
"""

from __future__ import annotations

from dataclasses import dataclass

import plotly.graph_objects as go
import streamlit as st


THEME_STATE_KEY = "ui_theme_mode"


@dataclass(frozen=True)
class ThemeTokens:
    name: str
    background: str
    surface: str
    elevated_surface: str
    sidebar_bg: str
    input_bg: str
    text_primary: str
    text_secondary: str
    text_muted: str
    border: str
    border_strong: str
    accent: str
    accent_hover: str
    accent_ink: str
    accent_soft: str
    success: str
    warning: str
    danger: str
    grid_color: str
    chart_palette: tuple[str, ...]


# Soothing deep olive-charcoal dark palette (default)
DARK_THEME = ThemeTokens(
    name="dark",
    background="#131511",
    surface="#1A1D17",
    elevated_surface="#23271F",
    sidebar_bg="#10120E",
    input_bg="#1F231C",
    text_primary="#E6E3DA",
    text_secondary="#ADB1A3",
    text_muted="#7E8475",
    border="#2C3126",
    border_strong="#3C4335",
    accent="#BDD862",
    accent_hover="#CBE378",
    accent_ink="#141612",
    accent_soft="rgba(189, 216, 98, 0.14)",
    success="#A9CE5F",
    warning="#D9A84E",
    danger="#D96B6B",
    grid_color="#252920",
    chart_palette=("#BDD862", "#C9C6BA", "#8FA84E", "#6F7765", "#A6BC62", "#555C4D"),
)

# Soothing warm bone editorial light mode
LIGHT_THEME = ThemeTokens(
    name="light",
    background="#EFECE4",
    surface="#F6F3EC",
    elevated_surface="#E6E2D8",
    sidebar_bg="#E8E4DA",
    input_bg="#FAF8F3",
    text_primary="#1D201A",
    text_secondary="#4B5044",
    text_muted="#6E7466",
    border="#D4CFC2",
    border_strong="#BCB6A7",
    accent="#4E621C",
    accent_hover="#3E4E15",
    accent_ink="#F6F3EC",
    accent_soft="rgba(189, 216, 98, 0.28)",
    success="#3E5C1B",
    warning="#99640E",
    danger="#A13838",
    grid_color="#DFDBD0",
    chart_palette=("#3C4A22", "#7A9432", "#5F6655", "#9AB056", "#818778", "#2B3123"),
)


def get_theme_tokens(mode: str) -> ThemeTokens:
    """Return ``ThemeTokens`` for ``'dark'`` (default) or ``'light'`` mode."""
    return LIGHT_THEME if str(mode).lower() == "light" else DARK_THEME


def get_active_theme() -> ThemeTokens:
    """Read active theme from Streamlit session state (defaults to dark)."""
    mode = st.session_state.get(THEME_STATE_KEY, "dark")
    return get_theme_tokens(str(mode))


def set_active_theme(mode: str) -> None:
    """Persist theme choice in Streamlit session state."""
    st.session_state[THEME_STATE_KEY] = "light" if str(mode).lower() == "light" else "dark"


def build_theme_css(t: ThemeTokens) -> str:
    """Generate soothing, high-contrast CSS with paired input/popover colors."""
    is_dark = t.name == "dark"
    color_scheme = "dark" if is_dark else "light"
    # Keep badge highlight calm and readable in both themes.
    badge_bg = "#BDD862" if is_dark else "#D8E6A3"
    badge_ink = "#141612"
    table_filter = "invert(0.92) hue-rotate(180deg) brightness(0.95) contrast(0.92)" if not is_dark else "none"

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

:root {{
    color-scheme: {color_scheme};
    --ed-bg: {t.background};
    --ed-surface: {t.surface};
    --ed-elevated: {t.elevated_surface};
    --ed-sidebar: {t.sidebar_bg};
    --ed-input: {t.input_bg};
    --ed-text: {t.text_primary};
    --ed-text-2: {t.text_secondary};
    --ed-muted: {t.text_muted};
    --ed-border: {t.border};
    --ed-border-strong: {t.border_strong};
    --ed-accent: {t.accent};
    --ed-accent-hover: {t.accent_hover};
    --ed-accent-ink: {t.accent_ink};
    --ed-accent-soft: {t.accent_soft};
    --ed-volt: {badge_bg};
    --ed-volt-ink: {badge_ink};
    --ed-warning: {t.warning};
    --ed-danger: {t.danger};
    --ed-font-display: 'Barlow Condensed', 'Impact', -apple-system, sans-serif;
    --ed-font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --ed-font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}}

/* Global canvas */
.stApp, [data-testid="stAppViewContainer"] {{
    background-color: var(--ed-bg) !important;
    color: var(--ed-text) !important;
    font-family: var(--ed-font-sans) !important;
}}

[data-testid="stHeader"] {{
    background-color: var(--ed-bg) !important;
    border-bottom: 1px solid var(--ed-border) !important;
}}

.block-container {{
    max-width: 1440px !important;
    padding-top: 1.15rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 2.25rem !important;
    padding-right: 2.25rem !important;
}}

html, body, p, li, label, span, div {{
    font-family: var(--ed-font-sans);
}}

h1, h2, h3, h4 {{
    color: var(--ed-text) !important;
    font-family: var(--ed-font-display) !important;
    text-transform: uppercase;
    letter-spacing: 0.01em;
}}

p, .stCaption, [data-testid="stCaptionContainer"] p {{
    color: var(--ed-text-2) !important;
}}

code, pre, [data-testid="stCode"] {{
    font-family: var(--ed-font-mono) !important;
    background-color: var(--ed-elevated) !important;
    color: var(--ed-text) !important;
    border-radius: 2px !important;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: var(--ed-sidebar) !important;
    border-right: 1px solid var(--ed-border) !important;
}}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] div {{
    color: var(--ed-text);
}}

.ed-side-brand {{
    font-family: var(--ed-font-display);
    font-size: 1.75rem;
    font-weight: 800;
    line-height: 0.95;
    text-transform: uppercase;
    letter-spacing: 0.01em;
    color: var(--ed-text);
    margin: 0.25rem 0 0.2rem 0;
}}

.ed-side-sub {{
    font-family: var(--ed-font-mono);
    font-size: 0.68rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--ed-accent);
    margin: 0 0 1.25rem 0;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {{
    gap: 0.1rem !important;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label {{
    border-left: 2px solid transparent;
    border-bottom: 1px solid var(--ed-border);
    border-radius: 0 !important;
    padding: 0.6rem 0.6rem !important;
    margin: 0 !important;
    transition: border-color 140ms ease, background-color 140ms ease, padding-left 140ms ease;
    cursor: pointer;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
    background-color: var(--ed-elevated);
    padding-left: 0.85rem !important;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {{
    border-left: 3px solid var(--ed-accent);
    background-color: var(--ed-accent-soft);
    padding-left: 0.85rem !important;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {{
    color: var(--ed-accent) !important;
    font-weight: 700 !important;
}}

[data-testid="stSidebar"] [data-testid="stRadio"] label p {{
    font-family: var(--ed-font-mono) !important;
    font-size: 0.78rem !important;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}}

/* Editorial hero masthead */
.ed-hero {{
    border-top: 2px solid var(--ed-accent);
    border-bottom: 1px solid var(--ed-border-strong);
    padding: 1.35rem 0 1.55rem 0;
    margin-bottom: 1.25rem;
}}

.ed-hero-meta {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 0.75rem;
    font-family: var(--ed-font-mono);
    font-size: 0.71rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--ed-muted);
    margin-bottom: 0.65rem;
}}

.ed-hero-title {{
    font-family: var(--ed-font-display);
    font-size: clamp(2.6rem, 5.6vw, 4.7rem);
    font-weight: 800;
    line-height: 0.92;
    letter-spacing: -0.01em;
    text-transform: uppercase;
    color: var(--ed-text);
    margin: 0;
}}

.ed-hero-accent {{
    color: var(--ed-accent);
}}

.ed-hero-foot {{
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 1rem;
    margin-top: 1.05rem;
}}

.ed-hero-copy {{
    max-width: 60ch;
    font-size: 0.92rem;
    line-height: 1.52;
    color: var(--ed-text-2);
    margin: 0;
}}

.ed-tag-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
}}

.ed-tag {{
    font-family: var(--ed-font-mono);
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    padding: 0.28rem 0.58rem;
    border: 1px solid var(--ed-border-strong);
    color: var(--ed-text-2);
    background: var(--ed-surface);
    white-space: nowrap;
}}

.ed-tag-volt {{
    background: var(--ed-volt);
    border-color: var(--ed-volt);
    color: var(--ed-volt-ink);
}}

.ed-tag-warn {{
    border-color: var(--ed-warning);
    color: var(--ed-warning);
}}

/* Open-grid telemetry KPI strip */
.ed-stat-grid {{
    display: grid;
    grid-template-columns: 1.55fr 1fr 1fr 1fr;
    border-bottom: 1px solid var(--ed-border-strong);
    margin-bottom: 0.9rem;
}}

.ed-stat-cell {{
    padding: 1.05rem 1.25rem 1.15rem 0;
    border-right: 1px solid var(--ed-border);
}}

.ed-stat-cell:not(:first-child) {{
    padding-left: 1.25rem;
}}

.ed-stat-cell:last-child {{
    border-right: none;
    padding-right: 0;
}}

.ed-stat-idx {{
    font-family: var(--ed-font-mono);
    font-size: 0.68rem;
    letter-spacing: 0.13em;
    text-transform: uppercase;
    color: var(--ed-muted);
    margin: 0 0 0.4rem 0;
}}

.ed-stat-num {{
    font-family: var(--ed-font-display);
    font-size: clamp(2.05rem, 3.4vw, 3.2rem);
    font-weight: 800;
    line-height: 0.96;
    font-variant-numeric: tabular-nums;
    color: var(--ed-text);
    margin: 0;
}}

.ed-stat-num-volt {{ color: var(--ed-accent); }}
.ed-stat-num-danger {{ color: var(--ed-danger); }}
.ed-stat-num-warn {{ color: var(--ed-warning); }}

.ed-stat-meta {{
    font-family: var(--ed-font-mono);
    font-size: 0.72rem;
    color: var(--ed-text-2);
    margin: 0.5rem 0 0 0;
}}

/* Secondary disjoint bucket ticker */
.ed-bucket-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    border-bottom: 1px solid var(--ed-border);
    padding: 0.65rem 0 0.85rem 0;
    margin-bottom: 0.75rem;
    gap: 1rem;
}}

.ed-bucket-label {{
    font-family: var(--ed-font-mono);
    font-size: 0.66rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--ed-muted);
    margin: 0 0 0.2rem 0;
}}

.ed-bucket-val {{
    font-family: var(--ed-font-mono);
    font-size: 1.04rem;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: var(--ed-text);
    margin: 0;
}}

/* Section headers */
.ed-section {{
    margin: 2rem 0 0.9rem 0;
    padding-bottom: 0.55rem;
    border-bottom: 1px solid var(--ed-border-strong);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.6rem;
}}

.ed-section-left {{
    display: flex;
    align-items: baseline;
    gap: 0.7rem;
}}

.ed-section-idx {{
    font-family: var(--ed-font-mono);
    font-size: 0.74rem;
    font-weight: 700;
    color: var(--ed-accent);
    letter-spacing: 0.12em;
}}

.ed-section-title {{
    font-family: var(--ed-font-display);
    font-size: 1.7rem;
    font-weight: 800;
    text-transform: uppercase;
    line-height: 1;
    color: var(--ed-text);
    margin: 0;
}}

.ed-section-note {{
    font-family: var(--ed-font-mono);
    font-size: 0.71rem;
    color: var(--ed-muted);
    margin: 0;
}}

/* Editorial numbered fix rows */
.ed-fix-item {{
    border-top: 1px solid var(--ed-border);
    padding: 1rem 0 1.2rem 0;
    height: 100%;
    transition: border-color 140ms ease;
}}

.ed-fix-item:hover {{
    border-top-color: var(--ed-accent);
}}

.ed-fix-idx {{
    font-family: var(--ed-font-mono);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.13em;
    color: var(--ed-accent);
    text-transform: uppercase;
    margin-bottom: 0.45rem;
}}

.ed-fix-value {{
    font-family: var(--ed-font-display);
    font-size: 2.2rem;
    font-weight: 800;
    line-height: 0.96;
    font-variant-numeric: tabular-nums;
    color: var(--ed-text);
    margin: 0 0 0.5rem 0;
}}

.ed-fix-title {{
    font-size: 0.94rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.02em;
    color: var(--ed-text);
    margin: 0 0 0.4rem 0;
}}

.ed-fix-desc {{
    font-size: 0.84rem;
    line-height: 1.5;
    color: var(--ed-text-2);
    margin: 0;
}}

/* Paired high-readability inputs, textareas, selects, multiselect tags, popovers */
[data-testid="stForm"] {{
    background: var(--ed-surface) !important;
    border: 1px solid var(--ed-border-strong) !important;
    border-radius: 0 !important;
    padding: 1.1rem 1.2rem !important;
}}

.stTextInput input,
.stTextArea textarea,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {{
    background-color: #EDE6D6 !important;
    color: #3B2618 !important;
    -webkit-text-fill-color: #3B2618 !important;
    caret-color: #3B2618 !important;
    border: 1px solid var(--ed-border-strong) !important;
    border-radius: 0 !important;
    font-family: var(--ed-font-mono) !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
}}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {{
    color: #6B513E !important;
    -webkit-text-fill-color: #6B513E !important;
    opacity: 1 !important;
}}

.stSelectbox [data-baseweb="select"] > div,
.stMultiSelect [data-baseweb="select"] > div,
[data-baseweb="base-input"] {{
    background-color: #EDE6D6 !important;
    color: #3B2618 !important;
    border-color: var(--ed-border-strong) !important;
    border-radius: 0 !important;
}}

[data-baseweb="select"] span,
[data-baseweb="select"] input,
[data-baseweb="select"] div {{
    color: #3B2618 !important;
}}

[data-baseweb="select"] svg {{
    fill: #3B2618 !important;
    color: #3B2618 !important;
}}

/* Multiselect chips — warm sand tint with deep espresso-brown text */
[data-baseweb="tag"] {{
    background-color: #DFD5BF !important;
    color: #3B2618 !important;
    border: 1px solid #B8A78A !important;
    border-radius: 2px !important;
}}

[data-baseweb="tag"] span,
[data-baseweb="tag"] svg {{
    color: #3B2618 !important;
    fill: #3B2618 !important;
}}

/* Dropdown popovers & option lists */
[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="menu"],
[role="listbox"] {{
    background-color: #EDE6D6 !important;
    color: #3B2618 !important;
    border: 1px solid #B8A78A !important;
    border-radius: 0 !important;
}}

[role="option"] {{
    background-color: #EDE6D6 !important;
    color: #3B2618 !important;
    font-family: var(--ed-font-mono) !important;
    font-size: 0.82rem !important;
}}

[role="option"]:hover,
[role="option"][aria-selected="true"] {{
    background-color: #D8E2B0 !important;
    color: #24170E !important;
}}

.stTextInput input:focus,
.stTextArea textarea:focus {{
    border-color: var(--ed-accent) !important;
    box-shadow: 0 0 0 1px var(--ed-accent) !important;
}}

/* Buttons — force high-contrast dark text on EVERY descendant node */
.stButton > button,
.stFormSubmitButton > button,
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-secondaryFormSubmit"],
[data-testid="stBaseButton-primaryFormSubmit"] {{
    border-radius: 0 !important;
    border: 1px solid var(--ed-accent) !important;
    background-color: var(--ed-accent) !important;
    color: var(--ed-accent-ink) !important;
    font-family: var(--ed-font-mono) !important;
    font-weight: 700 !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    padding: 0.5rem 1rem !important;
}}

.stButton > button *,
.stFormSubmitButton > button *,
[data-testid="stBaseButton-secondary"] *,
[data-testid="stBaseButton-primary"] *,
[data-testid="stBaseButton-secondaryFormSubmit"] *,
[data-testid="stBaseButton-primaryFormSubmit"] * {{
    color: var(--ed-accent-ink) !important;
    fill: var(--ed-accent-ink) !important;
}}

.stButton > button:hover,
.stFormSubmitButton > button:hover,
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
    background-color: var(--ed-accent-hover) !important;
    border-color: var(--ed-accent-hover) !important;
}}

.stButton > button:disabled,
.stFormSubmitButton > button:disabled,
[data-testid="stBaseButton-secondary"]:disabled,
[data-testid="stBaseButton-primary"]:disabled,
[data-testid="stBaseButton-secondaryFormSubmit"]:disabled,
[data-testid="stBaseButton-primaryFormSubmit"]:disabled {{
    background-color: #2B3026 !important;
    border-color: #464D3E !important;
    color: #C7C3B8 !important;
    opacity: 1 !important;
    cursor: not-allowed !important;
}}

.stButton > button:disabled *,
.stFormSubmitButton > button:disabled *,
[data-testid="stBaseButton-secondary"]:disabled *,
[data-testid="stBaseButton-primary"]:disabled *,
[data-testid="stBaseButton-secondaryFormSubmit"]:disabled *,
[data-testid="stBaseButton-primaryFormSubmit"]:disabled * {{
    color: #C7C3B8 !important;
    fill: #C7C3B8 !important;
}}

/* Expanders & JSON viewers */
[data-testid="stExpander"] {{
    background: var(--ed-surface) !important;
    border: 1px solid var(--ed-border) !important;
    border-radius: 0 !important;
}}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {{
    color: var(--ed-text) !important;
    font-family: var(--ed-font-mono) !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
}}

[data-testid="stJson"] {{
    border: 1px solid var(--ed-border-strong) !important;
    border-radius: 0 !important;
    background: var(--ed-surface) !important;
    color: var(--ed-text) !important;
}}

/* Dataframe container — natively dark via .streamlit/config.toml; softly inverted in light mode */
[data-testid="stDataFrame"] {{
    border: 1px solid var(--ed-border-strong) !important;
    border-radius: 0 !important;
    background: var(--ed-surface) !important;
    overflow: hidden;
}}

[data-testid="stDataFrame"] > div {{
    filter: {table_filter};
}}

/* Alerts & callouts — paired soft dark backgrounds with readable text */
[data-testid="stAlert"] {{
    border-radius: 0 !important;
    border: 1px solid var(--ed-border-strong) !important;
    border-left: 3px solid var(--ed-accent) !important;
    background: var(--ed-surface) !important;
    color: var(--ed-text) !important;
}}

[data-testid="stAlert"] p,
[data-testid="stAlert"] li,
[data-testid="stAlert"] span {{
    color: var(--ed-text) !important;
}}

[data-testid="stToggle"] label p {{
    font-family: var(--ed-font-mono) !important;
    font-size: 0.72rem !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    color: var(--ed-text-2) !important;
}}

/* Responsive breakpoints */
@media (max-width: 1024px) {{
    .ed-stat-grid {{
        grid-template-columns: repeat(2, 1fr);
    }}
    .ed-stat-cell {{
        border-bottom: 1px solid var(--ed-border);
        padding: 0.9rem 0.9rem 1rem 0 !important;
    }}
    .ed-bucket-row {{
        grid-template-columns: repeat(2, 1fr);
    }}
}}

@media (max-width: 640px) {{
    .block-container {{
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }}
    .ed-stat-grid, .ed-bucket-row {{
        grid-template-columns: 1fr;
    }}
    .ed-stat-cell {{
        border-right: none;
        padding-left: 0 !important;
    }}
}}
</style>
"""


def apply_plotly_theme(fig: go.Figure, t: ThemeTokens) -> go.Figure:
    """Apply soothing editorial telemetry styling to Plotly figures."""
    fig.update_layout(
        paper_bgcolor=t.background,
        plot_bgcolor=t.background,
        font=dict(
            family="JetBrains Mono, ui-monospace, monospace",
            color=t.text_primary,
            size=11,
        ),
        margin=dict(l=8, r=8, t=28, b=8),
        showlegend=False,
        xaxis=dict(
            gridcolor="rgba(0,0,0,0)",
            linecolor=t.border_strong,
            linewidth=1,
            tickfont=dict(color=t.text_secondary, size=10),
            title_font=dict(color=t.text_muted, size=10),
            zeroline=False,
        ),
        yaxis=dict(
            gridcolor=t.grid_color,
            griddash="dot",
            linecolor="rgba(0,0,0,0)",
            tickfont=dict(color=t.text_secondary, size=10),
            title_font=dict(color=t.text_muted, size=10),
            zeroline=False,
            tickprefix="$",
            separatethousands=True,
        ),
        hoverlabel=dict(
            bgcolor=t.elevated_surface,
            bordercolor=t.accent,
            font=dict(color=t.text_primary, family="JetBrains Mono, monospace", size=11),
        ),
        bargap=0.34,
    )
    fig.update_traces(
        textposition="outside",
        textfont=dict(
            family="JetBrains Mono, monospace",
            size=11,
            color=t.text_primary,
        ),
        marker=dict(line=dict(width=0)),
        cliponaxis=False,
    )
    return fig
