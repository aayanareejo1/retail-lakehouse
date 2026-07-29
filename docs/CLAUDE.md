# ABC Retail Data Lakehouse Project

## Project Overview
Building a Data Lakehouse pipeline (medallion architecture: Bronze → Silver → Gold) for ABC Retail, a retail company operating across multiple cities in Saudi Arabia. The company receives monthly sales data from stores in CSV format, plus customer, product, and store master data.

**Full requirements**: see `docs/ABC_Retail_BRD.pdf` (uploaded separately, contains full business requirements).

**Learning goal**: This is a learning project. I (the user) am building this myself to understand data lakehouse concepts. Do NOT just hand me finished solutions — explain concepts, outline steps, ask me to attempt things first, and review what I write. Act as a mentor/reviewer, not an autopilot.

## Tech Stack
- **Python** for orchestration/scripting
- **SQL in Python via DuckDB** ("SQL in Python(DuckDB)") — DuckDB is the query engine, not a separate server
- **One DuckDB file** (`warehouse.duckdb`) with **three schemas**: `bronze`, `silver`, `gold` — NOT three separate DuckDB files
- GitHub for code/version control (NOT for data files — `.duckdb` and raw CSVs should be gitignored)

## Architecture Decisions Made So Far

### Layer definitions
- **Bronze**: raw data, exactly as received, no cleaning. Metadata columns added: `_source_file`, `_load_timestamp`.
- **Silver**: cleaned, validated, modeled data. Includes both a cleaned transactional table (`silver_sales`) and a **star schema** (dimension + fact tables): `dim_customer`, `dim_product`, `dim_store`, `dim_date`, `fact_sales`.
- **Gold**: business-ready reporting tables, one per BRD requirement (see BRD for full list of 6 gold tables and their required columns).

### Bronze table names (per BRD)
- `raw_sales` — ONE table, all monthly sales files accumulate into it (not one table per file)
- `raw_customers`, `raw_products`, `raw_stores` — one each, from single master files

### Incremental loading strategy for `raw_sales` — IMPLEMENTED AND WORKING
- Pipeline is **safely re-runnable** (verified via repeated runs, row counts stay stable) — automation to run every ~5 minutes still TODO
- Approach: **file-level hash detection**, with bronze itself (not a separate hourly job) handling reconciliation when a file changes. `OrderID` is confirmed globally unique across all files, so reconciliation can check against all of `raw_sales`, not just rows from that one file.
- Flow per run, per `sales_*.csv` file found in `data/raw/Sales/`:
  1. Compute file hash
  2. Check `bronze.load_log` for that filename
     - Not in log → new file → `load_new_file()`: load entirely into `raw_sales`, insert into `load_log`
     - In log, hash matches → unchanged, skip
     - In log, hash differs → `reconcile_changed_file()`: insert only rows whose `OrderID` isn't already in `raw_sales` (via `WHERE OrderID NOT IN (...)` subquery), then `UPDATE load_log` with new hash + new row count (counted from `raw_sales` post-insert, not from the CSV, since that's the number that reflects reality)
- **Tested and confirmed working**: manually added a new row to `sales_202601.csv`, reran the script — exactly 1 row was added (not a full reload), hash and row count in `load_log` updated correctly, total `raw_sales` count went from 1,081,200 to 1,081,201.
- No `status` column on `load_log` — deliberately dropped since bronze auto-reconciles rather than flagging for later review; there's no "pending" state to track.

