from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from pandas.io.formats.style import Styler

from src.table_styles import row_highlight_style

_BAR_TRACE_KWARGS = {
    "textfont_size": 12,
    "textangle": 0,
    "textposition": "outside",
    "cliponaxis": False,
}

_FILTER_ALL = "All"
_FILTER_GREEN = "Show green"
_FILTER_RED = "Show red"


def render_holdings(holdings_df: pd.DataFrame) -> None:
    st.header("Holdings")

    if holdings_df.empty:
        st.caption("No open positions yet.")
        st.dataframe(holdings_df, width="stretch", hide_index=True)
        return

    highlight_mode = st.radio(
        "Highlight by price vs average cost",
        options=[_FILTER_ALL, _FILTER_GREEN, _FILTER_RED],
        horizontal=True,
        key="holdings_highlight",
        help=(
            "Green: current price above avg cost (in profit). "
            "Red: current price below avg cost (candidates to average down)."
        ),
    )

    above_cost = _price_vs_cost_mask(holdings_df)
    if highlight_mode == _FILTER_GREEN:
        count = int(above_cost.fillna(False).sum())
        st.caption(
            f"{count} ticker(s) trading above your average cost — "
            "positions you are currently earning on."
        )
    elif highlight_mode == _FILTER_RED:
        count = int((above_cost == False).sum())
        st.caption(
            f"{count} ticker(s) trading below your average cost — "
            "candidates to average down."
        )

    st.dataframe(
        _style_holdings(holdings_df, highlight_mode, above_cost),
        width="stretch",
        hide_index=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        fig_pl = px.bar(
            holdings_df,
            x="Ticker",
            y="Unrealised P/L (base)",
            color="Portfolio",
            title="Unrealised P/L by Ticker",
            text_auto=".2s",
        )
        fig_pl.update_traces(**_BAR_TRACE_KWARGS)
        st.plotly_chart(fig_pl, width="stretch")

    with col2:
        fig_value = px.bar(
            holdings_df,
            x="Ticker",
            y="Current Value (base)",
            color="Portfolio",
            title="Current Position Value",
            text_auto=".2s",
        )
        fig_value.update_traces(**_BAR_TRACE_KWARGS)
        st.plotly_chart(fig_value, width="stretch")


def _price_vs_cost_mask(holdings_df: pd.DataFrame) -> pd.Series:
    """True when current price (in base) is above avg cost; False when below."""
    price = pd.to_numeric(holdings_df["Current Price Per Unit"], errors="coerce")
    fx = pd.to_numeric(holdings_df["FX_RATE"], errors="coerce").replace(0, pd.NA)
    avg_cost = pd.to_numeric(holdings_df["Avg Cost (base)"], errors="coerce")
    price_base = price / fx
    return price_base > avg_cost


def _style_holdings(
    holdings_df: pd.DataFrame,
    highlight_mode: str,
    above_cost: pd.Series,
) -> Styler:
    if highlight_mode == _FILTER_ALL:
        return holdings_df.style

    kind = "green" if highlight_mode == _FILTER_GREEN else "red"
    colour = row_highlight_style(kind)
    if highlight_mode == _FILTER_GREEN:
        should_highlight = above_cost.fillna(False).astype(bool)
    else:
        should_highlight = above_cost.eq(False)

    def _row_style(row: pd.Series) -> list[str]:
        if bool(should_highlight.loc[row.name]):
            return [colour] * len(row)
        return [""] * len(row)

    return holdings_df.style.apply(_row_style, axis=1)
