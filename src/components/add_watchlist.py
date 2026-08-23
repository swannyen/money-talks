from datetime import date

import streamlit as st

from src.config import get_currencies, get_portfolios
from src.db import db
from src.fetch_yfinance import get_current_prices
from src.helper import create_new_transaction
from src.models.transaction import Transaction


@st.dialog("Add to Watchlist", width="large")
def add_watchlist_dialog() -> None:
    date_col, portfolio_col, ticker_col = st.columns(3)

    with date_col:
        watch_date = st.date_input("Date", value=date.today())
    with portfolio_col:
        portfolio = st.selectbox("Portfolio", get_portfolios())
    with ticker_col:
        ticker = st.text_input("Ticker", placeholder="e.g. AAPL")

    currency_col, watch_col, target_col = st.columns(3)
    with currency_col:
        currency = st.selectbox("Currency", get_currencies(), index=0)
    with watch_col:
        watch_price = st.number_input(
            "Watch price (0 = fetch live)",
            value=0.0,
            step=0.01,
            help="Price when you started watching. Leave at 0 to use the current market price.",
        )
    with target_col:
        target_value = st.number_input(
            "Target value",
            value=0.0,
            step=0.01,
            help="Price you are waiting for the stock to settle to.",
        )

    _, save_col, _ = st.columns(3)
    with save_col:
        submitted = st.button(
            "Save to watchlist", type="primary", width="stretch", key="watchlist_dialog_save"
        )

    if not submitted:
        return

    if not str(ticker).strip():
        st.error("Enter a ticker to add to your watchlist.")
        return

    if target_value <= 0:
        st.error("Enter a target value — the price you are waiting for.")
        return

    symbol = str(ticker).strip()
    entry_price = float(watch_price)
    if entry_price <= 0:
        prices = get_current_prices([symbol], 4)
        fetched = prices.get(symbol)
        if fetched is None:
            st.error(
                f"Could not fetch a live price for {symbol}. "
                "Enter a watch price manually."
            )
            return
        entry_price = float(fetched)

    transaction = Transaction(
        date=str(watch_date),
        portfolio=portfolio,
        ticker=symbol,
        quantity=1,
        currency=currency,
        action="WATCHLIST",
        value=float(target_value),
        watch_price=entry_price,
    )
    db.insert_transactions_from_df(create_new_transaction(transaction))
    st.success(
        f"Added {symbol}: watching at {entry_price:,.4f}, "
        f"target {target_value:,.4f} {currency}."
    )
    st.cache_data.clear()
    st.rerun()