### `bronze.load_log` table — final schema
```sql
CREATE TABLE IF NOT EXISTS bronze.load_log (
    FileName VARCHAR,
    FileHash VARCHAR,
    LoadTimestamp TIMESTAMP,
    RowCount INTEGER,
    PRIMARY KEY (FileName)
);
```
`raw_sales` has no primary key (bronze shouldn't reject raw data); `load_log` does have a PK on `FileName` since it's the user's own bookkeeping, not raw source data.

### File locations (actual, confirmed)
- `schema.sql` and `loadSales.py` both live in `src/bronze/` (not project root)
- Sales CSVs live in `data/raw/Sales/` (one level deeper than customers/products/stores, which sit directly in `data/raw/`)
- `warehouse.duckdb` lives at project root
- Run the script via: `python src/bronze/loadSales.py` from the project root

### `loadSales.py` — functions built (all working, tested)
- `get_file_hash(file_path)` — SHA-256 hash of a file's raw bytes
- `is_file_loaded(filename, conn)` — checks if filename exists in `load_log`
- `get_stored_hash(filename, conn)` — fetches the stored hash for a filename, `None` if not found
- `load_new_file(filepath, conn)` — inserts a brand new file's rows into `raw_sales` + logs it
- `reconcile_changed_file(filepath, conn)` — inserts only new `OrderID`s from a changed file, updates `load_log`
- `main()` — connects, runs `schema.sql`, globs `data/raw/Sales/sales_*.csv`, loops and branches (new / unchanged / changed) per file

### Master data tables (`raw_customers`, `raw_products`, `raw_stores`) — IMPLEMENTED AND WORKING
- Loading strategy: **full refresh** (delete all rows, reload entirely from the current CSV) on every run. Chosen because these files represent current state, not accumulating history like sales; no `load_log` involvement, no hash checking for these three.
- Each has a `PRIMARY KEY` on its ID column (`CustomerID`, `ProductID`, `StoreID`), a deliberate choice to catch duplicate IDs within a single CSV export as a real error, unlike `raw_sales` which has no PK.
- Built in `src/bronze/loadMasterData.py`, separate file from `loadSales.py` since the loading pattern (full refresh vs. incremental) is genuinely different logic, not just a variation.
- One reusable function, `load_master_data(table_name, filepath, conn)`, called three times in `main()` with `"raw_customers"`, `"raw_products"`, `"raw_stores"` (exact table names, `raw_` prefix included) and their respective CSV paths.
- Uses f-strings for `table_name` in the SQL (not a `?` placeholder) since table names are structural, not parameterizable values; `?` is still used for the actual file path passed to `read_csv()`.
- **Tested and confirmed working**: first run loaded 100,000 customers / 15,000 products / 500 stores (matching real file row counts); reran the script and counts stayed identical, confirming full refresh works correctly with no duplication or data loss across repeated runs.

### Master data table columns (confirmed from real files)
- `customers.csv`: `CustomerID, CustomerName, Gender, BirthDate, City, Region, JoinDate, CustomerSegment` — no nulls in any column. Note: `CustomerSegment` already exists in source data (relevant for `gold_customer_segment_sales`, no need to derive it). **Confirmed only 4 distinct values**: `Gold`, `Silver`, `Standard`, `VIP` (not 6 — an earlier assumption in this doc incorrectly stated `gold_customer_segment_sales` should have 36 rows; correct is 24, i.e. 6 months x 4 segments, discovered during MotherDuck reconciliation).
- `products.csv`: `ProductID, ProductName, Category, Brand, Cost, ListPrice` — no nulls; `Cost`/`ListPrice` are decimals (e.g. `6.6`, `8.92`), stored as `DOUBLE`.
- `stores.csv`: `StoreID, StoreName, Region, City, OpenDate` — no nulls.
- Dates (`BirthDate`, `JoinDate`, `OpenDate`) stored as `VARCHAR` in bronze, same as `OrderDate`, parsing happens in silver.

### Debugging lesson (recurring issue this session)
Twice, a fix agreed on in chat didn't actually get saved to the file on disk (once `schema.sql` still had the original placeholder skeleton with `-- your columns here` comments; once `loadMasterData.py` still had table names missing the `raw_` prefix). Both caused confusing errors that looked like new bugs but were actually stale files. When debugging an error that doesn't match the code being discussed, check the actual file contents on disk first (e.g. `cat filename`) rather than assuming the file matches what was last pasted in chat.

## Silver Layer — IMPLEMENTED AND WORKING
Built in `src/silver/schema.sql` (six `CREATE TABLE` statements) and `src/silver/loadSilverSales.py` (six load functions + `main()`). Full refresh pattern throughout (delete then insert), same reasoning as bronze master data: silver tables represent "current valid state," not accumulating history.

### `silver_sales` — cleaned, validated version of `raw_sales`
Five validation rules applied in the `WHERE` clause (a fifth was added mid-build, see "IMPORTANT correction" below):
1. Required fields not null (`CustomerID`, `ProductID`, `StoreID`, `OrderDate`)
2. `OrderDate` parses as a valid date (`TRY_CAST(OrderDate AS DATE) IS NOT NULL`)
3. `TotalAmount = Quantity * UnitPrice * (1 - Discount / 100.0)`, exact match (confirmed empirically against real data: `Discount` is a percentage, not a flat amount; zero floating-point rounding issues found among valid rows; all math mismatches traced to `Quantity = 0` rows with nonzero `TotalAmount`, genuine bad data)
4. Referential integrity: `EXISTS` checks against `raw_customers`/`raw_products`/`raw_stores`. Empirically: products/stores checks currently catch 0 rows (data is clean there) but are kept as a safety net for future months; the customer check was found to be fully redundant with the null check on this dataset (proven via a targeted query) but kept anyway for the same future-proofing reason
5. **`SELECT DISTINCT`** to remove exact duplicate rows — added after discovering `raw_sales` contains 21,201 `OrderID`s that each appear as an exact duplicate pair (confirmed byte-for-byte identical across every column). This is a genuine data quality issue in the source CSVs, not a bronze or silver bug. Confirmed no `OrderID` appears 3+ times, only exact pairs.

**IMPORTANT correction to an earlier note below**: `OrderID` is NOT actually globally unique in the raw data as originally believed, see above. The earlier "confirmed unique" note (further down in this file) was based on the user's word at the time and turned out to be wrong once real duplicates surfaced during `fact_sales` testing.

**Foreign keys**: deliberately no `FOREIGN KEY` constraints anywhere in silver (fact_sales → dimensions relationships are implicit, documented in the data dictionary only). Reasoning: most cloud data warehouses (Snowflake, BigQuery, Redshift) don't enforce FK constraints, or only support them as unenforced/informational; since this project is explicitly building toward AWS, adding DuckDB-enforced FKs now would be work that doesn't carry over and creates false expectations about what the target platform will do.

**Test artifact cleanup**: `OrderID 999999` had been manually inserted into `sales_202601.csv` during earlier bronze reconciliation testing, and coincidentally collided with a real, different `999999` that already existed naturally in `sales_202606.csv`. This caused a `fact_sales` primary key violation. Fixed by deleting the test row directly from `bronze.raw_sales` (`WHERE OrderID = 999999 AND SourceFileName = 'sales_202601.csv'`) and correcting `load_log`'s `RowCount` for that file back down by 1. This was a test artifact, not a real data quality issue, so no permanent validation rule was added for it.

### Star schema tables
- `dim_customer`, `dim_product`, `dim_store`: straight full refresh from bronze master data, no filtering (confirmed zero data quality issues in all three source files). Natural keys reused as primary keys (`CustomerID`, `ProductID`, `StoreID`), no surrogate keys, since master data isn't versioned/tracked historically (full refresh, current state only, by design).
- `dim_date`: **generated**, not loaded from any source file. Uses `generate_series(DATE '2026-01-01', DATE '2026-06-30', INTERVAL 1 DAY)` to produce one row per calendar day, deriving `Year`/`Month` via `EXTRACT` and `MonthName` via DuckDB's `MONTHNAME()` function (confirmed `TO_CHAR` does not exist in DuckDB, don't use it). Columns kept minimal (`FullDate` PK, `Year`, `Month`, `MonthName`) matching exactly what the BRD's Gold requirements need (every Gold table only groups by Year/Month at most, no week/quarter/day-of-week needed). Date range chosen as full calendar months (Jan 1–Jun 30, 2026) rather than the exact data range (Jan 1–Jun 28), to avoid needing to regenerate the table for trailing days once July data arrives.
- `fact_sales`: one row per validated sale. Columns: `OrderID` (PK), `OrderDate`/`CustomerID`/`ProductID`/`StoreID` (foreign keys, unenforced), `Quantity`/`UnitPrice`/`Discount`/`TotalAmount` (measures), `PaymentMethod` (degenerate dimension, not worth its own table for ~3-4 values), `LoadTimestamp`. `Region` and `Category` deliberately excluded, redundant with `dim_store`/`dim_customer` and `dim_product` respectively. Loaded straight from `silver_sales` with no additional `WHERE` filtering, since `silver_sales` already passed every validation check.

