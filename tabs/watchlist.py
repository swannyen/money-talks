from __future__ import annotations

import pandas as pd
import streamlit as st
from pandas.io.formats.style import Styler

from src.components.add_watchlist import add_watchlist_dialog
from src.config import get_base_currency
from src.db import db
from src.fetch_fx_rates import convert_amount_to_base, get_fx_rates
from src.table_styles import row_highlight_style

_FILTER_ALL = "All"
_FILTER_GREEN = "Show green"
_FILTER_RED = "Show red"
_FILTER_YELLOW = "Show yellow"

_EDITABLE_COL = "Target Value"
_EDIT_COLUMNS = [
    "Date",
    "Portfolio",
    "Ticker",
    "Asset Name",
    "Currency",
    "Watch Price",
    "Target Value",
]
_LIVE_COLUMNS = ["Current Price", "Change", "Change %"]
_EDITOR_KEY = "watchlist_editor"


def render_watchlist(watchlist_df: pd.DataFrame) -> None:
    col1, col2 = st.columns([0.8, 0.2])
    with col1:
        st.header("Watchlist")
    with col2:
        st.write("")
        if st.button("Add to watchlist", width="stretch", key="watchlist_add_btn"):
            add_watchlist_dialog()

    st.caption(
        "Edit **Target Value** in the table below, then click **Apply changes**. "
        "Delete a row to remove it from the watchlist."
    )

    if watchlist_df.empty:
        st.info(
            "No watchlist entries yet. Click **Add to watchlist** to start tracking a stock."
        )
        st.dataframe(
            watchlist_df.drop(columns=["id"], errors="ignore"),
            width="stretch",
            hide_index=True,
        )
        return

    highlight_mode = st.radio(
        "Highlight rows",
        options=[_FILTER_ALL, _FILTER_GREEN, _FILTER_RED, _FILTER_YELLOW],
        horizontal=True,
        key="watchlist_highlight",
        help=(
            "Green: current price above watch price. "
            "Red: below watch price. Yellow: at or below target value."
        ),
    )

    masks = _watchlist_highlight_masks(watchlist_df)
    if highlight_mode == _FILTER_GREEN:
        st.caption(f"{int(masks['green'].sum())} ticker(s) above watch price.")
    elif highlight_mode == _FILTER_RED:
        st.caption(f"{int(masks['red'].sum())} ticker(s) below watch price.")
    elif highlight_mode == _FILTER_YELLOW:
        st.caption(
            f"{int(masks['yellow'].sum())} ticker(s) at or below target value."
        )

    live_view = watchlist_df[["Ticker", "Portfolio", *_LIVE_COLUMNS]]
    st.caption("Live prices (read-only)")
    st.dataframe(
        _style_live_view(live_view, highlight_mode, masks),
        width="stretch",
        hide_index=True,
    )

    edit_df = watchlist_df[["id", *_EDIT_COLUMNS]].copy()
    st.caption("Edit target values")
    returned = st.data_editor(
        edit_df,
        width="stretch",
        hide_index=True,
        num_rows="delete",
        column_order=_EDIT_COLUMNS,
        disabled=[c for c in _EDIT_COLUMNS if c != _EDITABLE_COL],
        column_config={
            _EDITABLE_COL: st.column_config.NumberColumn(
                "Target Value",
                format="%.4f",
                min_value=0.0,
                step=0.01,
            ),
        },
        key=_EDITOR_KEY,
    )

    if st.button("Apply changes", type="primary", width="stretch", key="watchlist_apply_btn"):
        edited = _resolve_edited(edit_df, returned)
        result = _apply_watchlist_edits(edit_df, edited)
        if result is None:
            return
        deleted_count, updated_count = result
        if deleted_count or updated_count:
            parts = []
            if updated_count:
                parts.append(f"updated {updated_count} target price(s)")
            if deleted_count:
                parts.append(f"removed {deleted_count}")
            st.success("Applied: " + ", ".join(parts) + ".")
            st.cache_data.clear()
            st.rerun()
        else:
            st.info("No changes to apply.")


