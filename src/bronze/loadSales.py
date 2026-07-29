import hashlib
import os
import glob
import duckdb

def get_file_hash(file_path):
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()

def is_file_loaded(filename, conn):
    results = conn.execute("SELECT * FROM bronze.load_log WHERE FileName = ?", (filename,)).fetchall()
    return len(results) > 0

def load_new_file(filepath, conn):
    filename = os.path.basename(filepath)
    filehash = get_file_hash(filepath)

    conn.execute("""
                 INSERT INTO bronze.raw_sales
                 SELECT *, ? AS SourceFileName, CURRENT_TIMESTAMP AS LoadTimestamp
                 FROM read_csv(?)
                 """, (filename, filepath))

    row_count = conn.execute("SELECT COUNT(*) FROM read_csv(?)", (filepath,)).fetchone()[0]
    conn.execute("""
                INSERT INTO bronze.load_log (FileName, FileHash, LoadTimestamp, RowCount)
                 VALUES (?, ?, CURRENT_TIMESTAMP, ?)
                    """, (filename, filehash, row_count))


def get_stored_hash(filename, conn):
    result = conn.execute("SELECT FileHash FROM bronze.load_log WHERE FileName = ?", (filename,)).fetchone()
    return result[0] if result else None

def reconcile_changed_file(filepath, conn):
    filename = os.path.basename(filepath)
    file_hash = get_file_hash(filepath)

    conn.execute("""
        INSERT INTO bronze.raw_sales
        SELECT *, ? AS SourceFileName, CURRENT_TIMESTAMP AS LoadTimestamp
        FROM read_csv(?)
        WHERE OrderID NOT IN (SELECT OrderID FROM bronze.raw_sales WHERE SourceFileName = ?)
        """, (filename, filepath, filename))

    row_count = conn.execute(
        "SELECT COUNT(*) FROM bronze.raw_sales WHERE SourceFileName = ?", (filename,)
    ).fetchone()[0]

    conn.execute("""
        UPDATE bronze.load_log
        SET FileHash = ?, RowCount = ?, LoadTimestamp = CURRENT_TIMESTAMP
        WHERE FileName = ?
    """, (file_hash, row_count, filename))








def main():
    token = os.environ["MOTHERDUCK_TOKEN"]
    conn = duckdb.connect(f"md:abc_retail?motherduck_token={token}")
    conn.execute(open("src/bronze/schema.sql").read())

    files = glob.glob("data/raw/Sales/sales_*.csv")

    for filepath in files:
        filename = os.path.basename(filepath)
        if is_file_loaded(filename, conn):
            stored_hash = get_stored_hash(filename, conn)
            current_hash = get_file_hash(filepath)
            if stored_hash != current_hash:
                reconcile_changed_file(filepath, conn)
        else:
            load_new_file(filepath, conn)
    conn.close()

if __name__ == "__main__":
    main()