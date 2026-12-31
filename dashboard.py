
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_DIR = Path(__file__).parent
DB_PATH = PROJECT_DIR / "database" / "bookstore.db"

st.set_page_config(
    page_title="Bookstore Analytics",
    page_icon="📊",
    layout="wide"
)


@st.cache_data
def load_data():
    if not DB_PATH.exists():
        raise FileNotFoundError("Bookstore database not found.")

    with sqlite3.connect(DB_PATH) as connection:
        customers = pd.read_sql_query("SELECT * FROM customers", connection)
        books = pd.read_sql_query("SELECT * FROM books", connection)
        orders = pd.read_sql_query("SELECT * FROM orders", connection)
        order_items = pd.read_sql_query("SELECT * FROM order_items", connection)

    sales = (
        order_items
        .merge(orders, on="order_id")
        .merge(books, on="book_id")
        .merge(customers, on="customer_id")
    )

    sales["revenue"] = sales["quantity"] * sales["price"]
    sales["order_date"] = pd.to_datetime(sales["order_date"])

    return customers, books, orders, sales


st.title("📊 Bookstore Sales Analytics")
st.caption(
    "Interactive business intelligence dashboard powered by "
    "SQLite, Python, Pandas, Plotly and Streamlit."
)

try:
    customers, books, orders, sales = load_data()

    # Sidebar filters
    st.sidebar.title("Dashboard Filters")

    min_date = sales["order_date"].min().date()
    max_date = sales["order_date"].max().date()

    selected_dates = st.sidebar.date_input(
        "Select Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    categories = ["All"] + sorted(sales["category"].unique().tolist())

    selected_category = st.sidebar.selectbox(
        "Select Book Category",
        categories
    )

    filtered_sales = sales.copy()

    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
        filtered_sales = filtered_sales[
            filtered_sales["order_date"].dt.date.between(
                start_date, end_date
            )
        ]

    if selected_category != "All":
        filtered_sales = filtered_sales[
            filtered_sales["category"] == selected_category
        ]

    # Filtered overview
    total_revenue = filtered_sales["revenue"].sum()
    total_orders = filtered_sales["order_id"].nunique()
    total_customers = filtered_sales["customer_id"].nunique()
    total_books_sold = filtered_sales["quantity"].sum()

    st.subheader("Business Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Revenue", f"₹{total_revenue:,.0f}")
    col2.metric("Total Orders", f"{total_orders:,}")
    col3.metric("Active Customers", f"{total_customers:,}")
    col4.metric("Books Sold", f"{total_books_sold:,}")

    st.divider()

    # Category revenue
    left, right = st.columns(2)

    with left:
        st.subheader("Revenue by Category")

        category_sales = (
            filtered_sales.groupby("category", as_index=False)["revenue"]
            .sum()
            .sort_values("revenue", ascending=False)
        )

        if not category_sales.empty:
            fig = px.bar(
                category_sales,
                x="category",
                y="revenue",
                color="category",
                title="Category-wise Revenue",
                labels={
                    "category": "Category",
                    "revenue": "Revenue (₹)"
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No sales available for the selected filters.")

    # Top-selling books
    with right:
        st.subheader("Top-Selling Books")

        book_sales = (
            filtered_sales.groupby("title", as_index=False)["quantity"]
            .sum()
            .sort_values("quantity", ascending=False)
            .head(10)
        )

        if not book_sales.empty:
            fig = px.bar(
                book_sales,
                x="quantity",
                y="title",
                orientation="h",
                title="Books by Units Sold",
                labels={
                    "quantity": "Units Sold",
                    "title": "Book"
                }
            )
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No books found for the selected filters.")

    st.divider()

    # Customer spending
    left, right = st.columns(2)

    with left:
        st.subheader("Top Customers")

        customer_sales = (
            filtered_sales.groupby("customer_name", as_index=False)["revenue"]
            .sum()
            .sort_values("revenue", ascending=False)
        )

        st.dataframe(
            customer_sales.rename(columns={
                "customer_name": "Customer",
                "revenue": "Total Spending (₹)"
            }),
            use_container_width=True,
            hide_index=True
        )

    # Slow-moving inventory
    with right:
        st.subheader("Slow-Moving Inventory")

        if selected_category == "All":
            inventory_books = books.copy()
        else:
            inventory_books = books[
                books["category"] == selected_category
            ].copy()

        filtered_book_sales = (
            filtered_sales.groupby("book_id")["quantity"]
            .sum()
            .reset_index()
        )

        book_inventory = (
            inventory_books.merge(
                filtered_book_sales,
                on="book_id",
                how="left"
            )
            .fillna({"quantity": 0})
            .sort_values("quantity")
        )

        st.dataframe(
            book_inventory[["title", "category", "quantity"]]
            .rename(columns={
                "title": "Book",
                "category": "Category",
                "quantity": "Units Sold"
            }),
            use_container_width=True,
            hide_index=True
        )

    st.divider()

    # Monthly revenue trend
    st.subheader("Monthly Revenue Trend")

    if not filtered_sales.empty:
        monthly_sales = (
            filtered_sales.assign(
                month=filtered_sales["order_date"].dt.to_period("M").astype(str)
            )
            .groupby("month", as_index=False)["revenue"]
            .sum()
        )

        fig = px.line(
            monthly_sales,
            x="month",
            y="revenue",
            markers=True,
            title="Monthly Revenue",
            labels={
                "month": "Month",
                "revenue": "Revenue (₹)"
            }
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No monthly sales data available.")

    st.divider()

    # Business insights
    st.subheader("Business Insights")

    if not filtered_sales.empty:
        best_customer = customer_sales.iloc[0]
        best_category = category_sales.iloc[0]

        st.info(
            f"Highest-value customer: {best_customer['customer_name']} "
            f"with spending of ₹{best_customer['revenue']:,.0f}."
        )

        st.info(
            f"Best-performing category: {best_category['category']} "
            f"with revenue of ₹{best_category['revenue']:,.0f}."
        )

        unsold_books = book_inventory[book_inventory["quantity"] == 0]

        if not unsold_books.empty:
            titles = ", ".join(unsold_books["title"].tolist())
            st.warning(
                f"Books with zero sales in the selected period: {titles}. "
                "Consider reviewing pricing and promotional strategies."
            )
    else:
        st.warning("No sales found. Try changing the dashboard filters.")

    st.caption("Data source: Local SQLite bookstore database.")

except (FileNotFoundError, sqlite3.Error, pd.errors.DatabaseError) as error:
    st.error(f"Unable to load bookstore data: {error}")
