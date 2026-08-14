import pandas as pd
import plotly.express as px
import streamlit as st


def render_dividends(
    dividends_df: pd.DataFrame, dividend_recovery_df: pd.DataFrame
) -> None:
    st.header("Dividends")
    if dividends_df.empty:
        st.caption("No dividends to display yet.")
    st.dataframe(dividends_df, width="stretch", hide_index=True)

    if not dividends_df.empty:
        yearly = (
            dividends_df.groupby("Year", as_index=False)["Total Dividends"]
            .sum()
            .sort_values("Year")
            .rename(columns={"Total Dividends": "Total Dividends (base)"})
        )
        yearly["Total Dividends (base)"] = yearly["Total Dividends (base)"].round(2)

        chart_col, table_col = st.columns([3, 1])

        with chart_col:
            fig = px.bar(
                dividends_df,
                x="Year",
                y="Total Dividends",
                color="Ticker",
                barmode="stack",
                title="Dividends per Year",
                text_auto=".2s",
            )
            fig.update_layout(xaxis={"tick0": dividends_df["Year"].min(), "dtick": 1})
            st.plotly_chart(fig, width="stretch")

        with table_col:
            st.subheader("Yearly totals")
            visible_rows = 10
            row_height = 35
            header_height = 38
            dataframe_kwargs = {
                "width": "stretch",
                "hide_index": True,
                "row_height": row_height,
            }
            if len(yearly) > visible_rows:
                dataframe_kwargs["height"] = (
                    header_height + visible_rows * row_height
                )
            st.dataframe(yearly, **dataframe_kwargs)

    st.subheader("Dividend Recovery")
    if dividend_recovery_df.empty:
        st.caption("No dividend recovery data available yet.")
    st.dataframe(dividend_recovery_df, width="stretch", hide_index=True)
