from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from .metrics import format_inr, format_inr_compact
from .ui import plot_layout


JADE = "#58C8A5"
TEAL = "#83CDAA"
PURPLE = "#9695C9"
AMBER = "#D9B16D"
CORAL = "#E8877D"
SLATE = "#9AAAB2"


def bar_chart(
    frame: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    color: str = JADE,
    text: str | None = None,
) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=frame[x],
            y=frame[y],
            marker_color=color,
            text=frame[text] if text else frame[y],
            texttemplate="%{text}",
            hovertemplate=f"{x}: %{{x}}<br>{y}: %{{y}}<extra></extra>",
        )
    )
    fig.update_layout(**plot_layout(title))
    return fig


def grouped_bar_chart(
    frame: pd.DataFrame,
    x: str,
    y_columns: list[str],
    title: str,
    colors: list[str] | None = None,
    currency: bool = False,
    series_labels: dict[str, str] | None = None,
    horizontal: bool = False,
) -> go.Figure:
    fig = go.Figure()
    colors = colors or [JADE, PURPLE, AMBER]
    series_labels = series_labels or {}
    currency_values = []
    for index, column in enumerate(y_columns):
        label = series_labels.get(column, column)
        values = pd.to_numeric(frame[column], errors="coerce")
        if currency:
            currency_values.extend(values.dropna().tolist())
            customdata = values.map(
                lambda value: format_inr(value) if pd.notna(value) else ""
            )
            hovertemplate = (
                f"{x}: %{{{'y' if horizontal else 'x'}}}<br>"
                f"{label}: %{{customdata}}<extra></extra>"
            )
        else:
            customdata = None
            hovertemplate = (
                f"{x}: %{{{'y' if horizontal else 'x'}}}<br>"
                f"{label}: %{{{'x' if horizontal else 'y'}}}<extra></extra>"
            )
        bar_options = {
            "x": values if horizontal else frame[x],
            "y": frame[x] if horizontal else values,
            "orientation": "h" if horizontal else "v",
            "name": label,
            "marker_color": colors[index % len(colors)],
            "customdata": customdata,
            "hovertemplate": hovertemplate,
        }
        fig.add_bar(**bar_options)
    fig.update_layout(
        **plot_layout(title),
        barmode="group",
        showlegend=len(y_columns) > 1,
    )
    if currency:
        _set_currency_axis(
            fig,
            currency_values,
            axis="x" if horizontal else "y",
        )
    fig.update_xaxes(automargin=True)
    if horizontal:
        fig.update_yaxes(
            categoryorder="array",
            categoryarray=frame[x].tolist(),
            autorange="reversed",
            automargin=True,
        )
        fig.update_layout(height=max(400, len(frame) * 36))
    return fig


def line_chart(
    frame: pd.DataFrame,
    x: str,
    y_columns: list[str],
    title: str,
    colors: list[str] | None = None,
    series_labels: dict[str, str] | None = None,
    currency: bool = False,
) -> go.Figure:
    fig = go.Figure()
    colors = colors or [JADE, PURPLE, AMBER]
    series_labels = series_labels or {}
    currency_values = []
    for index, column in enumerate(y_columns):
        values = pd.to_numeric(frame[column], errors="coerce")
        currency_values.extend(values.dropna().tolist())
        customdata = (
            values.map(
                lambda value: format_inr(value) if pd.notna(value) else ""
            )
            if currency
            else None
        )
        fig.add_scatter(
            x=frame[x],
            y=values,
            mode="lines+markers",
            name=series_labels.get(column, column),
            line={"color": colors[index % len(colors)], "width": 3},
            customdata=customdata,
            hovertemplate=(
                f"{x}: %{{x}}<br>"
                f"{series_labels.get(column, column)}: "
                f"%{{customdata}}<extra></extra>"
                if currency
                else (
                    f"{x}: %{{x}}<br>"
                    f"{series_labels.get(column, column)}: "
                    "%{y}<extra></extra>"
                )
            ),
        )
    fig.update_layout(**plot_layout(title))
    fig.update_xaxes(tickangle=-35, automargin=True)
    if currency:
        _set_currency_axis(fig, currency_values)
    return fig


def waterfall_chart(
    labels: list[str],
    values: list[float],
    title: str,
) -> go.Figure:
    exact_values = [format_inr(value) for value in values]
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["relative"] * (len(values) - 1) + ["total"],
            x=labels,
            y=values,
            text=[format_inr_compact(value, decimals=1) for value in values],
            customdata=exact_values,
            textposition="outside",
            hovertemplate=(
                "%{x}<br>Amount: %{customdata}<extra></extra>"
            ),
            connector={"line": {"color": SLATE}},
            decreasing={"marker": {"color": CORAL}},
            increasing={"marker": {"color": TEAL}},
            totals={"marker": {"color": JADE}},
        )
    )
    fig.update_layout(**plot_layout(title))
    cumulative = []
    running_total = 0.0
    for value in values[:-1]:
        running_total += value
        cumulative.append(running_total)
    _set_currency_axis(fig, [0.0, *cumulative, values[-1]])
    fig.update_xaxes(automargin=True)
    return fig


def _set_currency_axis(
    fig: go.Figure,
    values: list[float],
    axis: str = "y",
) -> None:
    numeric = [float(value) for value in values if pd.notna(value)]
    if not numeric:
        return
    low = min(min(numeric), 0.0)
    high = max(max(numeric), 0.0)
    if low == high:
        ticks = [low]
    else:
        ticks = [
            low + (high - low) * index / 4
            for index in range(5)
        ]
    update_axis = fig.update_xaxes if axis == "x" else fig.update_yaxes
    update_axis(
        title_text="INR (₹)",
        tickmode="array",
        tickvals=ticks,
        ticktext=[
            format_inr_compact(value, decimals=1)
            for value in ticks
        ],
        automargin=True,
    )
