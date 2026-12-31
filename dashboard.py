
"""SQL Detective – Retail Sales Analytics Platform (Streamlit Application)."""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analytics import (
    apply_dashboard_filters,
    compute_cancellation_trends,
    compute_customer_analytics,
    compute_daily_sales,
    compute_geographic_analytics,
    compute_kpis,
    compute_monthly_customer_growth,
    compute_monthly_sales,
    compute_product_performance,
    compute_yearly_comparison,
    discover_sql_queries,
    generate_executive_insights,
)
from src.data_cleaning import CleaningReport, clean_retail_data
from src.data_loader import (
    DatasetValidationError,
    download_uci_dataset,
    load_dataset,
    profile_raw_dataframe,
    resolve_default_dataset_path,
)
from src.database_manager import DatabaseManager
from src.utils import DATABASE_PATH, REQUIRED_COLUMNS, format_currency, format_number
from src.visualizations import (
    plot_cancellation_trend,
    plot_country_choropleth,
    plot_country_revenue_bar,
    plot_customer_growth,
    plot_daily_sales_trend,
    plot_mom_growth,
    plot_monthly_revenue_trend,
    plot_purchase_frequency,
    plot_repeat_vs_onetime,
    plot_rfm_segments,
    plot_top_products_bar,
)

st.set_page_config(
    page_title="SQL Detective | Retail Analytics Platform",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_theme_css(theme: str) -> None:
    """Apply high-contrast Light and Dark themes."""
    is_dark = theme == "Dark"

    bg = "#0B1120" if is_dark else "#F1F5F9"
    sidebar_bg = "#111827" if is_dark else "#FFFFFF"
    card_bg = "#1E293B" if is_dark else "#FFFFFF"
    border = "#475569" if is_dark else "#CBD5E1"

    text_primary = "#F8FAFC" if is_dark else "#0F172A"
    text_muted = "#CBD5E1" if is_dark else "#334155"
    accent = "#60A5FA" if is_dark else "#1D4ED8"

    st.markdown(
        f"""
        <style>
        /* Main application background */
        .stApp {{
            background-color: {bg} !important;
            color: {text_primary} !important;
        }}

        /* Main content text */
        .stApp p,
        .stApp label,
        .stApp span,
        .stApp li,
        .stApp h1,
        .stApp h2,
        .stApp h3,
        .stApp h4,
        .stApp h5,
        .stApp h6,
        .stApp .stMarkdown,
        .stApp .stCaption,
        .stApp [data-testid="stMarkdownContainer"] {{
            color: {text_primary} !important;
        }}

        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {sidebar_bg} !important;
            border-right: 1px solid {border};
        }}

        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] div {{
            color: {text_primary};
        }}

        /* KPI metric cards */
        div[data-testid="stMetric"] {{
            background-color: {card_bg} !important;
            border: 1px solid {border} !important;
            border-radius: 10px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
        }}

        div[data-testid="stMetric"] label {{
            color: {text_muted} !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
        }}

        div[data-testid="stMetricValue"],
        div[data-testid="stMetricValue"] * {{
            color: {text_primary} !important;
            font-size: 1.55rem !important;
            font-weight: 700 !important;
        }}

        div[data-testid="stMetricDelta"] {{
            color: {text_muted} !important;
        }}

        /* Header banner */
        .bi-header-banner {{
            background-color: {card_bg} !important;
            border: 1px solid {border};
            border-left: 4px solid {accent};
            border-radius: 8px;
            padding: 12px 16px;
            margin-bottom: 16px;
        }}

        .bi-header-banner h4 {{
            margin: 0 0 4px 0;
            color: {text_primary} !important;
            font-size: 1rem;
        }}

        .bi-header-banner p {{
            margin: 0;
            color: {text_muted} !important;
            font-size: 0.86rem;
        }}

        /* Input labels and captions */
        .stTextInput label,
        .stSelectbox label,
        .stMultiSelect label,
        .stDateInput label,
        .stNumberInput label,
        .stSlider label,
        .stCheckbox label,
        .stRadio label {{
            color: {text_primary} !important;
        }}

        /* Input fields */
        .stTextInput input,
        .stNumberInput input,
        .stDateInput input,
        .stTextArea textarea {{
            background-color: {card_bg} !important;
            color: {text_primary} !important;
            border-color: {border} !important;
        }}

        /* Select boxes */
        div[data-baseweb="select"] > div {{
            background-color: {card_bg} !important;
            border-color: {border} !important;
            color: {text_primary} !important;
        }}

        /* Data tables */
        div[data-testid="stDataFrame"] {{
            border: 1px solid {border};
            border-radius: 8px;
        }}

        /* Tabs */
        button[data-baseweb="tab"] {{
            color: {text_primary} !important;
        }}

        /* Expanders */
        details {{
            border-color: {border} !important;
        }}

        details summary {{
            color: {text_primary} !important;
        }}

        /* Dividers */
        hr {{
            border-color: {border} !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_default_platform_data(
    db_mtime: float,
) -> tuple[pd.DataFrame, CleaningReport, str]:
    """Load cleaned transactions from SQLite, building analytics.db first if needed."""
    _ = db_mtime
    db = DatabaseManager(DATABASE_PATH)

    if not db.exists():
        dataset_path, mode = resolve_default_dataset_path()

        if dataset_path is None:
            raise FileNotFoundError(
                "No default dataset found in data/raw/ or data/sample/."
            )

        raw_df, _ = load_dataset(dataset_path)
        cleaned_df, report, _ = clean_retail_data(raw_df)

        db.build_database(
            cleaned_df,
            report,
            source_name=f"{dataset_path.name} ({mode})",
        )

        return cleaned_df, report, f"{dataset_path.name} ({mode})"

    with sqlite3.connect(
        f"{DATABASE_PATH.resolve().as_uri()}?mode=ro",
        uri=True,
    ) as conn:
        df = pd.read_sql_query(
            """
            SELECT
                invoice AS Invoice,
                stock_code AS StockCode,
                description AS Description,
                quantity AS Quantity,
                invoice_date AS InvoiceDate,
                price AS Price,
                revenue AS Revenue,
                customer_id AS "Customer ID",
                country AS Country,
                is_cancelled,
                is_service_item,
                is_valid_sale,
                invoice_year,
                invoice_month
            FROM transactions
            """,
            conn,
        )

        audit_row = pd.read_sql_query(
            "SELECT * FROM cleaning_audit WHERE id = 1",
            conn,
        )

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["is_cancelled"] = df["is_cancelled"].astype(bool)
    df["is_service_item"] = df["is_service_item"].astype(bool)
    df["is_valid_sale"] = df["is_valid_sale"].astype(bool)

    if not audit_row.empty:
        row = audit_row.iloc[0].to_dict()

        source_name = str(row.get("source_name", "analytics.db"))

        report = CleaningReport(
            raw_rows=int(row["raw_rows"]),
            duplicates_removed=int(row["duplicates_removed"]),
            invalid_dates_removed=int(row["invalid_dates_removed"]),
            invalid_numeric_removed=int(row["invalid_numeric_removed"]),
            missing_description_filled=int(row["missing_description_filled"]),
            missing_customer_id_count=int(row["missing_customer_id_count"]),
            cancelled_rows=int(row["cancelled_rows"]),
            negative_or_zero_qty_rows=int(row["negative_or_zero_qty_rows"]),
            invalid_price_rows=int(row["invalid_price_rows"]),
            service_item_rows=int(row["service_item_rows"]),
            valid_sale_rows=int(row["valid_sale_rows"]),
            cleaned_total_rows=int(row["cleaned_total_rows"]),
            gross_valid_revenue=float(row["gross_valid_revenue"]),
            cancelled_revenue=float(row["cancelled_revenue"]),
            net_revenue=float(row["net_revenue"]),
            date_min=str(row["date_min"]),
            date_max=str(row["date_max"]),
        )
    else:
        report = CleaningReport(cleaned_total_rows=len(df))
        source_name = "analytics.db"

    return df, report, source_name


def render_empty_state(
    message: str = "No transactions match the selected filters.",
) -> None:
    """Display a consistent empty-state notice."""
    st.info(
        f"{message} Adjust the sidebar date, country, product, or customer filters."
    )


def render_kpi_row(kpis: dict) -> None:
    """Render the five primary business KPI cards."""
    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "Total Revenue",
        format_currency(kpis["total_revenue"], decimals=2),
    )
    c2.metric("Total Orders", format_number(kpis["total_orders"]))
    c3.metric("Unique Customers", format_number(kpis["unique_customers"]))
    c4.metric("Products Sold", format_number(kpis["products_sold"]))
    c5.metric(
        "Average Order Value",
        format_currency(kpis["average_order_value"], decimals=2),
    )


def render_executive_overview(
    filtered_df: pd.DataFrame,
    theme: str,
) -> None:
    """Section A: Executive Overview."""
    st.subheader("Executive Overview")

    if filtered_df.empty:
        render_empty_state()
        return

    kpis = compute_kpis(filtered_df)
    render_kpi_row(kpis)

    st.caption(
        f"Active SKUs sold: **{kpis['unique_skus']:,}** | "
        f"Cancelled invoices: **{kpis['cancelled_orders']:,}** "
        f"({kpis['cancellation_rate']:.2f}% order cancellation rate, "
        f"{format_currency(abs(kpis['cancelled_revenue']))} reversed)"
    )

    monthly_df = compute_monthly_sales(filtered_df)

    if not monthly_df.empty:
        st.plotly_chart(
            plot_monthly_revenue_trend(monthly_df, theme=theme),
            use_container_width=True,
        )

    col_left, col_right = st.columns(2)

    with col_left:
        geo_df = compute_geographic_analytics(filtered_df)

        if not geo_df.empty:
            st.plotly_chart(
                plot_country_revenue_bar(
                    geo_df,
                    top_n=10,
                    theme=theme,
                ),
                use_container_width=True,
            )

    with col_right:
        prod_stats = compute_product_performance(
            filtered_df,
            top_n=10,
        )

        if not prod_stats["top_by_revenue"].empty:
            st.plotly_chart(
                plot_top_products_bar(
                    prod_stats["top_by_revenue"],
                    metric="revenue",
                    title="Top 10 Products by Revenue",
                    theme=theme,
                ),
                use_container_width=True,
            )

    st.subheader("Automated Business Insights")

    for insight in generate_executive_insights(filtered_df):
        st.markdown(f"- {insight}")


def render_sales_analytics(
    filtered_df: pd.DataFrame,
    theme: str,
) -> None:
    """Section B: Sales Analytics."""
    st.subheader("Sales Analytics")

    if filtered_df.empty:
        render_empty_state()
        return

    monthly_df = compute_monthly_sales(filtered_df)
    daily_df = compute_daily_sales(filtered_df)
    yearly_df = compute_yearly_comparison(filtered_df)
    cancel_df = compute_cancellation_trends(filtered_df)

    c1, c2 = st.columns(2)

    with c1:
        if not monthly_df.empty:
            st.plotly_chart(
                plot_monthly_revenue_trend(monthly_df, theme=theme),
                use_container_width=True,
            )

    with c2:
        if len(monthly_df) > 1:
            st.plotly_chart(
                plot_mom_growth(monthly_df, theme=theme),
                use_container_width=True,
            )
        else:
            st.info(
                "At least two months of sales data are required "
                "to plot MoM growth."
            )

    if not daily_df.empty:
        st.plotly_chart(
            plot_daily_sales_trend(daily_df, theme=theme),
            use_container_width=True,
        )

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("#### Yearly Revenue Comparison")

        if not yearly_df.empty:
            st.dataframe(
                yearly_df.rename(
                    columns={
                        "invoice_year": "Year",
                        "revenue": "Revenue (£)",
                        "orders": "Orders",
                        "customers": "Unique Customers",
                        "units_sold": "Units Sold",
                        "avg_order_value": "AOV (£)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    with c4:
        st.markdown("#### Cancellation Impact Trend")

        if not cancel_df.empty:
            st.plotly_chart(
                plot_cancellation_trend(cancel_df, theme=theme),
                use_container_width=True,
            )

    c5, c6 = st.columns(2)

    with c5:
        st.markdown("#### Revenue by Country")

        geo_df = compute_geographic_analytics(filtered_df)

        st.dataframe(
            geo_df[
                ["Country", "revenue", "orders", "revenue_share_pct"]
            ].rename(
                columns={
                    "revenue": "Revenue (£)",
                    "orders": "Orders",
                    "revenue_share_pct": "Share (%)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    with c6:
        st.markdown("#### Top Products by Revenue")

        prod_df = compute_product_performance(
            filtered_df,
            top_n=15,
        )["top_by_revenue"]

        st.dataframe(
            prod_df[
                ["StockCode", "Description", "units_sold", "revenue"]
            ].rename(
                columns={
                    "units_sold": "Units Sold",
                    "revenue": "Revenue (£)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


def render_product_analytics(
    filtered_df: pd.DataFrame,
    theme: str,
) -> None:
    """Section C: Product Analytics."""
    st.subheader("Product Analytics")

    if filtered_df.empty:
        render_empty_state()
        return

    top_n = st.slider(
        "Number of Top Products to Display",
        min_value=5,
        max_value=25,
        value=10,
    )

    prod_stats = compute_product_performance(
        filtered_df,
        top_n=top_n,
    )

    c1, c2 = st.columns(2)

    with c1:
        if not prod_stats["top_by_quantity"].empty:
            st.plotly_chart(
                plot_top_products_bar(
                    prod_stats["top_by_quantity"],
                    metric="units_sold",
                    title=f"Top {top_n} Best-Selling Products (Units)",
                    theme=theme,
                ),
                use_container_width=True,
            )

    with c2:
        if not prod_stats["top_by_revenue"].empty:
            st.plotly_chart(
                plot_top_products_bar(
                    prod_stats["top_by_revenue"],
                    metric="revenue",
                    title=f"Top {top_n} Highest-Revenue Products (£)",
                    theme=theme,
                ),
                use_container_width=True,
            )

    st.markdown("#### Low-Performing / Negative or Zero Net Sales Products")

    low_df = prod_stats["low_performing"]

    if not low_df.empty:
        st.dataframe(
            low_df,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info(
            "No negative or zero-sales products found "
            "in the filtered selection."
        )

    st.markdown("#### Product Demand Catalog")

    all_prods = prod_stats["all_products"].sort_values(
        "revenue",
        ascending=False,
    )

    search_sku = st.text_input(
        "Search Product Description or StockCode",
        "",
    )

    if search_sku.strip():
        q = search_sku.strip().lower()

        all_prods = all_prods[
            all_prods["Description"].str.lower().str.contains(q, na=False)
            | all_prods["StockCode"].str.lower().str.contains(q, na=False)
        ]

    st.dataframe(
        all_prods.head(200),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download Product Performance CSV",
        data=all_prods.to_csv(index=False).encode("utf-8"),
        file_name="product_performance.csv",
        mime="text/csv",
    )


def render_customer_analytics(
    filtered_df: pd.DataFrame,
    theme: str,
) -> None:
    """Section D: Customer Analytics & RFM Segmentation."""
    st.subheader("Customer Analytics & RFM Segmentation")

    if filtered_df.empty:
        render_empty_state()
        return

    cust_stats = compute_customer_analytics(
        filtered_df,
        top_n=10,
    )

    growth_df = compute_monthly_customer_growth(filtered_df)

    if cust_stats["top_customers"].empty:
        st.warning(
            "No identified Customer IDs exist in the current filter selection."
        )
        return

    c1, c2 = st.columns(2)

    with c1:
        st.plotly_chart(
            plot_repeat_vs_onetime(
                cust_stats["repeat_summary"],
                theme=theme,
            ),
            use_container_width=True,
        )

    with c2:
        st.plotly_chart(
            plot_purchase_frequency(
                cust_stats["frequency_dist"],
                theme=theme,
            ),
            use_container_width=True,
        )

    c3, c4 = st.columns(2)

    with c3:
        st.markdown("#### Top 10 Customers by Spending")

        top_c = cust_stats["top_customers"][
            [
                "Customer ID",
                "country",
                "frequency",
                "units_purchased",
                "monetary",
                "avg_order_value",
            ]
        ].rename(
            columns={
                "country": "Country",
                "frequency": "Orders",
                "units_purchased": "Units",
                "monetary": "Total Spend (£)",
                "avg_order_value": "AOV (£)",
            }
        )

        st.dataframe(
            top_c,
            use_container_width=True,
            hide_index=True,
        )

    with c4:
        if not growth_df.empty:
            st.plotly_chart(
                plot_customer_growth(
                    growth_df,
                    theme=theme,
                ),
                use_container_width=True,
            )

    st.divider()

    st.markdown(
        "#### RFM Customer Segmentation "
        "(Recency, Frequency, Monetary)"
    )

    rfm_seg = cust_stats["rfm_segments"]
    rfm_df = cust_stats["rfm"]

    c5, c6 = st.columns([1.3, 1])

    with c5:
        st.plotly_chart(
            plot_rfm_segments(rfm_seg, theme=theme),
            use_container_width=True,
        )

    with c6:
        st.dataframe(
            rfm_seg.rename(
                columns={
                    "segment": "Segment",
                    "customers": "Customers",
                    "avg_recency": "Avg Recency (Days)",
                    "avg_frequency": "Avg Orders",
                    "total_revenue": "Total Revenue (£)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    st.download_button(
        "Download RFM Customer Segments CSV",
        data=rfm_df.sort_values(
            "monetary",
            ascending=False,
        ).to_csv(index=False).encode("utf-8"),
        file_name="rfm_customer_segments.csv",
        mime="text/csv",
    )


def render_geographic_analytics(
    filtered_df: pd.DataFrame,
    theme: str,
) -> None:
    """Section E: Geographic Analytics."""
    st.subheader("Geographic Analytics")

    if filtered_df.empty:
        render_empty_state()
        return

    geo_df = compute_geographic_analytics(filtered_df)

    if geo_df.empty:
        render_empty_state()
        return

    include_uk = st.checkbox(
        "Include United Kingdom in Chart & Map View",
        value=True,
    )

    display_geo = (
        geo_df
        if include_uk
        else geo_df[geo_df["Country"] != "United Kingdom"]
    )

    if display_geo.empty:
        st.info(
            "Only United Kingdom records are present "
            "in the current filter selection."
        )
        return

    st.plotly_chart(
        plot_country_choropleth(display_geo, theme=theme),
        use_container_width=True,
    )

    c1, c2 = st.columns(2)

    with c1:
        st.plotly_chart(
            plot_country_revenue_bar(
                display_geo,
                top_n=12,
                theme=theme,
            ),
            use_container_width=True,
        )

    with c2:
        top_orders = display_geo.sort_values(
            "orders",
            ascending=False,
        ).head(12)

        fig = px.bar(
            top_orders,
            x="orders",
            y="Country",
            orientation="h",
            title="Top Countries by Order Volume",
            labels={
                "orders": "Orders",
                "Country": "",
            },
            color_discrete_sequence=["#10B981"],
        )

        fig.update_layout(
            yaxis={"categoryorder": "total ascending"},
            template="plotly_dark" if theme == "Dark" else "plotly_white",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=400,
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    st.markdown("#### Country Performance Breakdown")

    st.dataframe(
        geo_df.drop(columns=["map_country"]).rename(
            columns={
                "revenue": "Revenue (£)",
                "orders": "Orders",
                "customers": "Unique Customers",
                "units_sold": "Units Sold",
                "revenue_share_pct": "Revenue Share (%)",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download Geographic Analytics CSV",
        data=geo_df.drop(
            columns=["map_country"]
        ).to_csv(index=False).encode("utf-8"),
        file_name="geographic_analytics.csv",
        mime="text/csv",
    )


def render_data_explorer(
    filtered_df: pd.DataFrame,
    report: CleaningReport,
    duplicate_sample: pd.DataFrame | None,
) -> None:
    """Section F: Data Explorer."""
    st.subheader("Data Explorer & Data Quality Audit")

    m1, m2, m3, m4, m5 = st.columns(5)

    m1.metric("Raw Rows", f"{report.raw_rows:,}")
    m2.metric("Duplicates Removed", f"{report.duplicates_removed:,}")
    m3.metric(
        "Missing Customer IDs",
        f"{report.missing_customer_id_count:,}",
    )
    m4.metric("Cancelled Rows", f"{report.cancelled_rows:,}")
    m5.metric("Valid Sale Rows", f"{report.valid_sale_rows:,}")

    tab_browse, tab_schema, tab_missing, tab_dups, tab_export = st.tabs(
        [
            "Browse & Filter",
            "Data Types",
            "Missing Values",
            "Duplicate Records",
            "Download Cleaned Data",
        ]
    )

    with tab_browse:
        if filtered_df.empty:
            render_empty_state()
        else:
            c1, c2 = st.columns([2, 1])

            search_term = c1.text_input(
                "Search Invoice, StockCode, or Description",
                "",
            )

            row_limit = c2.slider(
                "Rows to Preview",
                50,
                1000,
                200,
                step=50,
            )

            selected_cols = st.multiselect(
                "Select Columns to Display",
                options=list(filtered_df.columns),
                default=list(filtered_df.columns),
            )

            view_df = filtered_df

            if search_term.strip():
                q = search_term.strip().lower()

                view_df = view_df[
                    view_df["Invoice"].astype(str).str.lower().str.contains(
                        q,
                        na=False,
                    )
                    | view_df["StockCode"].astype(str).str.lower().str.contains(
                        q,
                        na=False,
                    )
                    | view_df["Description"].astype(str).str.lower().str.contains(
                        q,
                        na=False,
                    )
                ]

            if selected_cols:
                st.dataframe(
                    view_df[selected_cols].head(row_limit),
                    use_container_width=True,
                    hide_index=True,
                )

                st.caption(
                    f"Showing {min(len(view_df), row_limit):,} "
                    f"of {len(view_df):,} matching records."
                )
            else:
                st.warning("Select at least one column to display.")

    with tab_schema:
        profile = profile_raw_dataframe(filtered_df)

        st.dataframe(
            profile["missing_df"][["Column", "Data Type"]],
            use_container_width=True,
            hide_index=True,
        )

    with tab_missing:
        if filtered_df.empty:
            render_empty_state()
        else:
            profile = profile_raw_dataframe(filtered_df)

            st.dataframe(
                profile["missing_df"],
                use_container_width=True,
                hide_index=True,
            )

        st.info(
            f"During cleaning, **{report.missing_description_filled:,}** "
            f"missing product descriptions were backfilled from matching "
            f"StockCodes or labeled `'Unknown Description'`, while "
            f"**{report.missing_customer_id_count:,}** guest rows without "
            f"Customer IDs were preserved as NULL."
        )

    with tab_dups:
        st.write(
            "Exact duplicate records removed during cleaning: "
            f"**{report.duplicates_removed:,}**"
        )

        if duplicate_sample is not None and not duplicate_sample.empty:
            st.dataframe(
                duplicate_sample,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info(
                "Duplicate row samples are captured live when cleaning raw "
                "or uploaded files. When loading from the pre-built SQLite "
                "database, duplicate rows have already been purged."
            )

    with tab_export:
        if filtered_df.empty:
            render_empty_state()
        else:
            valid_export = filtered_df[
                filtered_df["is_valid_sale"]
            ]

            c1, c2 = st.columns(2)

            with c1:
                st.download_button(
                    "Download Valid Sales CSV (Filtered)",
                    data=valid_export.head(
                        250_000
                    ).to_csv(index=False).encode("utf-8"),
                    file_name="retail_valid_sales_cleaned.csv",
                    mime="text/csv",
                )

                if len(valid_export) > 250_000:
                    st.caption(
                        "Browser download capped at 250,000 rows; "
                        "use setup_database.py for full local CSV export."
                    )

            with c2:
                st.download_button(
                    "Download Full Audited Transactions CSV (Filtered)",
                    data=filtered_df.head(
                        250_000
                    ).to_csv(index=False).encode("utf-8"),
                    file_name="retail_transactions_audited.csv",
                    mime="text/csv",
                )


def render_sql_explorer(active_db_path: Path) -> None:
    """Section G: SQL Explorer."""
    st.subheader("SQL Explorer (Read-Only Analytics Engine)")

    db = DatabaseManager(active_db_path)

    if not db.exists():
        st.error(
            f"SQLite database not found at `{active_db_path}`."
        )
        return

    with st.expander(
        "Database Schema & Table Counts",
        expanded=False,
    ):
        st.dataframe(
            db.get_table_overview(),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown(
            "**Available tables & views:** `transactions`, "
            "`valid_sales` (view), `products`, `customers`, "
            "`cleaning_audit`"
        )

    queries = discover_sql_queries()

    if not queries:
        st.warning("No .sql query files found in `sql/`.")
        return

    categories = ["All"] + sorted(
        {q.category for q in queries}
    )

    c1, c2 = st.columns([1, 2])

    selected_cat = c1.selectbox(
        "Filter Query Category",
        categories,
    )

    filtered_queries = [
        q
        for q in queries
        if selected_cat == "All" or q.category == selected_cat
    ]

    if not filtered_queries:
        st.warning("No SQL queries found in this category.")
        return

    query_labels = [
        f"[{q.category}] {q.title} ({q.filename})"
        for q in filtered_queries
    ]

    selected_idx = c2.selectbox(
        "Select Predefined SQL Query",
        range(len(query_labels)),
        format_func=lambda i: query_labels[i],
    )

    selected_meta = filtered_queries[selected_idx]

    st.info(
        f"**{selected_meta.title}:** {selected_meta.description}"
    )

    sql_input = st.text_area(
        "SQL Query Editor (Read-Only SELECT / WITH statements only)",
        value=selected_meta.sql_text,
        height=230,
        key=f"sql_editor_{selected_meta.id}",
    )

    c_run, c_limit = st.columns([1, 2])

    max_rows = c_limit.number_input(
        "Max Rows Returned",
        min_value=10,
        max_value=10_000,
        value=500,
        step=50,
    )

    run_clicked = c_run.button(
        "Run SQL Query",
        type="primary",
    )

    if run_clicked or "last_sql_result" not in st.session_state:
        try:
            with st.spinner("Executing SQL query..."):
                result_df, elapsed_ms = db.execute_readonly_query(
                    sql_input,
                    max_rows=int(max_rows),
                )

            st.session_state["last_sql_result"] = (
                result_df,
                elapsed_ms,
                selected_meta.filename,
            )

            st.session_state["last_sql_error"] = None

        except Exception as exc:
            st.session_state["last_sql_error"] = str(exc)

    if st.session_state.get("last_sql_error"):
        st.error(
            "SQL Validation / Execution Error: "
            f"{st.session_state['last_sql_error']}"
        )

    elif st.session_state.get("last_sql_result"):
        result_df, elapsed_ms, q_name = (
            st.session_state["last_sql_result"]
        )

        st.success(
            f"Executed in **{elapsed_ms:.2f} ms** | "
            f"Returned **{len(result_df):,}** row(s)."
        )

        if result_df.empty:
            st.info(
                "Query executed successfully and returned 0 rows."
            )
        else:
            st.dataframe(
                result_df,
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                "Export Query Results CSV",
                data=result_df.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name=f"{Path(q_name).stem}_results.csv",
                mime="text/csv",
            )


def render_upload_and_analyze(theme: str) -> None:
    """Section H: Excel & CSV Upload and Dynamic Analysis."""
    st.subheader("Upload & Analyze Custom Retail Datasets")

    st.markdown(
        "Upload any compatible `.xlsx` or `.csv` transaction dataset. "
        f"Required fields (flexible header names supported): "
        f"`{', '.join(REQUIRED_COLUMNS)}`."
    )

    uploaded_file = st.file_uploader(
        "Choose an Excel (.xlsx) or CSV (.csv) file",
        type=["xlsx", "csv"],
        accept_multiple_files=False,
    )

    if uploaded_file is None:
        st.info(
            "Upload a file above to preview raw records, validate schema, "
            "clean anomalies, and activate dynamic BI charts and SQL "
            "querying across every tab."
        )
        return

    try:
        with st.spinner(
            f"Loading and validating '{uploaded_file.name}'..."
        ):
            raw_df, meta = load_dataset(
                uploaded_file,
                filename=uploaded_file.name,
            )

    except DatasetValidationError as exc:
        st.error(f"Validation Failed: {exc}")
        return

    except Exception as exc:
        st.error(
            f"Unexpected error reading '{uploaded_file.name}': {exc}"
        )
        return

    if raw_df.empty:
        st.warning(
            "The uploaded file contains headers but zero transaction rows."
        )
        return

    st.success(
        f"Validated **{meta['filename']}** ({meta['format']}) — "
        f"**{meta['raw_rows']:,}** rows loaded from sheet(s): "
        f"{', '.join(meta['sheets'])}."
    )

    with st.expander(
        "Preview Raw Uploaded Data & Quality Profile",
        expanded=True,
    ):
        st.dataframe(
            raw_df.head(50),
            use_container_width=True,
            hide_index=True,
        )

        raw_profile = profile_raw_dataframe(raw_df)

        st.caption(
            f"Raw memory footprint: **{raw_profile['memory_mb']} MB** | "
            f"Exact duplicate rows detected: "
            f"**{raw_profile['duplicate_rows']:,}**"
        )

        st.dataframe(
            raw_profile["missing_df"],
            use_container_width=True,
            hide_index=True,
        )

    if st.button(
        "Clean & Activate Dataset in Dashboard",
        type="primary",
    ):
        with st.spinner(
            "Cleaning dataset and building temporary SQLite analytics engine..."
        ):
            cleaned_df, report, dup_sample = clean_retail_data(raw_df)

            temp_db_dir = Path(
                tempfile.mkdtemp(prefix="sql_detective_")
            )

            temp_db_path = temp_db_dir / "uploaded_analytics.db"

            db = DatabaseManager(temp_db_path)

            db.build_database(
                cleaned_df,
                report,
                source_name=uploaded_file.name,
            )

        st.session_state["uploaded_data"] = {
            "df": cleaned_df,
            "report": report,
            "dup_sample": dup_sample,
            "source_name": uploaded_file.name,
            "db_path": temp_db_path,
        }

        st.success(
            f"Dataset '{uploaded_file.name}' cleaned "
            f"({report.valid_sale_rows:,} valid sales) "
            "and activated across all dashboard sections, "
            "filters, and the SQL Explorer!"
        )

        st.rerun()

    if "uploaded_data" in st.session_state:
        up = st.session_state["uploaded_data"]
        up_df = up["df"]

        st.divider()

        st.markdown(
            f"#### Dynamic Summary for `{up['source_name']}`"
        )

        render_kpi_row(compute_kpis(up_df))

        c1, c2 = st.columns(2)

        monthly_up = compute_monthly_sales(up_df)
        geo_up = compute_geographic_analytics(up_df)

        with c1:
            if not monthly_up.empty:
                st.plotly_chart(
                    plot_monthly_revenue_trend(
                        monthly_up,
                        theme=theme,
                    ),
                    use_container_width=True,
                )

        with c2:
            if not geo_up.empty:
                st.plotly_chart(
                    plot_country_revenue_bar(
                        geo_up,
                        top_n=10,
                        theme=theme,
                    ),
                    use_container_width=True,
                )

        st.download_button(
            "Download Cleaned Uploaded Dataset (CSV)",
            data=up_df[
                up_df["is_valid_sale"]
            ].to_csv(index=False).encode("utf-8"),
            file_name=(
                f"cleaned_{Path(up['source_name']).stem}.csv"
            ),
            mime="text/csv",
        )


def main() -> None:
    """Run the Streamlit application."""
    st.sidebar.title("🔎 SQL Detective")
    st.sidebar.caption("Retail Sales Analytics Platform")

    theme = st.sidebar.radio(
        "Theme",
        ["Light", "Dark"],
        horizontal=True,
    )

    inject_theme_css(theme)

    # Load the active dataset.
    if "uploaded_data" in st.session_state:
        up = st.session_state["uploaded_data"]

        df = up["df"]
        report = up["report"]
        dup_sample = up["dup_sample"]
        source_name = f"Uploaded: {up['source_name']}"
        active_db_path = up["db_path"]

        st.sidebar.success(f"Active: {source_name}")

        if st.sidebar.button("Reset to Default Dataset"):
            del st.session_state["uploaded_data"]
            st.rerun()

    else:
        db_mtime = (
            DATABASE_PATH.stat().st_mtime
            if DATABASE_PATH.exists()
            else 0.0
        )

        try:
            with st.spinner(
                "Loading Retail Analytics Platform..."
            ):
                df, report, source_name = load_default_platform_data(
                    db_mtime
                )

        except Exception as exc:
            st.error(
                f"Unable to initialize retail database: {exc}"
            )
            st.stop()

        dup_sample = None
        active_db_path = DATABASE_PATH

        st.sidebar.info(f"Source: {source_name}")

        # Offer full UCI dataset download when running in sample mode.
        if "(sample)" in source_name:
            if st.sidebar.button(
                "Download Full ~1M UCI Dataset"
            ):
                try:
                    with st.spinner(
                        "Downloading & indexing full UCI Online Retail II (~45 MB)..."
                    ):
                        raw_path = download_uci_dataset()
                        raw_df, _ = load_dataset(raw_path)

                        cleaned_df, new_report, _ = clean_retail_data(
                            raw_df
                        )

                        DatabaseManager(
                            DATABASE_PATH
                        ).build_database(
                            cleaned_df,
                            new_report,
                            source_name=f"{raw_path.name} (full)",
                        )

                    st.cache_data.clear()
                    st.rerun()

                except Exception as exc:
                    st.sidebar.error(
                        f"Download failed: {exc}"
                    )

    section = st.sidebar.radio(
        "Navigation",
        [
            "Executive Overview",
            "Sales Analytics",
            "Product Analytics",
            "Customer Analytics",
            "Geographic Analytics",
            "Data Explorer",
            "SQL Explorer",
            "Upload & Analyze",
        ],
    )

    st.sidebar.divider()
    st.sidebar.subheader("Global Filters")

    if not df.empty:
        min_date = df["InvoiceDate"].min().date()
        max_date = df["InvoiceDate"].max().date()

        date_selection = st.sidebar.date_input(
            "Order Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )

        start_d = (
            date_selection[0]
            if isinstance(date_selection, (list, tuple))
            and len(date_selection) >= 1
            else min_date
        )

        end_d = (
            date_selection[1]
            if isinstance(date_selection, (list, tuple))
            and len(date_selection) == 2
            else start_d
        )

        all_countries = sorted(
            df["Country"].dropna().astype(str).unique().tolist()
        )

        selected_countries = st.sidebar.multiselect(
            "Countries",
            options=all_countries,
            default=[],
        )

        top_product_options = (
            df[df["is_valid_sale"]]
            .groupby("Description")["Revenue"]
            .sum()
            .sort_values(ascending=False)
            .head(200)
            .index.astype(str)
            .tolist()
        )

        selected_products = st.sidebar.multiselect(
            "Products (Top 200 by Revenue)",
            options=top_product_options,
            default=[],
        )

        customer_input = st.sidebar.text_input(
            "Customer IDs (comma-separated)",
            placeholder="e.g. 17850, 13047",
        )

        selected_customers = [
            c.strip()
            for c in customer_input.split(",")
            if c.strip()
        ] or None

        exclude_service = st.sidebar.checkbox(
            "Exclude non-merchandise fees (POST, M, DOT)",
            value=False,
        )

        filtered_df = apply_dashboard_filters(
            df,
            start_date=pd.Timestamp(start_d),
            end_date=pd.Timestamp(end_d),
            countries=selected_countries or None,
            products=selected_products or None,
            customers=selected_customers,
            exclude_service_items=exclude_service,
        )

    else:
        filtered_df = df

    st.sidebar.divider()

    st.sidebar.caption(
        f"Filtered records: **{len(filtered_df):,}** / "
        f"**{len(df):,}**\n\n"
        f"Window: **{report.date_min[:10] if report.date_min else 'N/A'}** "
        f"to **{report.date_max[:10] if report.date_max else 'N/A'}**"
    )

    st.markdown(
        f"""
        <div class="bi-header-banner">
            <h4>SQL Detective — Retail Sales Analytics Platform</h4>
            <p>
                Interactive Business Intelligence on Online Retail II
                & Custom Transaction Datasets |
                Active Source: <b>{source_name}</b>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if section == "Executive Overview":
        render_executive_overview(filtered_df, theme)

    elif section == "Sales Analytics":
        render_sales_analytics(filtered_df, theme)

    elif section == "Product Analytics":
        render_product_analytics(filtered_df, theme)

    elif section == "Customer Analytics":
        render_customer_analytics(filtered_df, theme)

    elif section == "Geographic Analytics":
        render_geographic_analytics(filtered_df, theme)

    elif section == "Data Explorer":
        render_data_explorer(
            filtered_df,
            report,
            dup_sample,
        )

    elif section == "SQL Explorer":
        render_sql_explorer(active_db_path)

    elif section == "Upload & Analyze":
        render_upload_and_analyze(theme)


if __name__ == "__main__":
    main()
