CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.gold_monthly_sales (
    Year INTEGER,
    Month INTEGER,
    TotalOrders INTEGER,
    ActiveCustomers INTEGER,
    UnitsSold INTEGER,
    TotalSales DOUBLE,
    AverageOrderValue DOUBLE,
    LoadTimestamp TIMESTAMP,
    PRIMARY KEY (Year, Month)
);

CREATE TABLE IF NOT EXISTS gold.gold_region_sales(
    Year INTEGER,
    Month INTEGER,
    Region VARCHAR,
    TotalOrders INTEGER,
    UniqueCustomers INTEGER,
    UnitsSold INTEGER,
    TotalSales DOUBLE,
    LoadTimestamp TIMESTAMP,
    PRIMARY KEY (Region, Year, Month)
);

CREATE TABLE IF NOT EXISTS gold.gold_customer_segment_sales(
    Year INTEGER,
    Month INTEGER,
    CustomerSegment VARCHAR,
    TotalOrders INTEGER,
    UniqueCustomers INTEGER,
    UnitsSold INTEGER,
    TotalSales DOUBLE,
    AverageOrderValue DOUBLE,
    LoadTimestamp TIMESTAMP,
    PRIMARY KEY (CustomerSegment, Year, Month)
);

CREATE TABLE IF NOT EXISTS gold.gold_product_performance(
    ProductID INTEGER PRIMARY KEY,
    ProductName VARCHAR,
    Category VARCHAR,
    Brand VARCHAR,
    UnitsSold INTEGER,
    TotalOrders INTEGER,
    TotalSales DOUBLE,
    TotalCost DOUBLE,
    TotalProfit DOUBLE,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS gold.gold_store_performance(
    StoreID INTEGER PRIMARY KEY,
    StoreName VARCHAR,
    Region VARCHAR,
    City VARCHAR,
    TotalOrders INTEGER,
    UniqueCustomers INTEGER,
    UnitsSold INTEGER,
    TotalSales DOUBLE,
    TotalCost DOUBLE,
    TotalProfit DOUBLE,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS gold.gold_category_sales(
    Year INTEGER,
    Month INTEGER,
    Category VARCHAR,
    TotalOrders INTEGER,
    UnitsSold INTEGER,
    TotalSales DOUBLE,
    TotalCost DOUBLE,
    TotalProfit DOUBLE,
    LoadTimestamp TIMESTAMP,
    PRIMARY KEY (Category, Year, Month)
);