### Final row counts (verified)
`silver_sales`: 1,028,452 | `dim_customer`: 100,000 | `dim_product`: 15,000 | `dim_store`: 500 | `dim_date`: 181 | `fact_sales`: 1,028,452 (matches `silver_sales` exactly, as expected)

### File locations
- `src/silver/schema.sql` — all six `CREATE TABLE` statements
- `src/silver/loadSilverSales.py` — all six load functions (`load_silver_sales`, `load_dim_customer`, `load_dim_product`, `load_dim_store`, `load_dim_date`, `load_fact_sales`) + `main()`, run via `python src/silver/loadSilverSales.py` from project root. `main()` runs both `bronze/schema.sql` and `silver/schema.sql` before loading, since silver depends on bronze tables existing.

### `CustomerID` type mismatch across layers — investigated and confirmed correct, NOT a bug
`bronze.raw_sales.CustomerID` (and therefore `silver_sales`/`fact_sales`) is `DOUBLE`, while `dim_customer.CustomerID` is `INTEGER`. Investigated directly against real CSV data: sales CSVs store `CustomerID` with a literal trailing `.0` (e.g. `"5127.0"`), while `customers.csv` stores clean integers (e.g. `"1"`). This is a genuine format difference in the source files, not a project mistake, `DOUBLE` is required in `raw_sales` to correctly parse the sales files' format, `INTEGER` is correct for `dim_customer` since its source is clean. Confirmed the type difference doesn't cause any row loss in joins (DuckDB implicitly widens `INTEGER` to compare against `DOUBLE`), verified via row-count reconciliation across every Gold table. Do not "fix" this by changing `raw_sales.CustomerID` to `INTEGER`, that would likely break bronze loading against the real sales CSVs.

