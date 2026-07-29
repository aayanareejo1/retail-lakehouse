import duckdb
import os

def load_gold_monthly_sales(conn):
    conn.execute("DELETE FROM gold.gold_monthly_sales")
    conn.execute("""
        INSERT INTO gold.gold_monthly_sales
        SELECT
            d.Year,
            d.Month,
            COUNT(*) AS TotalOrders,
            COUNT(DISTINCT f.CustomerID) AS ActiveCustomers,
            SUM(f.Quantity) AS UnitsSold,
            SUM(f.TotalAmount) AS TotalSales,
            AVG(f.TotalAmount) AS AverageOrderValue,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.fact_sales f
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        GROUP BY d.Year, d.Month
    """)

def load_gold_region_sales(conn):
    conn.execute("DELETE FROM gold.gold_region_sales")
    conn.execute("""
        INSERT INTO gold.gold_region_sales
        SELECT
            d.Year,
            d.Month,
            s.Region,
            COUNT(*) AS TotalOrders,
            COUNT(DISTINCT f.CustomerID) AS UniqueCustomers,
            SUM(f.Quantity) AS UnitsSold,
            SUM(f.TotalAmount) AS TotalSales,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.fact_sales f
        JOIN silver.dim_store s ON f.StoreID = s.StoreID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        GROUP BY d.Year, d.Month, s.Region
    """)

def load_gold_customer_segment_sales(conn):
    conn.execute("DELETE FROM gold.gold_customer_segment_sales")
    conn.execute("""
        INSERT INTO gold.gold_customer_segment_sales
        SELECT
            d.Year,
            d.Month,
            c.CustomerSegment,
            COUNT(*) AS TotalOrders,
            COUNT(DISTINCT f.CustomerID) AS UniqueCustomers,
            SUM(f.Quantity) AS UnitsSold,
            SUM(f.TotalAmount) AS TotalSales,
            AVG(f.TotalAmount) AS AverageOrderValue,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.fact_sales f
        JOIN silver.dim_customer c ON f.CustomerID = c.CustomerID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        GROUP BY d.Year, d.Month, c.CustomerSegment
    """)

def load_gold_product_performance(conn):
    conn.execute("DELETE FROM gold.gold_product_performance")
    conn.execute("""
        INSERT INTO gold.gold_product_performance
        SELECT
            p.ProductID,
            p.ProductName,
            p.Category,
            p.Brand,
            SUM(f.Quantity) AS UnitsSold,
            COUNT(*) AS TotalOrders,
            SUM(f.TotalAmount) AS TotalSales,
            SUM(f.Quantity * p.Cost) AS TotalCost,
            SUM(f.TotalAmount - (f.Quantity * p.Cost)) AS TotalProfit,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.fact_sales f
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        GROUP BY p.ProductID, p.ProductName, p.Category, p.Brand
    """)

def load_gold_store_performance(conn):
    conn.execute("DELETE FROM gold.gold_store_performance")
    conn.execute("""
        INSERT INTO gold.gold_store_performance
        SELECT
            s.StoreID,
            s.StoreName,
            s.Region,
            s.City,
            COUNT(*) AS TotalOrders,
            COUNT(DISTINCT f.CustomerID) AS UniqueCustomers,
            SUM(f.Quantity) AS UnitsSold,
            SUM(f.TotalAmount) AS TotalSales,
            SUM(f.Quantity * p.Cost) AS TotalCost,
            SUM(f.TotalAmount - (f.Quantity * p.Cost)) AS TotalProfit,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.fact_sales f
        JOIN silver.dim_store s ON f.StoreID = s.StoreID
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        GROUP BY s.StoreID, s.StoreName, s.Region, s.City
    """)

def load_gold_category_sales(conn):
    conn.execute("DELETE FROM gold.gold_category_sales")
    conn.execute("""
        INSERT INTO gold.gold_category_sales
        SELECT
            d.Year,
            d.Month,
            p.Category,
            COUNT(*) AS TotalOrders,
            SUM(f.Quantity) AS UnitsSold,
            SUM(f.TotalAmount) AS TotalSales,
            SUM(f.Quantity * p.Cost) AS TotalCost,
            SUM(f.TotalAmount - (f.Quantity * p.Cost)) AS TotalProfit,
            CURRENT_TIMESTAMP AS LoadTimestamp
        FROM silver.fact_sales f
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        GROUP BY d.Year, d.Month, p.Category
    """)


def main():
    token = os.environ["MOTHERDUCK_TOKEN"]
    conn = duckdb.connect(f"md:abc_retail?motherduck_token={token}")
    conn.execute(open("src/bronze/schema.sql").read())
    conn.execute(open("src/silver/schema.sql").read())
    conn.execute(open("src/gold/schema.sql").read())

    load_gold_monthly_sales(conn)
    load_gold_region_sales(conn)
    load_gold_customer_segment_sales(conn)
    load_gold_product_performance(conn)
    load_gold_store_performance(conn)
    load_gold_category_sales(conn)

    conn.close()

if __name__ == "__main__":
    main()