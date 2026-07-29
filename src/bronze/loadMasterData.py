import duckdb
import os

def load_master_data(table_name, filepath, conn):
    conn.execute(f"DELETE FROM bronze.{table_name}")    
    conn.execute(f"""
        INSERT INTO bronze.{table_name}
        SELECT *, CURRENT_TIMESTAMP AS LoadTimestamp
        FROM read_csv(?)
    """, (filepath,))

def main():
    token = os.environ["MOTHERDUCK_TOKEN"]
    conn = duckdb.connect(f"md:abc_retail?motherduck_token={token}")
    conn.execute(open("src/bronze/schema.sql").read())

    load_master_data("raw_customers", "data/raw/customers.csv", conn)
    load_master_data("raw_products", "data/raw/products.csv", conn)
    load_master_data("raw_stores", "data/raw/stores.csv", conn)

    conn.close()

if __name__ == "__main__":
    main()