## Gold Layer — IMPLEMENTED AND WORKING
All six BRD-required tables built in `src/gold/schema.sql` and `src/gold/loadGold.py`. Full refresh pattern (delete then insert), same as silver. Every table verified with two checks: row count matches the expected grouping cardinality, and `SUM(TotalOrders)` (or `COUNT(*)`) across all rows reconciles exactly to `fact_sales`'s total row count (1,028,452), confirming no rows dropped or double-counted by any join/GROUP BY.

### Aggregate function mapping used throughout
- **Total Orders**: `COUNT(*)` (fact_sales has one row per order)
- **Active/Unique Customers**: `COUNT(DISTINCT CustomerID)`, not the same as counting orders, a customer can order more than once
- **Units Sold**: `SUM(Quantity)`
- **Total Sales**: `SUM(TotalAmount)`
- **Average Order Value**: `AVG(TotalAmount)`
- **Total Cost**: `SUM(Quantity * Cost)` (Cost comes from `dim_product`, joined in)
- **Total Profit**: `SUM(TotalAmount - (Quantity * Cost))`, stored as its own column, not just left as a derived expression, since the BRD asks for TotalSales, TotalCost, and TotalProfit all separately

### The six tables, confirmed row counts and reconciliation
| Table | Grouping | Row Count | TotalOrders/COUNT(*) Sum |
|---|---|---|---|
| `gold_monthly_sales` | Year, Month | 6 | 1,028,452 |
| `gold_region_sales` | Year, Month, Region (from `dim_store`) | 36 | 1,028,452 |
| `gold_customer_segment_sales` | Year, Month, CustomerSegment (from `dim_customer`) | 24 | 1,028,452 |
| `gold_product_performance` | ProductID (from `dim_product`) | 15,000 | 1,028,452 |
| `gold_store_performance` | StoreID (from `dim_store`) | 500 | 1,028,452 |
| `gold_category_sales` | Year, Month, Category (from `dim_product`) | 36 | 1,028,452 |

### Design decisions worth remembering
- **`Region` in `gold_region_sales` comes from `dim_store`, not `dim_customer`** — a judgment call, since the BRD doesn't specify which. Interpreted as "which region's stores are performing well," not "where customers are located." A customer could order from a store in a different region than their own; this wasn't treated as an edge case requiring special handling.
- **Table naming matches the BRD exactly** (`gold_monthly_sales`, `gold_category_sales`, etc.), even where the schema prefix makes it feel redundant (e.g. `gold.gold_monthly_sales`), since the BRD explicitly names these tables and deviating risks mismatching a named requirement.
- **Primary keys vary by table shape**: single column when there's no time dimension (`ProductID`, `StoreID`), composite when there is (`(Year, Month)`, `(Region, Year, Month)`, etc.) — the key must cover every column that together makes a row unique.

### File locations
- `src/gold/schema.sql` — all six `CREATE TABLE` statements
- `src/gold/loadGold.py` — six load functions (`load_gold_monthly_sales`, `load_gold_region_sales`, `load_gold_customer_segment_sales`, `load_gold_product_performance`, `load_gold_store_performance`, `load_gold_category_sales`) + `main()`, runs all three schema.sql files (bronze, silver, gold in order) then all six load functions

