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

    currency_col, price_col, save_col = st.columns(3)
    with currency_col:
        currency = st.selectbox("Currency", get_currencies(), index=0)
    with price_col:
        watch_price = st.number_input(
            "Watch price (0 = fetch live)",
            value=0.0,
            step=0.01,
            help="Leave at 0 to store the current market price as your watch price.",
        )
    with save_col:
        st.write("")
        submitted = st.button("Add to watchlist", type="primary", width="stretch")

    if not submitted:
        return

    if not str(ticker).strip():
        st.error("Enter a ticker to add to your watchlist.")
        return

    symbol = str(ticker).strip()
    price = float(watch_price)
    if price <= 0:
        prices = get_current_prices([symbol], 4)
        fetched = prices.get(symbol)
        if fetched is None:
            st.error(
                f"Could not fetch a live price for {symbol}. "
                "Enter a watch price manually."
            )
            return
        price = float(fetched)

    transaction = Transaction(
        date=str(watch_date),
        portfolio=portfolio,
        ticker=symbol,
        quantity=1,
        currency=currency,
        action="WATCHLIST",
        value=price,
    )
    db.insert_transactions_from_df(create_new_transaction(transaction))
    st.success(f"Added {symbol} to watchlist at {price:,.4f} {currency}.")
    st.cache_data.clear()
    st.rerun()