def _resolve_edited(
    original: pd.DataFrame, returned: pd.DataFrame | None
) -> pd.DataFrame:
    """Merge data_editor return value with session-state edit deltas."""
    edited = returned.copy() if returned is not None else original.copy()

    if "id" not in edited.columns and "id" in original.columns:
        if len(edited) == len(original):
            edited.insert(0, "id", original["id"].to_numpy())
        else:
            edited = edited.merge(
                original[["id", "Portfolio", "Ticker"]],
                on=["Portfolio", "Ticker"],
                how="left",
            )

    state = st.session_state.get(_EDITOR_KEY)
    if not isinstance(state, dict):
        return edited

    # Streamlit stores edits separately; apply them onto the baseline copy.
    base = edited.copy()
    for row_idx, changes in (state.get("edited_rows") or {}).items():
        row_pos = int(row_idx)
        if row_pos >= len(base):
            continue
        for col, val in changes.items():
            if col in base.columns:
                base.iat[row_pos, base.columns.get_loc(col)] = val

    for row_idx in sorted(state.get("deleted_rows") or [], reverse=True):
        row_pos = int(row_idx)
        if row_pos < len(base):
            base = base.drop(base.index[row_pos])

    return base.reset_index(drop=True)


def _target_value_db_updates(target: float, currency: str) -> dict[str, float]:
    base_currency = get_base_currency()
    value_base = float(target)
    currency_upper = str(currency).upper()
    if currency_upper != base_currency:
        rates = get_fx_rates(base_currency, [currency_upper])
        value_base = convert_amount_to_base(target, rates[currency_upper])
    return {"Value": float(target), "Value (base)": value_base}


def _apply_watchlist_edits(
    original: pd.DataFrame, edited: pd.DataFrame
) -> tuple[int, int] | None:
    orig = original.copy()
    orig["id"] = pd.to_numeric(orig["id"], errors="coerce").astype("Int64")
    edited_work = edited.copy()
    if "id" not in edited_work.columns:
        edited_work = edited_work.merge(
            orig[["id", "Portfolio", "Ticker"]],
            on=["Portfolio", "Ticker"],
            how="left",
        )
    edited_work["id"] = pd.to_numeric(edited_work["id"], errors="coerce").astype("Int64")

    edited_valid = edited_work.dropna(subset=["id"])
    orig_ids = set(orig["id"].dropna().astype(int))
    edited_ids = set(edited_valid["id"].dropna().astype(int))

    unknown = edited_ids - orig_ids
    if unknown:
        st.error(
            f"Unknown watchlist ID(s): {sorted(unknown)}. Reload and try again."
        )
        return None

    deleted_ids = orig_ids - edited_ids
    for transaction_id in deleted_ids:
        db.delete_transaction(int(transaction_id))

    orig_by = orig.set_index("id")
    new_by = edited_valid.set_index("id")

    updated = 0
    for transaction_id in sorted(orig_ids & edited_ids):
        transaction_id = int(transaction_id)
        if transaction_id not in new_by.index:
            continue

        old_target = pd.to_numeric(
            orig_by.loc[transaction_id, _EDITABLE_COL], errors="coerce"
        )
        new_target = pd.to_numeric(
            new_by.loc[transaction_id, _EDITABLE_COL], errors="coerce"
        )
        if pd.isna(new_target) or new_target <= 0:
            st.error(
                f"Target value for {orig_by.loc[transaction_id, 'Ticker']} "
                "must be greater than zero."
            )
            return None

        old_rounded = round(float(old_target), 4) if pd.notna(old_target) else None
        new_rounded = round(float(new_target), 4)
        if old_rounded is None or old_rounded != new_rounded:
            currency = orig_by.loc[transaction_id, "Currency"]
            db.update_transaction(
                transaction_id,
                _target_value_db_updates(new_rounded, currency),
            )
            updated += 1

    return len(deleted_ids), updated


def _watchlist_highlight_masks(watchlist_df: pd.DataFrame) -> dict[str, pd.Series]:
    current = pd.to_numeric(watchlist_df["Current Price"], errors="coerce")
    watch = pd.to_numeric(watchlist_df["Watch Price"], errors="coerce")
    target = pd.to_numeric(watchlist_df["Target Value"], errors="coerce")

    above_watch = current > watch
    below_watch = current < watch
    at_or_below_target = current <= target

    return {
        "green": above_watch.fillna(False),
        "red": below_watch.fillna(False),
        "yellow": at_or_below_target.fillna(False) & target.notna(),
    }


def _style_live_view(
    display_df: pd.DataFrame,
    highlight_mode: str,
    masks: dict[str, pd.Series],
) -> Styler:
    if highlight_mode == _FILTER_ALL:
        return display_df.style

    kind_map = {
        _FILTER_GREEN: "green",
        _FILTER_RED: "red",
        _FILTER_YELLOW: "yellow",
    }
    should_highlight = masks[kind_map[highlight_mode]]
    colour = row_highlight_style(kind_map[highlight_mode])

    def _row_style(row: pd.Series) -> list[str]:
        if bool(should_highlight.loc[row.name]):
            return [colour] * len(row)
        return [""] * len(row)

    return display_df.style.apply(_row_style, axis=1)
