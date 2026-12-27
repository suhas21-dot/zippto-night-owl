from __future__ import annotations

from datetime import date
from html import escape
import logging
import time
from typing import Any

import pandas as pd
import streamlit as st

from .data_loader import load_all_period_order_fact


logger = logging.getLogger("zippto.performance")


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
            --navy: #0A1118;
            --panel: #151F2A;
            --panel2: #101923;
            --border: #2A3A46;
            --accent: #58C8A5;
            --teal: #83CDAA;
            --purple: #9695C9;
            --amber: #D9B16D;
            --coral: #E8877D;
            --text: #EDF2F3;
            --muted: #A3B1BA;
        }
        .stApp {
            background:
                radial-gradient(
                    ellipse at 82% 0%,
                    rgba(88, 200, 165, 0.09) 0%,
                    transparent 43%
                ),
                radial-gradient(
                    ellipse at 10% 100%,
                    rgba(217, 177, 109, 0.035) 0%,
                    transparent 38%
                ),
                linear-gradient(180deg, #0A1118 0%, #0C151E 100%);
            font-family: "Aptos", "Segoe UI", sans-serif;
        }
        [data-testid="stHeader"] {
            background: rgba(10, 17, 24, 0.72);
        }
        .main .block-container {
            max-width: 1520px;
            padding: 1.6rem 1.65rem 3rem;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0C1620, #0A131C);
            border-right: 1px solid rgba(133, 159, 174, 0.18);
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: var(--text);
        }
        h1, h2, h3 {
            color: var(--text);
            letter-spacing: -0.02em;
        }
        h1 {
            font-size: clamp(2rem, 2.7vw, 2.65rem);
            line-height: 1.1;
            margin: 0.35rem 0 0.45rem;
        }
        h2 {
            font-size: clamp(1.25rem, 1.55vw, 1.55rem);
            line-height: 1.3;
        }
        p, label {
            color: #C5D1DC;
        }
        [data-testid="stMetric"] {
            background: linear-gradient(145deg, #182630, #141F29);
            border: 1px solid rgba(133, 159, 174, 0.2);
            border-top: 2px solid rgba(88, 200, 165, 0.72);
            border-radius: 13px;
            padding: 15px 16px;
            min-width: 0;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.12);
        }
        [data-testid="stMetricLabel"] {
            color: var(--muted);
            font-size: 0.76rem;
            font-weight: 650;
            letter-spacing: 0.035em;
        }
        [data-testid="stMetricValue"] {
            color: #F4F8FB;
            font-size: clamp(1.05rem, 1.45vw, 1.55rem);
            font-weight: 720;
            line-height: 1.15;
            overflow-wrap: anywhere;
        }
        [data-testid="stDataFrame"] {
            border: 1px solid rgba(133, 159, 174, 0.2);
            border-radius: 13px;
            overflow: hidden;
        }
        [data-testid="stPlotlyChart"] {
            border: 1px solid rgba(133, 159, 174, 0.2);
            border-radius: 13px;
            padding: 6px;
            background: rgba(20, 30, 40, 0.94);
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.12);
        }
        [data-testid="stSidebarNavLink"] {
            border-radius: 9px;
            margin: 3px 0;
            color: #B8C5CC;
            font-weight: 600;
        }
        [data-testid="stSidebarNavLink"][aria-current="page"] {
            background: linear-gradient(100deg, #16352F, #182A2D);
            border-left: 3px solid var(--accent);
            color: #F2F6F4;
        }
        .zippto-card {
            background: linear-gradient(145deg, #17242E, #131E28);
            border: 1px solid rgba(133, 159, 174, 0.2);
            border-radius: 14px;
            padding: 19px 21px;
            margin: 8px 0 16px;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.12);
        }
        .zippto-card h2, .zippto-card h3 {
            margin-top: 0;
        }
        .zippto-hero {
            background:
                linear-gradient(
                    112deg,
                    rgba(26, 47, 48, 0.98),
                    rgba(20, 31, 41, 0.98) 72%
                );
            border: 1px solid rgba(88, 200, 165, 0.3);
            border-left: 4px solid var(--accent);
            padding: 21px 24px;
        }
        .zippto-hero h2 {
            font-size: clamp(1.2rem, 1.7vw, 1.65rem);
            line-height: 1.28;
            margin: 0.45rem 0 0.55rem;
        }
        .zippto-hero p {
            color: #C6D4DE;
            line-height: 1.55;
            margin-bottom: 0.15rem;
            max-width: 82ch;
        }
        .zippto-page-header {
            margin: 1.05rem 0 1.15rem;
            padding-bottom: 0.95rem;
        }
        .zippto-page-subtitle {
            color: var(--muted);
            font-size: 0.98rem;
            line-height: 1.5;
            margin: 0;
            max-width: 76ch;
        }
        .zippto-section-header {
            margin: 1.45rem 0 0.7rem;
        }
        .zippto-section-title {
            margin: 0 0 0.25rem;
            font-size: clamp(1.22rem, 1.5vw, 1.5rem);
        }
        .zippto-section-subtitle {
            color: var(--muted);
            font-size: 0.9rem;
            line-height: 1.45;
            margin: 0;
            max-width: 90ch;
        }
        .zippto-kicker {
            color: #78D5B5;
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            font-weight: 750;
        }
        .zippto-positive {
            color: var(--teal);
        }
        .zippto-negative {
            color: var(--coral);
        }
        .zippto-warning {
            color: var(--amber);
        }
        .zippto-logo-mark {
            align-items: center;
            background: linear-gradient(135deg, #58C8A5, #D9B16D);
            border: 1px solid rgba(237, 242, 243, 0.24);
            border-radius: 11px;
            color: #101923;
            display: flex;
            flex: 0 0 40px;
            font-size: 0.86rem;
            font-weight: 850;
            height: 40px;
            justify-content: center;
            letter-spacing: 0.04em;
        }
        .zippto-masthead {
            align-items: center;
            background: linear-gradient(110deg, #17232D, #121D27);
            border: 1px solid rgba(133, 159, 174, 0.2);
            border-radius: 15px;
            border-top: 2px solid rgba(88, 200, 165, 0.8);
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.16);
            display: flex;
            flex-wrap: wrap;
            gap: 14px 22px;
            justify-content: space-between;
            margin: 0 0 1.25rem;
            padding: 14px 18px;
        }
        .zippto-masthead-identity {
            align-items: center;
            display: flex;
            gap: 12px;
        }
        .zippto-masthead-title {
            color: #EFF4F2;
            font-size: 1.02rem;
            font-weight: 780;
            letter-spacing: 0.085em;
        }
        .zippto-masthead-subtitle {
            color: #A5B4BB;
            font-size: 0.78rem;
            margin-top: 2px;
        }
        .zippto-masthead-pills,
        .zippto-scope-pills {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
        }
        .zippto-meta-pill {
            background: rgba(11, 18, 25, 0.52);
            border: 1px solid rgba(133, 159, 174, 0.24);
            border-radius: 999px;
            color: #CBD5D9;
            font-size: 0.68rem;
            font-weight: 650;
            letter-spacing: 0.045em;
            padding: 6px 10px;
            white-space: nowrap;
        }
        .zippto-meta-pill.accent {
            border-color: rgba(88, 200, 165, 0.4);
            color: #85D9B8;
        }
        .zippto-sidebar-heading {
            color: #DCE5E7;
            font-size: 0.78rem;
            font-weight: 750;
            letter-spacing: 0.09em;
            margin: 0.45rem 0 0.7rem;
            text-transform: uppercase;
        }
        .zippto-scope-strip {
            align-items: center;
            background: rgba(21, 31, 42, 0.78);
            border: 1px solid rgba(133, 159, 174, 0.18);
            border-radius: 11px;
            display: flex;
            flex-wrap: wrap;
            gap: 9px;
            margin: 0 0 1.15rem;
            padding: 9px 12px;
        }
        .zippto-scope-label {
            color: #8FA0A8;
            font-size: 0.64rem;
            font-weight: 750;
            letter-spacing: 0.12em;
            margin-right: 2px;
            text-transform: uppercase;
        }
        .zippto-audit-banner {
            align-items: center;
            background: linear-gradient(105deg, #17242D, #151E2A);
            border: 1px solid rgba(133, 159, 174, 0.22);
            border-left: 3px solid var(--accent);
            border-radius: 12px;
            display: flex;
            flex-wrap: wrap;
            gap: 12px 20px;
            justify-content: space-between;
            margin: 0.6rem 0 1rem;
            padding: 14px 17px;
        }
        .zippto-audit-banner p {
            color: #AFBDC3;
            font-size: 0.86rem;
            line-height: 1.5;
            margin: 0.3rem 0 0;
            max-width: 88ch;
        }
        .zippto-status-pill {
            background: rgba(88, 200, 165, 0.1);
            border: 1px solid rgba(88, 200, 165, 0.4);
            border-radius: 999px;
            color: #83D6B3;
            font-size: 0.72rem;
            font-weight: 750;
            letter-spacing: 0.035em;
            padding: 7px 11px;
            white-space: nowrap;
        }
        .zippto-status-pill.fail {
            background: rgba(232, 135, 125, 0.1);
            border-color: rgba(232, 135, 125, 0.42);
            color: #F0A39A;
        }
        .zippto-answer-card {
            background: linear-gradient(110deg, rgba(28, 48, 54, 0.85), rgba(22, 34, 44, 0.9));
            border: 1px solid rgba(88, 200, 165, 0.24);
            border-radius: 10px;
            margin: 0.35rem 0 0.9rem;
            padding: 12px 14px;
        }
        .zippto-answer-label {
            color: #7DD4B2;
            font-size: 0.64rem;
            font-weight: 750;
            letter-spacing: 0.13em;
            text-transform: uppercase;
        }
        .zippto-answer-value {
            color: #F0F4F4;
            font-size: 1rem;
            font-weight: 680;
            line-height: 1.5;
            margin-top: 5px;
        }
        div[data-testid="stExpander"] {
            background: rgba(18, 28, 38, 0.56);
            border: 1px solid rgba(133, 159, 174, 0.2);
            border-radius: 11px;
            margin: 7px 0;
        }
        div[data-testid="stExpander"] summary {
            color: #E5ECEE;
            font-weight: 650;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stDateInput"] input {
            background: #121E28;
            border-color: rgba(133, 159, 174, 0.3);
            border-radius: 9px;
        }
        [data-testid="stButton"] button {
            border-radius: 9px;
            font-weight: 650;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] button {
            background: linear-gradient(105deg, #17392F, #26342D);
            border: 1px solid rgba(88, 200, 165, 0.38);
            color: #DBEEE5;
        }
        hr {
            border-color: rgba(133, 159, 174, 0.18);
        }
        @media (max-width: 760px) {
            .main .block-container {
                padding: 1.4rem 1rem 2rem;
            }
            .zippto-card {
                padding: 16px;
            }
            .zippto-masthead {
                padding: 13px;
            }
            [data-testid="stMetric"] {
                padding: 12px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def set_page(title: str, subtitle: str) -> None:
    st.set_page_config(
        page_title=f"Zippto Night Owl — {title}",
        page_icon="🦉",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.session_state["_zippto_page_name"] = title
    st.session_state["_zippto_page_render_started"] = time.perf_counter()
    apply_theme()
    st.markdown(
        f"""
        <div class="zippto-masthead">
            <div class="zippto-masthead-identity">
                <div class="zippto-logo-mark">ZN</div>
                <div>
                    <div class="zippto-masthead-title">ZIPPTO NIGHT OWL</div>
                    <div class="zippto-masthead-subtitle">
                        Midnight Delivery Intelligence · Executive Analytics
                    </div>
                </div>
            </div>
            <div class="zippto-masthead-pills">
                <span class="zippto-meta-pill accent">INDIA · IST</span>
                <span class="zippto-meta-pill">NIGHT WINDOW · 00:00–04:00</span>
                <span class="zippto-meta-pill">VALIDATED ANALYSIS</span>
            </div>
        </div>
        <div class="zippto-page-header">
            <div class="zippto-kicker">ANALYTICS / {escape(title.upper())}</div>
            <h1>{escape(title)}</h1>
            <p class="zippto-page-subtitle">{escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def finish_page_render() -> None:
    started = st.session_state.get("_zippto_page_render_started")
    if started is None:
        return
    title = st.session_state.get("_zippto_page_name", "Unknown")
    elapsed = time.perf_counter() - started
    logger.info(
        "performance.page_render page=%s seconds=%.3f",
        title,
        elapsed,
    )
    if st.query_params.get("diagnostics") == "1":
        st.sidebar.caption(f"{title} render: {elapsed:.2f} s")


def audit_status_banner(
    label: str,
    detail: str,
    passed: int,
    total: int,
) -> None:
    is_pass = total > 0 and passed == total
    state_class = "zippto-status-pill" if is_pass else "zippto-status-pill fail"
    state_text = "PASS" if is_pass else "REVIEW"
    st.markdown(
        f"""
        <div class="zippto-audit-banner">
            <div>
                <div class="zippto-kicker">{escape(label)}</div>
                <p>{escape(detail)}</p>
            </div>
            <span class="{state_class}">
                {passed}/{total} CHECKS · {state_text}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _period_fact(data: Any, period: str) -> pd.DataFrame:
    return (
        load_all_period_order_fact()
        if period == "All 16 weeks"
        else data.order_fact
    )


def _reset_global_filters(start_date: date, end_date: date) -> None:
    st.session_state["analysis_period"] = "Post-launch"
    st.session_state["date_range"] = (start_date, end_date)
    st.session_state["_date_range_period"] = "Post-launch"
    st.session_state["city_filter"] = "All"
    st.session_state["hour_band_filter"] = "All"
    st.session_state["week_filter"] = "All"
    st.session_state["store_filter"] = "All"
    st.session_state["experiment_filter"] = "All"


def render_global_filters(
    data: Any,
    context_only: bool = False,
) -> dict[str, Any]:
    st.sidebar.markdown(
        '<div class="zippto-sidebar-heading">GLOBAL FILTERS · IST</div>',
        unsafe_allow_html=True,
    )

    period = st.sidebar.selectbox(
        "Analysis period",
        ["All 16 weeks", "Post-launch"],
        index=1,
        key="analysis_period",
    )
    fact = _period_fact(data, period)

    min_date = fact["order_date"].min().date()
    max_date = fact["order_date"].max().date()
    if st.session_state.get("_date_range_period") != period:
        st.session_state["date_range"] = (min_date, max_date)
        st.session_state["_date_range_period"] = period
    date_range = st.sidebar.date_input(
        "Date range",
        min_value=min_date,
        max_value=max_date,
        key="date_range",
    )
    if isinstance(date_range, tuple):
        selected_range = date_range
    else:
        selected_range = (date_range, date_range)

    city = st.sidebar.selectbox(
        "City",
        ["All"] + sorted(fact["city"].unique().tolist()),
        key="city_filter",
    )
    hour_band = st.sidebar.selectbox(
        "Time band",
        ["All", "Night", "Day"],
        key="hour_band_filter",
    )
    week_options = sorted(
        fact["week_label"].unique().tolist(),
        key=lambda label: int(label.split()[0][1:]),
    )
    week = st.sidebar.selectbox(
        "Week",
        ["All"] + week_options,
        key="week_filter",
    )
    store = st.sidebar.selectbox(
        "Store",
        ["All"] + sorted(data.store_dim["store_id"].unique().tolist()),
        key="store_filter",
    )
    experiment_group = st.sidebar.selectbox(
        "Experiment group",
        ["All", "control", "free_delivery"],
        key="experiment_filter",
    )

    st.sidebar.button(
        "Reset all filters",
        use_container_width=True,
        on_click=_reset_global_filters,
        args=(
            data.order_fact["order_date"].min().date(),
            data.order_fact["order_date"].max().date(),
        ),
    )

    filters = {
        "analysis_period": period,
        "date_range": selected_range,
        "city": city,
        "hour_band": hour_band,
        "week": week,
        "store": store,
        "experiment_group": experiment_group,
    }
    active_filter_caption(filters)
    render_scope_strip(filters, context_only)
    return filters


def render_scope_strip(
    filters: dict[str, Any],
    context_only: bool = False,
) -> None:
    start, end = filters["date_range"]
    values = [
        f"IST · {start.strftime('%d %b %Y')} – {end.strftime('%d %b %Y')}",
        str(filters["analysis_period"]),
    ]
    for key, label in (
        ("city", "City"),
        ("hour_band", "Band"),
        ("week", "Week"),
        ("store", "Store"),
        ("experiment_group", "Arm"),
    ):
        value = str(filters[key])
        if value != "All":
            values.append(f"{label} · {value}")
    pills = "".join(
        f'<span class="zippto-meta-pill">{escape(value)}</span>'
        for value in values
    )
    scope_label = "FILTER CONTEXT" if context_only else "SELECTED SCOPE"
    st.markdown(
        f"""
        <div class="zippto-scope-strip">
            <span class="zippto-scope-label">{scope_label}</span>
            <div class="zippto-scope-pills">{pills}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def active_filter_caption(filters: dict[str, Any]) -> None:
    start, end = filters["date_range"]
    st.sidebar.caption(
        f"Active: {filters['analysis_period']} · "
        f"{start} to {end} · "
        f"{filters['city']} · "
        f"{filters['hour_band']} · "
        f"{filters['week']} · "
        f"{filters['store']} · "
        f"{filters['experiment_group']}"
    )


def insight_card(title: str, body: str, tone: str = "cyan") -> None:
    border = {
        "cyan": "#58C8A5",
        "green": "#83CDAA",
        "amber": "#D9B16D",
        "red": "#E8877D",
        "purple": "#9695C9",
    }.get(tone, "#58C8A5")
    st.markdown(
        f"""
        <div class="zippto-card" style="border-left:4px solid {border};">
            <h3>{title}</h3>
            <p>{body}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="zippto-section-header">
            <h2 class="zippto-section-title">{title}</h2>
            <p class="zippto-section-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def plot_layout(title: str) -> dict:
    return {
        "title": {
            "text": title,
            "x": 0.025,
            "xanchor": "left",
            "font": {"size": 16, "color": "#F0F5F9"},
        },
        "paper_bgcolor": "#151F2A",
        "plot_bgcolor": "#101923",
        "font": {
            "color": "#DCE6ED",
            "family": "Aptos, Segoe UI, sans-serif",
            "size": 12,
        },
        "margin": {"l": 74, "r": 28, "t": 62, "b": 84},
        "legend": {
            "orientation": "h",
            "y": -0.2,
            "x": 0.025,
            "font": {"size": 11, "color": "#C2D0DB"},
        },
        "hoverlabel": {
            "bgcolor": "#101923",
            "bordercolor": "#58C8A5",
            "font": {"color": "#F0F5F9", "size": 12},
        },
        "xaxis": {
            "gridcolor": "rgba(142, 171, 191, 0.13)",
            "zerolinecolor": "rgba(142, 171, 191, 0.3)",
            "tickfont": {"color": "#AEBECC", "size": 11},
            "linecolor": "rgba(142, 171, 191, 0.22)",
            "automargin": True,
        },
        "yaxis": {
            "gridcolor": "rgba(142, 171, 191, 0.13)",
            "zerolinecolor": "rgba(142, 171, 191, 0.3)",
            "tickfont": {"color": "#AEBECC", "size": 11},
            "linecolor": "rgba(142, 171, 191, 0.22)",
            "automargin": True,
        },
    }
