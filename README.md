# SQL Detective – Retail Sales Analytics Platform

An interactive, end-to-end **Retail Sales Business Intelligence & SQL Analytics Platform** built on the **Online Retail II** dataset from the UCI Machine Learning Repository (1,067,371 raw transactions across 2009–2011), with dynamic Excel (`.xlsx`) and CSV (`.csv`) dataset upload support.

**[Open Live Streamlit Dashboard](https://datascienceinternshipweek1-sql-detective-vssa3ogftkptqia3pjfv.streamlit.app/)**

---

## Project Overview

Originally built as a small bookstore SQLite exercise, **SQL Detective** has been transformed into a production-structured retail analytics application demonstrating:

- Streaming ingestion of large multi-sheet Excel workbooks (`1M+` rows) and chunked CSV uploads.
- Auditable data cleaning, deduplication, cancellation tracking, and revenue engineering in **Pandas**.
- Indexed relational storage and read-only analytical querying in **SQLite** (`database/analytics.db`).
- An 8-section interactive **Streamlit** + **Plotly** Business Intelligence dashboard featuring Executive KPIs, Sales/Product/Customer/Geographic analytics, RFM segmentation, a Data Quality Explorer, a live Read-Only SQL Explorer, and Custom Dataset Upload & Analysis.

---

## Key Features

- **Executive Overview**: KPI cards (Total Revenue, Total Orders, Unique Customers, Products Sold, Average Order Value), monthly revenue & order volume chart, top markets/products, and automated data-driven insights.
- **Sales Analytics**: Monthly revenue & Month-over-Month (MoM) growth %, daily sales with 7-day rolling moving average, yearly revenue comparison, and monthly cancellation impact.
- **Product Analytics**: Top-selling SKUs by units and revenue, negative/zero net-sales inventory diagnostics, SKU search, and CSV export.
- **Customer Analytics & RFM Segmentation**: Top customers, Repeat vs. One-Time customer breakdown, purchase frequency distribution, monthly new vs. returning customer acquisition, and Recency–Frequency–Monetary (`RFM`) segmentation (`Champions`, `Loyal Customers`, `Potential Loyalists`, `Recent Customers`, `At Risk`, `Hibernating`).
- **Geographic Analytics**: Interactive Plotly choropleth world map, country revenue & order leaderboards, and revenue share breakdown.
- **Data Explorer**: Filterable record browser, column selector, dtype inspector, missing value audit, duplicate record samples, and cleaned CSV downloads.
- **SQL Explorer**: Executes 18 modular SQL analytics scripts (or custom read-only `SELECT` / `WITH` queries) against a strict read-only SQLite connection (`?mode=ro`) with execution timing (`ms`) and CSV export.
- **Upload & Analyze**: Upload any compatible `.xlsx` or `.csv` transaction file, validate required columns (with flexible header aliases), inspect raw quality issues, clean dynamically, and explore across every dashboard section and SQL query.

---

## Technology Stack

- **Language**: Python 3.11
- **Data Engineering**: Pandas, OpenPyXL (streaming `read_only=True` workbook reader)
- **Analytical Database**: SQLite 3 (Python standard library, WAL bulk-load + indexed star/fact schema + read-only URI querying)
- **Visualization & UI**: Streamlit, Plotly Express & Graph Objects
- **Testing**: Pytest

---

## Dataset Source & Attribution

- **Dataset**: [Online Retail II — UCI Machine Learning Repository (ID: 502)](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- **Citation**: Chen, D. (2019). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D.
- **Coverage**: `1,067,371` raw line items across two worksheets (`Year 2009-2010`: `525,461` rows; `Year 2010-2011`: `541,910` rows) spanning `2009-12-01` to `2011-12-09`.
- **Cloud Startup Behavior**: The full ~45 MB Excel file (`data/raw/`) and generated `database/analytics.db` are excluded from Git. For instant startup on Streamlit Community Cloud, `data/sample/online_retail_sample.csv` (8,500 stratified real records) bootstraps automatically, and users can either upload their own files or click **Download Full ~1M UCI Dataset** in the sidebar.

---

## Architecture Choice: Pandas + SQLite

This project pairs **streaming Pandas ETL** with **SQLite (`database/analytics.db`)**:

1. **Memory-Bounded Ingestion**: Multi-sheet `.xlsx` files are streamed row-by-row in `50,000`-row batches via `openpyxl` (`read_only=True, data_only=True`), avoiding full-DOM XML memory spikes on 1M+ rows.
2. **Zero-Dependency Cloud Portability**: SQLite is built into Python's standard library, eliminating native C++ wheel compatibility risks on Streamlit Community Cloud while natively supporting CTEs, subqueries, and SQL window functions (`RANK`, `DENSE_RANK`, `NTILE`, `LAG`, `SUM() OVER`).
3. **Engine-Enforced Read-Only Safety**: The SQL Explorer validates single `SELECT`/`WITH` statements and opens SQLite with `?mode=ro` URI isolation.
4. **Indexed Schema**: `products`, `customers`, `transactions`, `cleaning_audit`, plus the `valid_sales` view and 9 post-load indexes (`invoice_date`, `invoice_month`, `country`, `customer_id`, `stock_code`, `is_valid_sale`, etc.) enable sub-second to low-second analytical queries across 1M+ records.

---

## Project Structure

```text
DataScience-InternshipWeek1-SQL-Detective/
├── dashboard.py                      # Main Streamlit BI application entry point
├── setup_database.py                 # CLI ETL pipeline: load -> clean -> export CSV -> build SQLite DB
├── run_sql.py                        # CLI runner for executing SQL files in read-only mode
├── requirements.txt                  # Cloud-compatible Python dependencies
├── .gitignore
├── .streamlit/
│   └── config.toml
├── data/
│   ├── raw/                          # Untouched raw datasets (gitignored)
│   ├── processed/                    # Cleaned CSV exports (gitignored)
│   └── sample/
│       └── online_retail_sample.csv  # Stratified sample for instant cloud boot
├── database/                         # Generated analytics.db (gitignored)
├── sql/
│   ├── sales_analysis/               # Queries 01, 02, 08, 09, 12, 14
│   ├── product_analysis/             # Queries 04, 05, 06, 15
│   ├── customer_analysis/            # Queries 03, 10, 11, 13, 17, 18
│   └── geographic_analysis/          # Queries 07, 16
├── src/
│   ├── __init__.py
│   ├── utils.py                      # Paths, column aliases, formatting, SQL guard
│   ├── data_loader.py                # Streaming .xlsx & chunked .csv loaders + validation
│   ├── data_cleaning.py              # Deduplication, imputation, flags, revenue calculation
│   ├── database_manager.py           # Chunked SQLite ingestion, indexes, read-only runner
│   ├── analytics.py                  # KPIs, RFM segmentation, trends, insights, SQL discovery
│   └── visualizations.py             # Light/dark adaptive Plotly charts
├── results/                          # Saved SQL query outputs
├── screenshots/                      # Dashboard screenshots
└── tests/
    ├── test_data_loader.py
    ├── test_data_cleaning.py
    ├── test_database_and_sql.py
    └── test_analytics_and_viz.py
```

---

## Data Cleaning Methodology

Running the cleaning pipeline (`src/data_cleaning.py`) on the full `online_retail_II.xlsx` workbook produced the following audited transformations:

1. **Schema Standardization**: Normalizes headers and supports aliases (`InvoiceNo`, `UnitPrice`, `CustomerID`, etc.).
2. **Exact Deduplication**: Detected and removed **34,335** exact duplicate rows (`1,067,371` raw -> `1,033,036` audited rows).
3. **Type & Date Normalization**: Parsed `InvoiceDate` to `datetime64`, coerced `Quantity` and `Price`, and stripped `.0` artifacts from `Customer ID`.
4. **Missing Value Handling**:
   - **4,275** missing `Description` entries backfilled from matching `StockCode` records (or labeled `Unknown Description`).
   - **235,151** transactions without a `Customer ID` preserved as `NULL` (guest checkouts) so aggregate sales & country totals remain accurate without distorting customer-level metrics.
5. **Anomaly & Cancellation Flagging**:
   - Flagged **19,104** cancelled rows (`Invoice` starting with `C`), **22,496** rows with `Quantity <= 0`, **6,019** rows with `Price <= 0`, and **5,712** non-merchandise service/fee rows (`POST`, `DOT`, `M`, `BANK CHARGES`, `AMAZONFEE`, etc.).
   - Computed `Revenue = Quantity * Price` and `is_valid_sale = (~is_cancelled) & (Quantity > 0) & (Price > 0)` yielding **1,007,913** valid sales line items.

---

## SQL Concepts Demonstrated

All 18 queries in `sql/` execute cleanly against `database/analytics.db` and demonstrate:

- **Joins**: `INNER JOIN` (`products` + `valid_sales`, `customers` + `valid_sales`) and `LEFT JOIN` (`products` to `transactions` for zero-sale/negative-net SKU detection).
- **Aggregations & Filtering**: `GROUP BY`, `HAVING`, `COUNT(DISTINCT ...)`, conditional `SUM(CASE WHEN ...)` breakdowns.
- **CTEs (`WITH`) & Subqueries**: Multi-stage invoice aggregation (`order_totals`), cohort first-purchase calculation (`customer_first_month`), and share computations.
- **Window Functions**: `RANK()`, `DENSE_RANK()`, `NTILE(4)`, `LAG()` (MoM/YoY growth), and `SUM(...) OVER (...)` (revenue shares and cumulative Pareto shares).

---

## Key Business Insights (Full Online Retail II Dataset)

All figures below were generated directly by executing `sql/` queries on the full cleaned dataset (`1,033,036` audited rows, `2009-12-01` to `2011-12-09`):

| Metric / Analysis | Observed Finding |
|---|---|
| **Gross Valid Sales Revenue** | **£20,476,260.43** across **40,077** valid orders (**11,205,148** units sold) |
| **Average Order Value (AOV)** | **£510.92** (mean 25.15 line items / 279.59 units per order) |
| **Cancellation Impact** | **8,292** cancelled invoices (**£1,462,050.61** reversed, **7.14%** of gross valid revenue) |
| **Net Revenue (incl. Cancellations & Adjustments)** | **£18,855,533.68** |
| **Peak Revenue Months** | **November 2011** (**£1,503,866.78**, 2,769 orders) and **November 2010** (**£1,464,293.14**, 2,747 orders) |
| **Top Market** | **United Kingdom** — **£17,410,196.10** (**85.03%** of total revenue), followed by **EIRE** (**£658,767.31**, 3.22%) and **Netherlands** (**£554,038.09**, 2.71%) |
| **Top Product by Revenue** | **REGENCY CAKESTAND 3 TIER (`22423`)** — **£330,590.32** across **26,478** units |
| **Top Product by Units Sold** | **WORLD WAR 2 GLIDERS ASSTD DESIGNS (`84077`)** — **106,139** units |
| **Repeat Customer Dominance** | **4,255** repeat customers (**72.39%** of identified buyers) generate **£16,814,531.69** (**96.78%** of identified customer revenue) |
| **Top Customer** | Customer **`18102`** (United Kingdom) — **£580,987.04** across **145** orders (AOV **£4,006.81**) |

---

## Installation & Running Locally

### 1. Clone the repository
```bash
git clone https://github.com/mintusiva7-arch/DataScience-InternshipWeek1-SQL-Detective.git
cd DataScience-InternshipWeek1-SQL-Detective
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. (Optional) Place the full UCI workbook in `data/raw/` and build the database
If `data/raw/online_retail_II.xlsx` is present, `setup_database.py` ingests all `1M+` rows; otherwise it builds from `data/sample/online_retail_sample.csv`:
```bash
python setup_database.py
```

### 4. Run individual SQL queries via CLI
```bash
python run_sql.py sql/sales_analysis/08_monthly_revenue_trends.sql
```

### 5. Launch the Streamlit BI Dashboard
```bash
streamlit run dashboard.py
```

### 6. Run the automated test suite
```bash
python -m pytest -v
```

---

## Uploading Custom Datasets

1. Open the **Upload & Analyze** section in the left sidebar.
2. Upload any `.xlsx` (single or multi-sheet) or `.csv` file containing transaction columns (`Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`, `Country` — common variants like `InvoiceNo`, `UnitPrice`, `CustomerID`, and `OrderDate` are mapped automatically).
3. Inspect the raw preview, data types, missing values, and duplicates.
4. Click **Clean & Activate Dataset in Dashboard** to run the cleaning pipeline, spin up an isolated SQLite engine for your file, and explore your data across all 7 analytical views and the SQL Explorer.

---

## Dashboard Screenshots

Explore the interactive Retail Sales Analytics Platform through these dashboard previews.

### 1. Executive Overview
![Dashboard Overview](screenshots/dashboard-overview.png)

### 2. Sales Analytics
![Sales Analytics](screenshots/sales-analytics.png)

### 3. Customer Analytics & RFM Segmentation
![Customer Analytics](screenshots/customer-analytics.png)

### 4. Geographic Analytics
![Geographic Analytics](screenshots/geographic-analytics.png)

### 5. SQL Explorer
![SQL Explorer](screenshots/sql-explorer.png)

---

## Live Deployment

**[Open Live Streamlit Dashboard](https://datascienceinternshipweek1-sql-detective-vssa3ogftkptqia3pjfv.streamlit.app/)**

---

## Future Improvements

- Cohort retention heatmaps and Customer Lifetime Value (CLV) forecasting.
- Market basket analysis (frequently bought together product pairs via SQL self-joins / association rules).
- DuckDB optional backend toggle for sub-100ms OLAP queries on 10M+ row datasets.
- Scheduled automated refresh pipelines via GitHub Actions or cloud object storage.

---

## Author

**Siva Sharan Ummadisetty**
