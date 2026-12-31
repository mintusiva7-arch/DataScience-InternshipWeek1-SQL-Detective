"""Unit tests for analytics calculations, filtering, and Plotly chart builders."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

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
    generate_executive_insights,
)
from src.data_cleaning import clean_retail_data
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


def _cleaned_sample() -> pd.DataFrame:
    raw = pd.DataFrame(
        [
            {"Invoice": "5001", "StockCode": "A1", "Description": "ITEM A", "Quantity": 5, "InvoiceDate": "2010-12-01 10:00:00", "Price": 10.0, "Customer ID": "C1", "Country": "United Kingdom"},
            {"Invoice": "5002", "StockCode": "A1", "Description": "ITEM A", "Quantity": 3, "InvoiceDate": "2011-01-05 11:00:00", "Price": 10.0, "Customer ID": "C1", "Country": "United Kingdom"},
            {"Invoice": "5003", "StockCode": "B2", "Description": "ITEM B", "Quantity": 2, "InvoiceDate": "2011-01-06 12:00:00", "Price": 25.0, "Customer ID": "C2", "Country": "Germany"},
            {"Invoice": "5004", "StockCode": "C3", "Description": "ITEM C", "Quantity": 4, "InvoiceDate": "2011-02-10 14:00:00", "Price": 5.0, "Customer ID": "C3", "Country": "EIRE"},
            {"Invoice": "5005", "StockCode": "D4", "Description": "ITEM D", "Quantity": 1, "InvoiceDate": "2011-03-11 15:00:00", "Price": 100.0, "Customer ID": "C4", "Country": "France"},
            {"Invoice": "C5006", "StockCode": "B2", "Description": "ITEM B", "Quantity": -1, "InvoiceDate": "2011-03-12 09:00:00", "Price": 25.0, "Customer ID": "C2", "Country": "Germany"},
        ]
    )
    cleaned, _, _ = clean_retail_data(raw)
    return cleaned


def test_analytics_metrics_and_filters() -> None:
    df = _cleaned_sample()
    kpis = compute_kpis(df)
    assert kpis["total_revenue"] == 250.00
    assert kpis["total_orders"] == 5
    assert kpis["unique_customers"] == 4
    assert kpis["products_sold"] == 15
    assert kpis["average_order_value"] == 50.00
    assert kpis["cancelled_orders"] == 1

    filtered = apply_dashboard_filters(df, countries=["Germany"])
    assert len(filtered) == 2
    assert compute_kpis(filtered)["total_revenue"] == 50.00

    empty_filtered = apply_dashboard_filters(df, countries=["NonExistentCountry"])
    assert empty_filtered.empty
    assert compute_kpis(empty_filtered)["total_revenue"] == 0.0

    insights = generate_executive_insights(df)
    assert len(insights) >= 4


def test_visualizations_render_light_and_dark() -> None:
    df = _cleaned_sample()
    monthly = compute_monthly_sales(df)
    daily = compute_daily_sales(df)
    yearly = compute_yearly_comparison(df)
    prods = compute_product_performance(df)
    cust = compute_customer_analytics(df)
    geo = compute_geographic_analytics(df)
    growth = compute_monthly_customer_growth(df)
    cancels = compute_cancellation_trends(df)

    assert len(yearly) == 2

    for theme in ("Light", "Dark"):
        figs = [
            plot_monthly_revenue_trend(monthly, theme=theme),
            plot_mom_growth(monthly, theme=theme),
            plot_daily_sales_trend(daily, theme=theme),
            plot_top_products_bar(prods["top_by_revenue"], metric="revenue", theme=theme),
            plot_country_revenue_bar(geo, theme=theme),
            plot_country_choropleth(geo, theme=theme),
            plot_repeat_vs_onetime(cust["repeat_summary"], theme=theme),
            plot_purchase_frequency(cust["frequency_dist"], theme=theme),
            plot_rfm_segments(cust["rfm_segments"], theme=theme),
            plot_customer_growth(growth, theme=theme),
            plot_cancellation_trend(cancels, theme=theme),
        ]
        for fig in figs:
            assert isinstance(fig, go.Figure)
