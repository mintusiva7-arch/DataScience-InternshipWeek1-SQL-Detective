
PRAGMA foreign_keys = ON;

-- Create Customers table
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    city TEXT,
    email TEXT UNIQUE
);

-- Create Books table
CREATE TABLE books (
    book_id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT,
    category TEXT,
    price REAL NOT NULL
);

-- Create Orders table
CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- Create Order Items table
CREATE TABLE order_items (
    item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (book_id) REFERENCES books(book_id)
);

-- Insert customers
INSERT INTO customers VALUES
(1, 'Arjun Kumar', 'Chennai', 'arjun@email.com'),
(2, 'Priya Sharma', 'Bangalore', 'priya@email.com'),
(3, 'Rahul Reddy', 'Hyderabad', 'rahul@email.com'),
(4, 'Sneha Patel', 'Mumbai', 'sneha@email.com'),
(5, 'Vikram Singh', 'Delhi', 'vikram@email.com'),
(6, 'Ananya Rao', 'Vellore', 'ananya@email.com');

-- Insert books
INSERT INTO books VALUES
(101, 'Python Programming', 'John Smith', 'Technology', 550),
(102, 'Data Science Basics', 'Mary Jones', 'Technology', 700),
(103, 'Machine Learning', 'David Brown', 'Technology', 850),
(104, 'Business Analytics', 'Robert Wilson', 'Business', 600),
(105, 'The Silent Ocean', 'Emily Clark', 'Fiction', 350),
(106, 'Mystery House', 'James Miller', 'Fiction', 400),
(107, 'SQL Mastery', 'Peter Davis', 'Technology', 500),
(108, 'Digital Marketing', 'Lisa White', 'Business', 450),
(109, 'Cloud Computing', 'Alex Martin', 'Technology', 750);

-- Insert orders
INSERT INTO orders VALUES
(1001, 1, '2026-12-01'),
(1002, 2, '2026-12-02'),
(1003, 3, '2026-12-03'),
(1004, 1, '2026-12-05'),
(1005, 4, '2026-12-06'),
(1006, 2, '2026-12-08'),
(1007, 5, '2026-12-10'),
(1008, 3, '2026-12-12'),
(1009, 6, '2026-12-15'),
(1010, 1, '2026-12-18');

-- Insert order items
INSERT INTO order_items VALUES
(1, 1001, 101, 2),
(2, 1001, 107, 1),
(3, 1002, 102, 1),
(4, 1002, 103, 1),
(5, 1003, 101, 1),
(6, 1003, 104, 2),
(7, 1004, 103, 1),
(8, 1004, 107, 2),
(9, 1005, 105, 1),
(10, 1005, 106, 1),
(11, 1006, 102, 2),
(12, 1006, 108, 1),
(13, 1007, 106, 1),
(14, 1007, 108, 2),
(15, 1008, 103, 2),
(16, 1008, 104, 1),
(17, 1009, 105, 1),
(18, 1010, 101, 1);

-- Verify inserted records
SELECT 'Customers' AS table_name, COUNT(*) AS total FROM customers
UNION ALL
SELECT 'Books', COUNT(*) FROM books
UNION ALL
SELECT 'Orders', COUNT(*) FROM orders
UNION ALL
SELECT 'Order Items', COUNT(*) FROM order_items;
