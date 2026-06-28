import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import get_base_currency
from src.helper import generate_recent_monthly_dividends


def render_overview(
    portfolio_summary: pd.DataFrame, transactions: pd.DataFrame
) -> None:
    st.header("Overview")

    if not portfolio_summary.empty:
        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader("Portfolio Summary")
            st.dataframe(portfolio_summary, width="stretch", hide_index=True)

        with col2:
            st.subheader("Portfolio Allocation")
            fig = px.pie(
                portfolio_summary,
                values="Total_Value_Base",
                names="Portfolio",
                title="Portfolio Allocation",
            )
            st.plotly_chart(fig, width="stretch")
    else:
        st.info("No portfolio data to display.")

    render_recent_dividends(transactions)


def render_recent_dividends(transactions: pd.DataFrame) -> None:
    base_currency = get_base_currency()
    monthly = generate_recent_monthly_dividends(transactions)
    st.subheader("Dividends — Last 6 Months")
    total = monthly["Total Dividends (base)"].sum()
    if total == 0:
        st.info("No dividends received in the last 6 months.")
        return
    
    col1, col2 = st.columns([1, 1])

    with col1:
        st.metric(f"Total ({base_currency})", f"{total:,.2f}")
        st.dataframe(monthly, width="stretch", hide_index=True)

    with col2:
        fig = px.bar(
        monthly,
        x="Month",
        y="Total Dividends (base)",
        title="Monthly Dividends",
        text_auto=".2s",
        )
        fig.update_layout(xaxis={"categoryorder": "array", "categoryarray": monthly["Month"].tolist()})
        st.plotly_chart(fig, width="stretch")
        total = monthly["Total Dividends (base)"].sum()
    

    

    
