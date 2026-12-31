"""Business intelligence calculations, RFM segmentation, and SQL query registry."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils import COUNTRY_PLOTLY_MAP, SQL_DIR


@dataclass
class SqlQueryMeta:
    """Metadata for a predefined SQL analysis file."""

    id: str
    category: str
    filename: str
    title: str
    description: str
    path: Path
    sql_text: str


def apply_dashboard_filters(
    df: pd.DataFrame,
    start_date: pd.Timestamp | None = None,
    end_date: pd.Timestamp | None = None,
    countries: list[str] | None = None,
    products: list[str] | None = None,
    customers: list[str] | None = None,
    exclude_service_items: bool = False,
) -> pd.DataFrame:
    """Filter transaction DataFrame consistently across all dashboard sections."""
    if df.empty:
        return df

    mask = pd.Series(True, index=df.index)

    if start_date is not None:
        mask &= df["InvoiceDate"] >= pd.Timestamp(start_date)
    if end_date is not None:
        end_inclusive = pd.Timestamp(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        mask &= df["InvoiceDate"] <= end_inclusive
    if countries:
        mask &= df["Country"].isin(countries)
    if products:
        mask &= df["Description"].isin(products)
    if customers:
        mask &= df["Customer ID"].isin(customers)
    if exclude_service_items and "is_service_item" in df.columns:
        mask &= ~df["is_service_item"].astype(bool)

    return df.loc[mask]


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute core retail KPIs from filtered transactions."""
    if df.empty:
        return {
            "total_revenue": 0.0,
            "total_orders": 0,
            "unique_customers": 0,
            "products_sold": 0,
            "average_order_value": 0.0,
            "unique_skus": 0,
            "cancelled_orders": 0,
            "cancellation_rate": 0.0,
            "cancelled_revenue": 0.0,
        }

    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    cancelled = df[df["is_cancelled"]] if "is_cancelled" in df.columns else df.iloc[0:0]

    total_revenue = float(valid["Revenue"].sum()) if not valid.empty else 0.0
    total_orders = int(valid["Invoice"].nunique()) if not valid.empty else 0
    unique_customers = (
        int(valid["Customer ID"].dropna().nunique()) if not valid.empty else 0
    )
    products_sold = int(valid["Quantity"].sum()) if not valid.empty else 0
    unique_skus = int(valid["StockCode"].nunique()) if not valid.empty else 0
    aov = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0

    cancelled_orders = int(cancelled["Invoice"].nunique()) if not cancelled.empty else 0
    total_invoices = total_orders + cancelled_orders
    cancellation_rate = (
        round((cancelled_orders / total_invoices) * 100, 2) if total_invoices > 0 else 0.0
    )
    cancelled_revenue = float(cancelled["Revenue"].sum()) if not cancelled.empty else 0.0

    return {
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "unique_customers": unique_customers,
        "products_sold": products_sold,
        "average_order_value": aov,
        "unique_skus": unique_skus,
        "cancelled_orders": cancelled_orders,
        "cancellation_rate": cancellation_rate,
        "cancelled_revenue": round(cancelled_revenue, 2),
    }


