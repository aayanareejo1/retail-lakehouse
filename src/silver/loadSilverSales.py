import duckdb
import os

def load_silver_sales(conn):
    conn.execute("DELETE FROM silver.silver_sales")
    conn.execute("""
        INSERT INTO silver.silver_sales
        SELECT DISTINCT
            OrderID,
            TRY_CAST(OrderDate AS DATE) AS OrderDate,
            CustomerID,
            ProductID,
            StoreID,
            Region,
            Category,
            Quantity,
            UnitPrice,
            Discount,
            TotalAmount,
            PaymentMethod,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM bronze.raw_sales
        WHERE
            CustomerID IS NOT NULL
            AND ProductID IS NOT NULL
            AND StoreID IS NOT NULL
            AND OrderDate IS NOT NULL
            AND TRY_CAST(OrderDate AS DATE) IS NOT NULL
            AND TotalAmount = Quantity * UnitPrice * (1 - Discount / 100.0)
            AND EXISTS (SELECT 1 FROM bronze.raw_customers c WHERE c.CustomerID = raw_sales.CustomerID)
            AND EXISTS (SELECT 1 FROM bronze.raw_products p WHERE p.ProductID = raw_sales.ProductID)
            AND EXISTS (SELECT 1 FROM bronze.raw_stores s WHERE s.StoreID = raw_sales.StoreID)
    """)

def load_dim_customer(conn):
    conn.execute("DELETE FROM silver.dim_customer")
    conn.execute("""
        INSERT INTO silver.dim_customer
        SELECT
            CustomerID,
            CustomerName,
            Gender,
            TRY_CAST(BirthDate AS DATE) AS BirthDate,
            City,
            Region,
            TRY_CAST(JoinDate AS DATE) AS JoinDate,
            CustomerSegment,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM bronze.raw_customers
    """)

def load_dim_product(conn):
    conn.execute("DELETE FROM silver.dim_product")
    conn.execute("""
        INSERT INTO silver.dim_product
        SELECT
            ProductID,
            ProductName,
            Category,
            Brand,
            Cost,
            ListPrice,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM bronze.raw_products
    """)

def load_dim_store(conn):
    conn.execute("DELETE FROM silver.dim_store")
    conn.execute("""
        INSERT INTO silver.dim_store
        SELECT
            StoreID,
            StoreName,
            Region,
            City,
            TRY_CAST(OpenDate AS DATE) AS OpenDate,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM bronze.raw_stores
    """)

def load_dim_date(conn):
    conn.execute("DELETE FROM silver.dim_date")
    conn.execute("""
        INSERT INTO silver.dim_date
        SELECT
            d AS FullDate,
            EXTRACT(YEAR FROM d) AS Year,
            EXTRACT(MONTH FROM d) AS Month,
            MONTHNAME(d) AS MonthName
        FROM generate_series(DATE '2026-01-01', DATE '2026-06-30', INTERVAL 1 DAY) AS t(d)
    """)

def load_fact_sales(conn):
    conn.execute("DELETE FROM silver.fact_sales")
    conn.execute("""
        INSERT INTO silver.fact_sales
        SELECT
            OrderID,
            OrderDate,
            CustomerID,
            ProductID,
            StoreID,
            Quantity,
            UnitPrice,
            Discount,
            TotalAmount,
            PaymentMethod,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.silver_sales
    """)

def main():
    token = os.environ["MOTHERDUCK_TOKEN"]
    conn = duckdb.connect(f"md:abc_retail?motherduck_token={token}")
    conn.execute(open("src/bronze/schema.sql").read())
    conn.execute(open("src/silver/schema.sql").read())

    load_silver_sales(conn)
    load_dim_customer(conn)
    load_dim_product(conn)
    load_dim_store(conn)
    load_dim_date(conn)
    load_fact_sales(conn)

    conn.close()

if __name__ == "__main__":
    main()