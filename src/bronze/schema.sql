CREATE SCHEMA IF NOT EXISTS bronze;

CREATE TABLE IF NOT EXISTS bronze.raw_sales (
    OrderID INTEGER,
    OrderDate VARCHAR,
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
    SourceFileName VARCHAR,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bronze.load_log (
    FileName VARCHAR,
    FileHash VARCHAR,
    LoadTimestamp TIMESTAMP,
    RowCount INTEGER,
    primary key (FileName)
);

CREATE TABLE IF NOT EXISTS bronze.raw_customers (
    CustomerID INTEGER PRIMARY KEY,
    CustomerName VARCHAR,
    Gender VARCHAR,
    BirthDate VARCHAR,
    City VARCHAR,
    Region VARCHAR,
    JoinDate VARCHAR,
    CustomerSegment VARCHAR,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bronze.raw_products (
    ProductID INTEGER PRIMARY KEY,
    ProductName VARCHAR,
    Category VARCHAR,
    Brand VARCHAR,
    Cost DOUBLE,
    ListPrice DOUBLE,
    LoadTimestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bronze.raw_stores (
    StoreID INTEGER PRIMARY KEY,
    StoreName VARCHAR,
    Region VARCHAR,
    City VARCHAR,
    OpenDate VARCHAR,
    LoadTimestamp TIMESTAMP
);