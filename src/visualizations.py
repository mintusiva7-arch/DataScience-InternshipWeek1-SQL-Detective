"""Interactive Plotly visualizations with adaptive Light and Dark theme styling."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PALETTE = [
    "#2563EB",  # Cobalt Blue
    "#0EA5E9",  # Sky
    "#10B981",  # Emerald
    "#F59E0B",  # Amber
    "#8B5CF6",  # Violet
    "#EC4899",  # Rose
    "#64748B",  # Slate
]


def _apply_theme(fig: go.Figure, theme: str = "Light", height: int = 380) -> go.Figure:
    """Apply consistent business intelligence typography, margins, and colors."""
    is_dark = theme.lower() == "dark"
    template = "plotly_dark" if is_dark else "plotly_white"
    font_color = "#E2E8F0" if is_dark else "#0F172A"
    grid_color = "rgba(148, 163, 184, 0.16)" if is_dark else "rgba(15, 23, 42, 0.08)"

    fig.update_layout(
        template=template,
        height=height,
        margin=dict(l=16, r=16, t=48, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=font_color),
        title=dict(font=dict(size=15, color=font_color), x=0.01),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified" if len(fig.data) > 0 and fig.data[0].type in {"scatter", "bar"} else "closest",
    )
    fig.update_xaxes(showgrid=False, linecolor=grid_color)
    fig.update_yaxes(gridcolor=grid_color, zerolinecolor=grid_color)
    return fig


def plot_monthly_revenue_trend(monthly_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Dual-axis Monthly Revenue (bars/area) and Orders (line) chart."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=monthly_df["invoice_month"],
            y=monthly_df["revenue"],
            name="Revenue (£)",
            marker_color="#2563EB",
            opacity=0.88,
            hovertemplate="Month: %{x}<br>Revenue: £%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["invoice_month"],
            y=monthly_df["orders"],
            name="Orders",
            mode="lines+markers",
            line=dict(color="#10B981", width=2.5),
            marker=dict(size=6),
            hovertemplate="Month: %{x}<br>Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_layout(title="Monthly Revenue & Order Volume")
    fig.update_yaxes(title_text="Revenue (£)", secondary_y=False)
    fig.update_yaxes(title_text="Orders", secondary_y=True, showgrid=False)
    return _apply_theme(fig, theme=theme, height=400)


def plot_mom_growth(monthly_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Bar chart showing Month-over-Month revenue growth percentage."""
    plot_df = monthly_df.dropna(subset=["mom_growth_pct"]).copy()
    colors = ["#10B981" if v >= 0 else "#EF4444" for v in plot_df["mom_growth_pct"]]
    fig = go.Figure(
        go.Bar(
            x=plot_df["invoice_month"],
            y=plot_df["mom_growth_pct"],
            marker_color=colors,
            hovertemplate="Month: %{x}<br>MoM Growth: %{y:.2f}%<extra></extra>",
        )
    )
    fig.update_layout(title="Month-over-Month Revenue Growth (%)", yaxis_title="Growth (%)")
    return _apply_theme(fig, theme=theme, height=360)


