import pandas as pd
import streamlit as st

from src.auth import require_login, render_logout_button
from src.db import PostgresDB
from src.helper import (
    EMPTY_DIVIDEND_RECOVERY_COLUMNS,
    EMPTY_REALISED_PL_COLUMNS,
    EMPTY_TOTAL_RETURN_COLUMNS,
    EMPTY_WATCHLIST_COLUMNS,
    generate_dividends,
    generate_dividend_recovery_sheet,
    generate_holdings,
    generate_portfolio_summary,
    generate_realised_pl_sheet,
    generate_total_return_sheet,
    generate_watchlist,
    portfolio_transactions,
)
from tabs.dividends import render_dividends
from tabs.holdings import render_holdings
from tabs.overview import render_overview
from tabs.returns import render_returns
from tabs.transactions import render_transactions
from tabs.watchlist import render_watchlist

st.set_page_config(page_title="Money Talks Dashboard", layout="wide")

if not require_login():
    st.stop()

render_logout_button()
st.title("Money Talks Dashboard")


@st.cache_data
def load_transactions() -> pd.DataFrame:
    db = PostgresDB()
    try:
        return db.get_transactions()
    finally:
        db.close()


@st.cache_data
def build_portfolio_data(transactions_df: pd.DataFrame):
    holdings = generate_holdings(transactions_df)
    dividends = generate_dividends(transactions_df)
    summary = generate_portfolio_summary(holdings)

    try:
        realised_pl = generate_realised_pl_sheet(transactions_df)
    except Exception:
        realised_pl = pd.DataFrame(columns=EMPTY_REALISED_PL_COLUMNS)

    try:
        total_return = generate_total_return_sheet(holdings, realised_pl, dividends)
    except Exception:
        total_return = pd.DataFrame(columns=EMPTY_TOTAL_RETURN_COLUMNS)

    try:
        dividend_recovery = generate_dividend_recovery_sheet(holdings, dividends)
    except Exception:
        dividend_recovery = pd.DataFrame(columns=EMPTY_DIVIDEND_RECOVERY_COLUMNS)

    return holdings, dividends, summary, realised_pl, total_return, dividend_recovery


transactions = load_transactions()
ledger_transactions = portfolio_transactions(transactions)

if transactions.empty:
    st.info(
        "No transactions yet. The database is ready — "
        "add your first entry from **Raw Transactions → Add Transaction**."
    )
    (
        holdings_df,
        dividends_df,
        portfolio_summary,
        realised_pl_df,
        total_return_df,
        dividend_recovery_df,
    ) = build_portfolio_data(ledger_transactions)
    watchlist_df = pd.DataFrame(columns=EMPTY_WATCHLIST_COLUMNS)
else:
    with st.spinner("Calculating portfolio data and fetching current prices..."):
        (
            holdings_df,
            dividends_df,
            portfolio_summary,
            realised_pl_df,
            total_return_df,
            dividend_recovery_df,
        ) = build_portfolio_data(ledger_transactions)
        watchlist_df = generate_watchlist(transactions)

(
    tab_overview,
    tab_holdings,
    tab_dividends,
    tab_returns,
    tab_watchlist,
    tab_transactions,
) = st.tabs(
    [
        "Overview",
        "Holdings",
        "Dividends",
        "Realised P/L & Returns",
        "Watchlist",
        "Raw Transactions",
    ]
)

with tab_overview:
    render_overview(portfolio_summary, ledger_transactions)

with tab_holdings:
    render_holdings(holdings_df)

with tab_dividends:
    render_dividends(dividends_df, dividend_recovery_df)

with tab_returns:
    render_returns(total_return_df, realised_pl_df)

with tab_watchlist:
    render_watchlist(watchlist_df)

with tab_transactions:
    render_transactions(ledger_transactions, holdings_df)
