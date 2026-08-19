from __future__ import annotations

import pandas as pd
import streamlit as st
from pandas.io.formats.style import Styler

from src.components.add_watchlist import add_watchlist_dialog
from src.db import db

_GREEN = "background-color: #d8f3dc"
_RED = "background-color: #f8d7da"

_FILTER_ALL = "All"
_FILTER_GREEN = "Show green"
_FILTER_RED = "Show red"


def render_watchlist(watchlist_df: pd.DataFrame) -> None:
    col1, col2 = st.columns([0.8, 0.2])
    with col1:
        st.header("Watchlist")
    with col2:
        st.write("")
        if st.button("Add to watchlist", width="stretch"):
            add_watchlist_dialog()

    st.caption(
        "Stocks you are tracking. Green: current price above your watch price. "
        "Red: current price below your watch price (possible buy)."
    )

    display_cols = [c for c in watchlist_df.columns if c != "id"]

    if watchlist_df.empty:
        st.info(
            "No watchlist entries yet. Click **Add to watchlist** to start tracking a stock."
        )
        st.dataframe(
            watchlist_df[display_cols] if display_cols else watchlist_df,
            width="stretch",
            hide_index=True,
        )
        return

    highlight_mode = st.radio(
        "Highlight by price vs watch price",
        options=[_FILTER_ALL, _FILTER_GREEN, _FILTER_RED],
        horizontal=True,
        key="watchlist_highlight",
        help=(
            "Green: current price above watch price. "
            "Red: current price below watch price."
        ),
    )

    above_watch = _price_vs_watch_mask(watchlist_df)
    if highlight_mode == _FILTER_GREEN:
        count = int(above_watch.fillna(False).sum())
        st.caption(f"{count} ticker(s) trading above your watch price.")
    elif highlight_mode == _FILTER_RED:
        count = int((above_watch == False).sum())
        st.caption(
            f"{count} ticker(s) trading below your watch price — "
            "candidates to buy."
        )

    visible = watchlist_df[display_cols]
    st.dataframe(
        _style_watchlist(visible, highlight_mode, above_watch),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Remove from watchlist")
    st.caption("Select rows to remove, then click **Remove selected**.")
    editor = st.data_editor(
        watchlist_df,
        width="stretch",
        hide_index=True,
        num_rows="delete",
        column_order=display_cols,
        disabled=display_cols,
        key="watchlist_editor",
    )
    if st.button("Remove selected", type="primary", width="stretch"):
        removed = _remove_watchlist_rows(watchlist_df, editor)
        if removed:
            st.success(f"Removed {removed} watchlist entr{'y' if removed == 1 else 'ies'}.")
            st.cache_data.clear()
            st.rerun()
        else:
            st.info("No watchlist rows were removed.")


def _price_vs_watch_mask(watchlist_df: pd.DataFrame) -> pd.Series:
    current = pd.to_numeric(watchlist_df["Current Price"], errors="coerce")
    watch = pd.to_numeric(watchlist_df["Watch Price"], errors="coerce")
    return current > watch


def _style_watchlist(
    display_df: pd.DataFrame,
    highlight_mode: str,
    above_watch: pd.Series,
) -> Styler:
    if highlight_mode == _FILTER_ALL:
        return display_df.style

    colour = _GREEN if highlight_mode == _FILTER_GREEN else _RED
    if highlight_mode == _FILTER_GREEN:
        should_highlight = above_watch.fillna(False).astype(bool)
    else:
        should_highlight = above_watch.eq(False)

    def _row_style(row: pd.Series) -> list[str]:
        if bool(should_highlight.loc[row.name]):
            return [colour] * len(row)
        return [""] * len(row)

    return display_df.style.apply(_row_style, axis=1)


def _remove_watchlist_rows(
    original: pd.DataFrame, edited: pd.DataFrame
) -> int:
    orig_ids = set(
        pd.to_numeric(original["id"], errors="coerce").dropna().astype(int)
    )
    edited_ids = set(
        pd.to_numeric(edited["id"], errors="coerce").dropna().astype(int)
    )
    deleted_ids = orig_ids - edited_ids
    for transaction_id in deleted_ids:
        db.delete_transaction(int(transaction_id))
    return len(deleted_ids)