## Current Focus / Where We Left Off
**The entire medallion pipeline is complete and tested: Bronze, Silver, and Gold, all verified against the BRD.** Only automation/scheduling remains, explicitly deferred by the user, not forgotten.

User has been working file-by-file, function-by-function, writing code themselves with review/feedback rather than being handed finished code — continue this style. Recurring issue throughout this build: edits agreed on in chat repeatedly failed to actually land in the real file on disk (happened with schema.sql multiple times, and loadGold.py became genuinely corrupted at one point with duplicated/interleaved content from schema.sql). Always ask to see the actual file contents (`cat filename`) before assuming a fix took effect, especially before running anything. Also watch for code that doesn't match the actual established schema (a fabricated function with invented columns appeared once during the silver build) — check substance, not just syntax.

## Documentation Habit (started this session)
User wants `CLAUDE.md`, `TODO.md`, and a formal Word doc (`ABC_Retail_Lakehouse_Documentation.docx`, structured like an academic capstone report: Planning / Requirements Analysis / System Design / Implementation / Testing / Conclusion) all updated together at each milestone, not just this file. No em dashes anywhere in the Word doc (user's stated preference across all written output). When a layer or major component finishes, update all three.

## Infrastructure / Deployment Decision — SUPERSEDED, see below
BRD does not specify infrastructure. Manager's initial suggestion was Google Cloud, user proposed AWS instead, manager agreed at the time. AWS was the originally confirmed target, but this was later revisited (see "Cloud Migration Decision (Actual)" below) once cost became a hard constraint: this is an unpaid personal learning project, and AWS's lowest realistic cost (tens of dollars/month, mostly QuickSight/Athena) plus Azure (~$262/month for the cheapest Fabric tier) were both ruled out. **MotherDuck was chosen instead, not AWS.** The plan/reasoning below (build locally first, prove out Bronze/Silver/Gold, keep code portable) still holds; only the cloud target itself changed.

Plan: build entirely locally first (Bronze, Silver, Gold, and whatever's needed for dashboards) using DuckDB, fully proven out, before any cloud migration. DuckDB is confirmed as the local engine, not just a placeholder. Keep current code portable in spirit (e.g. paths/filenames as parameters, not hardcoded; standard-ish SQL) but do not over-engineer for cloud before it's needed. The eventual migration changed the storage layer and database engine (local `warehouse.duckdb` to a MotherDuck-hosted DuckDB warehouse, `md:abc_retail`) and left scheduling as local/manual for now; core pipeline logic (hashing/reconciliation, full-refresh master data, star schema modeling) carried over unchanged, only the connection string in each script's `main()` changed.

## Cloud Migration Decision (Actual)
Four platforms were compared at this project's actual scale (~100MB warehouse, ~1M rows): AWS, Google Cloud, Azure, MotherDuck. AWS and Azure were ruled out on cost (see above). Between Google Cloud (BigQuery) and MotherDuck, MotherDuck was chosen because it is hosted DuckDB: the existing Bronze/Silver/Gold scripts need only a connection-string change, not a SQL dialect rewrite (BigQuery's dialect differs from DuckDB's in date functions, CSV loading, and the `generate_series` equivalent used for `dim_date`). MotherDuck's free "Lite" plan (10GB storage, 10 compute hours/month) comfortably covers this project.

For presenting the Gold layer as a dashboard, Streamlit was chosen over Power BI, Looker Studio, and Metabase. Power BI Desktop was ruled out because it has no native macOS version (this project is developed on a MacBook). Looker Studio was ruled out because it isn't in MotherDuck's supported integrations list. Metabase was ruled out because self-hosting adds setup friction (Docker/Java runtime) with no benefit for a single local user. Streamlit runs natively on macOS, connects to MotherDuck via the same Python `duckdb` client already used throughout the pipeline, and reuses the same chart types/colors as the presentation deck. Current requirement is presenting from a single MacBook with no external sharing, so `streamlit run app.py` (local only) satisfies this; deploying free to Streamlit Community Cloud remains available later if sharing is ever needed.

Working prototype: `streamlit_app/app.py` — connects to `warehouse.duckdb` locally for now (`DB_PATH` at the top of the file), documented one-line swap to MotherDuck (`duckdb.connect(f"md:abc_retail?motherduck_token={token}")` via `st.secrets`) once migration is further along. Filters (region, category, month range) run live SQL against `fact_sales` joined to the dimension tables rather than querying the pre-aggregated Gold tables, since that's what lets all three filters combine freely. One real bug found and fixed during testing: category bar colors were being assigned by row/sort position, so a category's color shifted depending on which categories were filtered in; fixed with a fixed `CATEGORY_COLOR_MAP` keyed by category name.

## Cloud Migration Progress (living status, update as phases complete)
- **Phase 1 (MotherDuck account + token): complete.** Token stored as an environment variable (`MOTHERDUCK_TOKEN` in `~/.zshrc`), never hardcoded.
- **Phase 2 (update pipeline scripts to point at MotherDuck): in progress.**
  - `src/bronze/loadMasterData.py`: migrated, connection changed to `duckdb.connect(f"md:abc_retail?motherduck_token={token}")`. Ran successfully; `raw_customers` (100,000), `raw_products` (15,000), `raw_stores` (500) all match local counts exactly.
  - `src/bronze/loadSales.py`: migrated, same connection pattern. Ran successfully; `load_log` shows all 6 monthly files processed.
  - `src/silver/loadSilverSales.py` and `src/gold/loadGold.py`: **migrated**, connection changed to the same `md:abc_retail?motherduck_token={token}` pattern. Both run successfully against MotherDuck.
- **Known open issue found during Phase 2 — RESOLVED**: MotherDuck's `bronze.raw_sales` had shown 1,081,201 rows against the local warehouse's 1,081,200, due to the `OrderID 999999` test artifact (see "Test artifact cleanup" note under Silver Layer below) being deleted from the local table but never from the source CSV. Fixed: removed the `OrderID 999999` / `OrderDate 2026-01-02` row from `data/raw/Sales/sales_202601.csv`, and ran the matching `DELETE FROM bronze.raw_sales WHERE OrderID = 999999 AND SourceFileName = 'sales_202601.csv'` on MotherDuck (confirmed the real, unrelated `OrderID 999999` in `sales_202606.csv` was untouched). `bronze.raw_sales` now correctly shows 1,081,200 rows on MotherDuck, matching local.
- **Phase 3 (re-run and reconcile all Gold tables on MotherDuck): complete.** Silver row counts on MotherDuck match local exactly: `silver_sales` 1,028,452, `dim_customer` 100,000, `dim_product` 15,000, `dim_store` 500, `dim_date` 181, `fact_sales` 1,028,452. All six Gold tables reconcile (`SUM(TotalOrders)` = 1,028,452 in every table); row counts: `gold_monthly_sales` 6, `gold_region_sales` 36, `gold_customer_segment_sales` 24 (see corrected segment count above), `gold_product_performance` 15,000, `gold_store_performance` 500, `gold_category_sales` 36.
- **Phase 4** (point `streamlit_app/app.py`'s `get_connection()` at MotherDuck) **not started — next up**.
- **Phase 5** (sharing/deployment) **not started**, not needed yet.

## Repo Structure (proposed, not yet created)
```
project/
├── data/
│   └── raw/              # source CSVs (gitignored)
├── src/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── docs/
│   └── ABC_Retail_BRD.pdf
├── warehouse.duckdb        # gitignored, generated by scripts
├── .gitignore
└── README.md
```

## Sales CSV Known Columns (from `sales_YYYYMM.csv`)
`OrderID, OrderDate, CustomerID, ProductID, StoreID, Region, Category, Quantity, UnitPrice, Discount, TotalAmount, PaymentMethod`

**CORRECTED**: `OrderID` is NOT globally unique. Originally believed to be unique (per user's early statement), but 21,201 exact duplicate pairs were discovered in `raw_sales` during Silver layer testing (see Silver Layer section above). `silver_sales` now deduplicates via `SELECT DISTINCT`. This affects any future bronze-level logic that assumed uniqueness, worth double-checking if that assumption resurfaces anywhere else.

Open questions not yet checked against real data:
- Is `OrderDate` format consistent across files? (No evidence of a problem so far; `TRY_CAST` failure count came back 0 during silver validation testing)
- Do column names/order ever drift between monthly files?

## Not Yet Started
- Automation/scheduling for bronze, silver, and gold scripts (deferred by user, not forgotten)

## Working Style Preferences
- Explain reasoning and tradeoffs, don't just hand over final code
- Ask clarifying/scoping questions before jumping to implementation
- When reviewing my code, give direct feedback rather than just validating
- Prefer incremental, scoped steps over solving everything at once