def compute_monthly_sales(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly revenue, orders, active customers, and MoM growth."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    if valid.empty:
        return pd.DataFrame(
            columns=["invoice_month", "revenue", "orders", "customers", "units_sold", "mom_growth_pct"]
        )

    monthly = (
        valid.groupby("invoice_month", as_index=False, observed=True)
        .agg(
            revenue=("Revenue", "sum"),
            orders=("Invoice", "nunique"),
            customers=("Customer ID", "nunique"),
            units_sold=("Quantity", "sum"),
        )
        .sort_values("invoice_month")
    )
    monthly["invoice_month"] = monthly["invoice_month"].astype(str)
    monthly["revenue"] = monthly["revenue"].round(2)
    monthly["mom_growth_pct"] = (monthly["revenue"].pct_change() * 100).round(2)
    return monthly


def compute_daily_sales(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily revenue and 7-day rolling moving average."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    if valid.empty:
        return pd.DataFrame(columns=["date", "revenue", "orders", "rolling_7d_avg"])

    daily = (
        valid.assign(date=valid["InvoiceDate"].dt.date)
        .groupby("date", as_index=False)
        .agg(revenue=("Revenue", "sum"), orders=("Invoice", "nunique"))
        .sort_values("date")
    )
    daily["revenue"] = daily["revenue"].round(2)
    daily["rolling_7d_avg"] = daily["revenue"].rolling(window=7, min_periods=1).mean().round(2)
    return daily


def compute_yearly_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Compare annual revenue, order count, customer reach, and AOV."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    if valid.empty:
        return pd.DataFrame(
            columns=["invoice_year", "revenue", "orders", "customers", "units_sold", "avg_order_value"]
        )

    yearly = (
        valid.groupby("invoice_year", as_index=False)
        .agg(
            revenue=("Revenue", "sum"),
            orders=("Invoice", "nunique"),
            customers=("Customer ID", "nunique"),
            units_sold=("Quantity", "sum"),
        )
        .sort_values("invoice_year")
    )
    yearly["revenue"] = yearly["revenue"].round(2)
    yearly["avg_order_value"] = (yearly["revenue"] / yearly["orders"].replace(0, np.nan)).round(2)
    return yearly


def compute_product_performance(df: pd.DataFrame, top_n: int = 10) -> dict[str, pd.DataFrame]:
    """Compute top-selling, top-revenue, low-performing, and negative/zero product tables."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df

    if df.empty:
        empty = pd.DataFrame(
            columns=["StockCode", "Description", "units_sold", "revenue", "orders", "avg_price"]
        )
        return {
            "top_by_quantity": empty,
            "top_by_revenue": empty,
            "low_performing": empty,
            "all_products": empty,
        }

    if valid.empty:
        all_products = pd.DataFrame(
            columns=["StockCode", "Description", "units_sold", "revenue", "orders", "avg_price"]
        )
    else:
        all_products = (
            valid.groupby(["StockCode", "Description"], as_index=False)
            .agg(
                units_sold=("Quantity", "sum"),
                revenue=("Revenue", "sum"),
                orders=("Invoice", "nunique"),
                avg_price=("Price", "mean"),
            )
        )
        all_products["revenue"] = all_products["revenue"].round(2)
        all_products["avg_price"] = all_products["avg_price"].round(2)

    top_by_quantity = all_products.sort_values("units_sold", ascending=False).head(top_n)
    top_by_revenue = all_products.sort_values("revenue", ascending=False).head(top_n)

    # Identify products with negative or zero net quantity across all deduplicated transactions.
    net_products = (
        df.groupby(["StockCode", "Description"], as_index=False)
        .agg(
            net_quantity=("Quantity", "sum"),
            net_revenue=("Revenue", "sum"),
            tx_count=("Invoice", "nunique"),
        )
    )
    low_performing = (
        net_products[net_products["net_quantity"] <= 0]
        .sort_values(["net_quantity", "net_revenue"], ascending=[True, True])
        .head(25)
    )
    if low_performing.empty and not all_products.empty:
        low_performing = all_products.sort_values("revenue", ascending=True).head(top_n)

    return {
        "top_by_quantity": top_by_quantity,
        "top_by_revenue": top_by_revenue,
        "low_performing": low_performing,
        "all_products": all_products,
    }


def compute_customer_analytics(df: pd.DataFrame, top_n: int = 10) -> dict:
    """Compute top customers, repeat vs one-time breakdown, frequency, and RFM segments."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    identified = valid[valid["Customer ID"].notna()] if not valid.empty else valid

    if identified.empty:
        return {
            "top_customers": pd.DataFrame(),
            "repeat_summary": pd.DataFrame(),
            "frequency_dist": pd.DataFrame(),
            "rfm": pd.DataFrame(),
            "rfm_segments": pd.DataFrame(),
        }

    ref_date = identified["InvoiceDate"].max() + pd.Timedelta(days=1)

    cust = (
        identified.groupby("Customer ID", as_index=False)
        .agg(
            country=("Country", "first"),
            last_purchase=("InvoiceDate", "max"),
            frequency=("Invoice", "nunique"),
            monetary=("Revenue", "sum"),
            units_purchased=("Quantity", "sum"),
        )
    )
    cust["recency"] = (ref_date - cust["last_purchase"]).dt.days.astype(int)
    cust["monetary"] = cust["monetary"].round(2)
    cust["avg_order_value"] = (cust["monetary"] / cust["frequency"]).round(2)
    cust["customer_type"] = np.where(cust["frequency"] > 1, "Repeat", "One-Time")

    top_customers = cust.sort_values("monetary", ascending=False).head(top_n)

    repeat_summary = (
        cust.groupby("customer_type", as_index=False)
        .agg(
            customers=("Customer ID", "count"),
            total_revenue=("monetary", "sum"),
            total_orders=("frequency", "sum"),
        )
    )
    repeat_summary["total_revenue"] = repeat_summary["total_revenue"].round(2)
    total_cust_rev = repeat_summary["total_revenue"].sum()
    repeat_summary["revenue_share_pct"] = (
        (repeat_summary["total_revenue"] / total_cust_rev) * 100
        if total_cust_rev > 0
        else 0.0
    ).round(2)

    # Frequency distribution capped at 10+ for readability.
    freq_bucket = np.where(cust["frequency"] >= 10, "10+ orders", cust["frequency"].astype(str) + " orders")
    freq_bucket = np.where(cust["frequency"] == 1, "1 order", freq_bucket)
    frequency_dist = (
        pd.DataFrame({"bucket": freq_bucket, "frequency": cust["frequency"]})
        .groupby("bucket", as_index=False)
        .agg(customer_count=("frequency", "count"), sort_key=("frequency", "min"))
        .sort_values("sort_key")
        .drop(columns=["sort_key"])
    )

    # RFM scoring (rank-based quartiles to handle tied values cleanly on any dataset size).
    rfm = cust.copy()
    if len(rfm) >= 4:
        rfm["R_score"] = pd.qcut(
            rfm["recency"].rank(method="first", ascending=False), q=4, labels=[1, 2, 3, 4]
        ).astype(int)
        rfm["F_score"] = pd.qcut(
            rfm["frequency"].rank(method="first", ascending=True), q=4, labels=[1, 2, 3, 4]
        ).astype(int)
        rfm["M_score"] = pd.qcut(
            rfm["monetary"].rank(method="first", ascending=True), q=4, labels=[1, 2, 3, 4]
        ).astype(int)
    else:
        rfm["R_score"] = 2
        rfm["F_score"] = 2
        rfm["M_score"] = 2

    rfm["RFM_score"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

    def _assign_segment(row: pd.Series) -> str:
        r, f, m = row["R_score"], row["F_score"], row["M_score"]
        if r >= 4 and f >= 3 and m >= 3:
            return "Champions"
        if f >= 3 and m >= 3:
            return "Loyal Customers"
        if r >= 3 and f >= 2:
            return "Potential Loyalists"
        if r >= 3 and f == 1:
            return "Recent Customers"
        if r <= 2 and f >= 3:
            return "At Risk"
        return "Hibernating"

    rfm["segment"] = rfm.apply(_assign_segment, axis=1)

    rfm_segments = (
        rfm.groupby("segment", as_index=False)
        .agg(
            customers=("Customer ID", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    rfm_segments["avg_recency"] = rfm_segments["avg_recency"].round(1)
    rfm_segments["avg_frequency"] = rfm_segments["avg_frequency"].round(1)
    rfm_segments["total_revenue"] = rfm_segments["total_revenue"].round(2)

    return {
        "top_customers": top_customers,
        "repeat_summary": repeat_summary,
        "frequency_dist": frequency_dist,
        "rfm": rfm,
        "rfm_segments": rfm_segments,
    }


def compute_geographic_analytics(df: pd.DataFrame) -> pd.DataFrame:
    """Compute country-level revenue, order volume, customer count, and share %."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    if valid.empty:
        return pd.DataFrame(
            columns=[
                "Country",
                "map_country",
                "revenue",
                "orders",
                "customers",
                "units_sold",
                "revenue_share_pct",
            ]
        )

    geo = (
        valid.groupby("Country", as_index=False, observed=True)
        .agg(
            revenue=("Revenue", "sum"),
            orders=("Invoice", "nunique"),
            customers=("Customer ID", "nunique"),
            units_sold=("Quantity", "sum"),
        )
        .sort_values("revenue", ascending=False)
    )
    geo["Country"] = geo["Country"].astype(str)
    geo["revenue"] = geo["revenue"].round(2)
    total_rev = geo["revenue"].sum()
    geo["revenue_share_pct"] = (
        ((geo["revenue"] / total_rev) * 100).round(2) if total_rev > 0 else 0.0
    )
    geo["map_country"] = geo["Country"].replace(COUNTRY_PLOTLY_MAP)
    return geo


def compute_monthly_customer_growth(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly new vs returning active identified customers."""
    valid = df[df["is_valid_sale"]] if "is_valid_sale" in df.columns else df
    identified = valid[valid["Customer ID"].notna()] if not valid.empty else valid
    if identified.empty:
        return pd.DataFrame(
            columns=["invoice_month", "new_customers", "returning_customers", "active_customers"]
        )

    identified = identified.copy()
    identified["invoice_month"] = identified["invoice_month"].astype(str)
    first_month = (
        identified.groupby("Customer ID")["invoice_month"].min().rename("first_month")
    )
    merged = identified[["Customer ID", "invoice_month"]].drop_duplicates().join(
        first_month, on="Customer ID"
    )
    merged["is_new"] = merged["invoice_month"] == merged["first_month"]

    monthly = (
        merged.groupby("invoice_month", as_index=False, observed=True)
        .agg(
            active_customers=("Customer ID", "nunique"),
            new_customers=("is_new", "sum"),
        )
        .sort_values("invoice_month")
    )
    monthly["invoice_month"] = monthly["invoice_month"].astype(str)
    monthly["new_customers"] = monthly["new_customers"].astype(int)
    monthly["returning_customers"] = (
        monthly["active_customers"] - monthly["new_customers"]
    ).astype(int)
    return monthly


def compute_cancellation_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly cancellation volume and lost revenue."""
    if df.empty or "is_cancelled" not in df.columns:
        return pd.DataFrame(
            columns=["invoice_month", "cancelled_invoices", "total_invoices", "cancellation_rate_pct", "lost_revenue"]
        )

    monthly_all = (
        df.groupby("invoice_month", as_index=False, observed=True)
        .agg(total_invoices=("Invoice", "nunique"))
    )
    monthly_all["invoice_month"] = monthly_all["invoice_month"].astype(str)
    cancelled = df[df["is_cancelled"]]
    if cancelled.empty:
        monthly_all["cancelled_invoices"] = 0
        monthly_all["cancellation_rate_pct"] = 0.0
        monthly_all["lost_revenue"] = 0.0
        return monthly_all.sort_values("invoice_month")

    monthly_cancel = (
        cancelled.groupby("invoice_month", as_index=False, observed=True)
        .agg(
            cancelled_invoices=("Invoice", "nunique"),
            lost_revenue=("Revenue", "sum"),
        )
    )
    monthly_cancel["invoice_month"] = monthly_cancel["invoice_month"].astype(str)
    merged = monthly_all.merge(monthly_cancel, on="invoice_month", how="left").fillna(
        {"cancelled_invoices": 0, "lost_revenue": 0.0}
    )
    merged["cancelled_invoices"] = merged["cancelled_invoices"].astype(int)
    merged["lost_revenue"] = merged["lost_revenue"].abs().round(2)
    merged["cancellation_rate_pct"] = (
        (merged["cancelled_invoices"] / merged["total_invoices"].replace(0, np.nan)) * 100
    ).round(2)
    return merged.sort_values("invoice_month")


def generate_executive_insights(df: pd.DataFrame) -> list[str]:
    """Generate factual data-driven bullet insights from the active dataset."""
    if df.empty:
        return ["No records match the current filter selection."]

    kpis = compute_kpis(df)
    geo = compute_geographic_analytics(df)
    products = compute_product_performance(df, top_n=1)
    customers = compute_customer_analytics(df, top_n=1)

    insights: list[str] = [
        (
            f"Valid merchandise and transaction revenue totals £{kpis['total_revenue']:,.2f} "
            f"across {kpis['total_orders']:,} orders and {kpis['products_sold']:,} units sold "
            f"(Average Order Value: £{kpis['average_order_value']:,.2f})."
        )
    ]

    if not geo.empty:
        top_country = geo.iloc[0]
        insights.append(
            f"{top_country['Country']} is the largest market, generating "
            f"£{top_country['revenue']:,.2f} ({top_country['revenue_share_pct']:.1f}% of total revenue)."
        )

    if not products["top_by_revenue"].empty:
        top_prod = products["top_by_revenue"].iloc[0]
        insights.append(
            f"Top revenue-generating item is '{top_prod['Description']}' "
            f"({top_prod['StockCode']}) with £{top_prod['revenue']:,.2f} across "
            f"{int(top_prod['units_sold']):,} units."
        )

    if not customers["repeat_summary"].empty:
        repeat_df = customers["repeat_summary"]
        repeat_row = repeat_df[repeat_df["customer_type"] == "Repeat"]
        if not repeat_row.empty:
            r = repeat_row.iloc[0]
            insights.append(
                f"Repeat customers ({int(r['customers']):,} accounts) drive "
                f"{r['revenue_share_pct']:.1f}% of identified-customer revenue."
            )

    if kpis["cancelled_orders"] > 0:
        insights.append(
            f"{kpis['cancelled_orders']:,} cancelled invoices were detected "
            f"({kpis['cancellation_rate']:.2f}% order cancellation rate), representing "
            f"£{abs(kpis['cancelled_revenue']):,.2f} in reversed value."
        )

    return insights


def discover_sql_queries(sql_root: Path = SQL_DIR) -> list[SqlQueryMeta]:
    """Scan sql/ subdirectories and parse metadata from SQL header comments."""
    if not sql_root.exists():
        return []

    queries: list[SqlQueryMeta] = []
    for path in sorted(sql_root.rglob("*.sql")):
        category = path.parent.name.replace("_", " ").title()
        sql_text = path.read_text(encoding="utf-8")
        lines = [line.strip() for line in sql_text.splitlines()]

        title = path.stem.replace("_", " ").title()
        description = "Analytical SQL query."
        for line in lines:
            if line.startswith("-- Title:"):
                title = line.replace("-- Title:", "").strip()
            elif line.startswith("-- Description:"):
                description = line.replace("-- Description:", "").strip()

        queries.append(
            SqlQueryMeta(
                id=f"{path.parent.name}/{path.name}",
                category=category,
                filename=path.name,
                title=title,
                description=description,
                path=path,
                sql_text=sql_text,
            )
        )
    return queries
