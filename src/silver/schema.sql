CREATE SCHEMA IF NOT EXISTS silver;

CREATE TABLE IF NOT EXISTS silver.silver_sales (
    OrderID INTEGER,
    OrderDate DATE,
    CustomerID DOUBLE,
    ProductID INTEGER,
    StoreID INTEGER,
    Region VARCHAR,
    Category VARCHAR,
    Quantity INTEGER,
    UnitPrice INTEGER,
    Discount INTEGER,
    TotalAmount DOUBLE,
    PaymentMethod VARCHAR,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS silver.dim_customer (
    CustomerID INTEGER PRIMARY KEY,
    CustomerName VARCHAR,
    Gender VARCHAR,
    BirthDate DATE,
    City VARCHAR,
    Region VARCHAR,
    JoinDate DATE,
    CustomerSegment VARCHAR,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS silver.dim_product(
    ProductID INTEGER PRIMARY KEY,
    ProductName VARCHAR,
    Category VARCHAR,
    Brand VARCHAR,
    Cost DOUBLE,
    ListPrice DOUBLE,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS silver.dim_store(
    StoreID INTEGER PRIMARY KEY,
    StoreName VARCHAR,
    Region VARCHAR,
    City VARCHAR,
    OpenDate DATE,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS silver.dim_date (
    FullDate DATE PRIMARY KEY,
    Year INTEGER,
    Month INTEGER,
    MonthName VARCHAR
);

CREATE TABLE IF NOT EXISTS silver.fact_sales(
    OrderID INTEGER PRIMARY KEY,
    OrderDate DATE,
    CustomerID DOUBLE,
    ProductID INTEGER,
    StoreID INTEGER,
    Quantity INTEGER,
    UnitPrice INTEGER,
    Discount INTEGER,
    TotalAmount DOUBLE,
    PaymentMethod VARCHAR,
    LoadTimestamp TIMESTAMP
);
