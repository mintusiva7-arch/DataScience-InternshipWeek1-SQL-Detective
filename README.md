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
- Rahul Reddy was the highest-spending customer, spending ₹4,050.
- Cloud Computing had zero sales.
- Technology generated the highest category revenue of ₹9,200.
- Machine Learning and Python Programming were the top-selling books, with 4 units each.
- Arjun Kumar placed the highest number of orders (3).
- The highest-value order was ₹2,300.
- December 2026 generated ₹13,850 in revenue from 10 orders.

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