def plot_daily_sales_trend(daily_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Daily revenue line chart overlaid with a 7-day rolling average."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["revenue"],
            name="Daily Revenue",
            mode="lines",
            line=dict(color="rgba(37, 99, 235, 0.35)", width=1.4),
            hovertemplate="Date: %{x}<br>Revenue: £%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["rolling_7d_avg"],
            name="7-Day Moving Avg",
            mode="lines",
            line=dict(color="#F59E0B", width=2.6),
            hovertemplate="Date: %{x}<br>7-Day Avg: £%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(title="Daily Revenue & 7-Day Rolling Average", yaxis_title="Revenue (£)")
    return _apply_theme(fig, theme=theme, height=380)


def plot_top_products_bar(
    prod_df: pd.DataFrame,
    metric: str = "revenue",
    title: str = "Top Products",
    theme: str = "Light",
) -> go.Figure:
    """Horizontal bar chart for top products by revenue or units sold."""
    plot_df = prod_df.copy()
    plot_df["label"] = (
        plot_df["Description"].str.slice(0, 38) + " (" + plot_df["StockCode"] + ")"
    )
    color = "#2563EB" if metric == "revenue" else "#0EA5E9"
    x_title = "Revenue (£)" if metric == "revenue" else "Units Sold"

    fig = px.bar(
        plot_df,
        x=metric,
        y="label",
        orientation="h",
        title=title,
        labels={"label": "", metric: x_title},
        color_discrete_sequence=[color],
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return _apply_theme(fig, theme=theme, height=400)


def plot_country_revenue_bar(geo_df: pd.DataFrame, top_n: int = 12, theme: str = "Light") -> go.Figure:
    """Horizontal bar chart of top revenue-generating countries."""
    top_geo = geo_df.head(top_n).copy()
    fig = px.bar(
        top_geo,
        x="revenue",
        y="Country",
        orientation="h",
        title=f"Top {min(top_n, len(top_geo))} Countries by Revenue",
        labels={"Country": "", "revenue": "Revenue (£)"},
        text="revenue_share_pct",
        color_discrete_sequence=["#2563EB"],
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return _apply_theme(fig, theme=theme, height=400)


def plot_country_choropleth(geo_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Interactive world map visualizing revenue by country."""
    map_df = geo_df.groupby("map_country", as_index=False).agg(
        revenue=("revenue", "sum"),
        orders=("orders", "sum"),
        customers=("customers", "sum"),
    )
    fig = px.choropleth(
        map_df,
        locations="map_country",
        locationmode="country names",
        color="revenue",
        hover_name="map_country",
        hover_data={"orders": ":,", "customers": ":,", "revenue": ":,.2f"},
        color_continuous_scale="Blues",
        title="Global Revenue Distribution",
    )
    fig.update_geos(
        showframe=False,
        showcoastlines=True,
        coastlinecolor="rgba(148,163,184,0.4)",
        bgcolor="rgba(0,0,0,0)",
    )
    return _apply_theme(fig, theme=theme, height=440)


def plot_repeat_vs_onetime(repeat_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Donut chart comparing customer share vs revenue share for Repeat vs One-Time buyers."""
    fig = make_subplots(
        rows=1,
        cols=2,
        specs=[[{"type": "domain"}, {"type": "domain"}]],
        subplot_titles=("Customer Share", "Revenue Share"),
    )
    fig.add_trace(
        go.Pie(
            labels=repeat_df["customer_type"],
            values=repeat_df["customers"],
            hole=0.52,
            marker_colors=["#10B981", "#64748B"],
            name="Customers",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Pie(
            labels=repeat_df["customer_type"],
            values=repeat_df["total_revenue"],
            hole=0.52,
            marker_colors=["#2563EB", "#94A3B8"],
            name="Revenue",
        ),
        row=1,
        col=2,
    )
    fig.update_layout(title="Repeat vs. One-Time Customers")
    return _apply_theme(fig, theme=theme, height=360)


def plot_purchase_frequency(freq_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Bar chart of customer purchase frequency distribution."""
    fig = px.bar(
        freq_df,
        x="bucket",
        y="customer_count",
        title="Customer Purchase Frequency Distribution",
        labels={"bucket": "Orders Placed", "customer_count": "Customers"},
        color_discrete_sequence=["#8B5CF6"],
    )
    return _apply_theme(fig, theme=theme, height=360)


def plot_rfm_segments(rfm_seg_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Bar chart of RFM customer segments sized by revenue and annotated by customer count."""
    fig = px.bar(
        rfm_seg_df,
        x="segment",
        y="total_revenue",
        color="segment",
        text="customers",
        title="RFM Customer Segmentation (Revenue & Headcount)",
        labels={"segment": "Segment", "total_revenue": "Total Revenue (£)"},
        color_discrete_sequence=PALETTE,
    )
    fig.update_traces(texttemplate="%{text:,} accts", textposition="outside")
    fig.update_layout(showlegend=False)
    return _apply_theme(fig, theme=theme, height=380)


def plot_customer_growth(growth_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Stacked bar chart of monthly new vs returning customers."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=growth_df["invoice_month"],
            y=growth_df["new_customers"],
            name="New Customers",
            marker_color="#10B981",
        )
    )
    fig.add_trace(
        go.Bar(
            x=growth_df["invoice_month"],
            y=growth_df["returning_customers"],
            name="Returning Customers",
            marker_color="#2563EB",
        )
    )
    fig.update_layout(
        barmode="stack",
        title="Monthly Customer Acquisition & Retention",
        yaxis_title="Active Customers",
    )
    return _apply_theme(fig, theme=theme, height=380)


def plot_cancellation_trend(cancel_df: pd.DataFrame, theme: str = "Light") -> go.Figure:
    """Monthly cancellation rate (%) and reversed revenue."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=cancel_df["invoice_month"],
            y=cancel_df["lost_revenue"],
            name="Reversed Value (£)",
            marker_color="#EF4444",
            opacity=0.75,
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=cancel_df["invoice_month"],
            y=cancel_df["cancellation_rate_pct"],
            name="Cancellation Rate (%)",
            mode="lines+markers",
            line=dict(color="#F59E0B", width=2.4),
        ),
        secondary_y=True,
    )
    fig.update_layout(title="Monthly Cancellations & Reversed Revenue")
    fig.update_yaxes(title_text="Reversed Value (£)", secondary_y=False)
    fig.update_yaxes(title_text="Cancellation Rate (%)", secondary_y=True, showgrid=False)
    return _apply_theme(fig, theme=theme, height=360)
