import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import get_base_currency
from src.helper import generate_recent_monthly_dividends


def render_overview(
    portfolio_summary: pd.DataFrame, transactions: pd.DataFrame
) -> None:
    st.header("Overview")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Portfolio Summary")
        if portfolio_summary.empty:
            st.caption("No portfolio data yet.")
        st.dataframe(portfolio_summary, width="stretch", hide_index=True)

    with col2:
        st.subheader("Portfolio Allocation")
        if portfolio_summary.empty:
            st.caption("No allocation to chart yet.")
        else:
            fig = px.pie(
                portfolio_summary,
                values="Total_Value_Base",
                names="Portfolio",
                title="Portfolio Allocation",
            )
            st.plotly_chart(fig, width="stretch")

    render_recent_dividends(transactions)


def render_recent_dividends(transactions: pd.DataFrame) -> None:
    base_currency = get_base_currency()
    monthly = generate_recent_monthly_dividends(transactions)

    st.subheader("Dividends — Last 6 Months")
    total = (
        float(monthly["Total Dividends (base)"].sum()) if not monthly.empty else 0.0
    )

    col1, col2 = st.columns([1, 1])

    with col1:
        st.metric(f"Total ({base_currency})", f"{total:,.2f}")
        if monthly.empty:
            st.caption("No dividends received in the last 6 months.")
        st.dataframe(monthly, width="stretch", hide_index=True)

    with col2:
        if monthly.empty or total == 0:
            st.caption("No monthly dividend chart to display.")
        else:
            fig = px.bar(
                monthly,
                x="Month",
                y="Total Dividends (base)",
                title="Monthly Dividends",
                text_auto=".2s",
            )
            fig.update_layout(
                xaxis={
                    "categoryorder": "array",
                    "categoryarray": monthly["Month"].tolist(),
                }
            )
            st.plotly_chart(fig, width="stretch")
