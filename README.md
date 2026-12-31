# SQL Detective – Online Bookstore Sales Analysis

## Project Overview
This project analyzes an online bookstore database using SQL and Python. The goal is to identify valuable customers, understand book sales performance, analyze category revenue, and generate useful business insights.

## Technologies Used
- Python
- SQLite
- SQL
- Git and GitHub

## Project Structure
```text
DataScience_InternshipWeek1_SQL_Detective/
├── database/
│   └── bookstore.db
├── results/
├── sql/
│   ├── 01_create_tables.sql
│   ├── 02_best_customers.sql
│   ├── 03_slowest_books.sql
│   ├── 04_category_revenue.sql
│   ├── 05_top_selling_books.sql
│   ├── 06_customer_orders.sql
│   ├── 07_average_order_value.sql
│   ├── 08_never_ordered_books.sql
│   ├── 09_monthly_revenue.sql
│   └── 10_customer_spending_rank.sql
├── setup_database.py
├── run_sql.py
├── requirements.txt
└── README.md
```

## SQL Analysis Performed
1. Identified customers with the highest total spending.
2. Found the slowest-selling books, including books with zero sales.
3. Calculated revenue by book category.
4. Identified the top-selling books by quantity.
5. Counted the number of orders placed by each customer.
6. Calculated individual order values.
7. Identified books that have never been ordered.
8. Analyzed monthly revenue and order volume.
9. Ranked customers using the SQL RANK() window function.

## Key Business Insights
## Key Business Insights

The SQL analysis produced the following business insights:

| Analysis | Finding |
|---|---|
| Best Customer | Rahul Reddy – ₹4,050 total spending |
| Slowest-Selling Book | Cloud Computing – 0 units sold |
| Highest Revenue Category | Technology – ₹9,200 |
| Top-Selling Books | Machine Learning and Python Programming – 4 units each |
| Most Frequent Customer | Arjun Kumar – 3 orders |
| Highest-Value Order | Order 1008 – ₹2,300 |
| Never-Ordered Books | Cloud Computing |
| Monthly Revenue | December 2026 – ₹13,850 |
| Customer Spending Rank | Rahul Reddy ranked first |

### Query Execution Results

All nine SQL analysis queries were executed successfully using the Python SQLite runner.

The output files are available in the `results/` directory:

- `02_best_customers.txt`
- `03_slowest_books.txt`
- `04_category_revenue.txt`
- `05_top_selling_books.txt`
- `06_customer_orders.txt`
- `07_average_order_value.txt`
- `08_never_ordered_books.txt`
- `09_monthly_revenue.txt`
- `10_customer_spending_rank.txt`

## How to Run the Project

### 1. Clone the repository
```bash
git clone https://github.com/mintusiva7-arch/DataScience-InternshipWeek1-SQL-Detective.git
```

### 2. Navigate to the project folder
```bash
cd DataScience_InternshipWeek1_SQL_Detective
```

### 3. Create the database
```bash
python setup_database.py
```

### 4. Run an SQL query
```bash
python run_sql.py sql/02_best_customers.sql
```

Replace the SQL filename to execute another query.

## Learning Outcomes
Through this project, I practiced SQL joins, aggregate functions, GROUP BY, ORDER BY, LEFT JOIN, NULL handling, date functions, and window functions. I also learned to connect Python with SQLite and build a reproducible data analysis project.

## Author
Siva Sharan Ummadisetty

