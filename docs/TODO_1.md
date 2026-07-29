# TODO / Next Steps

## DONE — Bronze layer, sales
- [x] `schema.sql`: `bronze.raw_sales` + `bronze.load_log` tables, in `src/bronze/`
- [x] `get_file_hash`, `is_file_loaded`, `get_stored_hash`, `load_new_file`, `reconcile_changed_file`, `main` — all written and working
- [x] New-file loading tested (all 6 monthly files loaded, 1,081,200 total rows)
- [x] Safe-rerun tested (running multiple times with no changes = stable row count)
- [x] Changed-file reconciliation tested (added 1 row to `sales_202601.csv`, rerun added exactly 1 row, `load_log` hash + count updated correctly)

## DONE — Bronze layer, master data
- [x] `schema.sql`: `bronze.raw_customers`, `bronze.raw_products`, `bronze.raw_stores` tables added, each with a `PRIMARY KEY` on the ID column
- [x] `src/bronze/loadMasterData.py`: `load_master_data(table_name, filepath, conn)` (reusable, full refresh) + `main`
- [x] First load tested (100,000 customers / 15,000 products / 500 stores, matching real file row counts)
- [x] Safe-rerun tested (running multiple times = identical counts, no duplication or loss)

## DONE — Silver layer
- [x] `src/silver/schema.sql`: all six tables (`silver_sales`, `dim_customer`, `dim_product`, `dim_store`, `dim_date`, `fact_sales`)
- [x] `src/silver/loadSilverSales.py`: `load_silver_sales`, `load_dim_customer`, `load_dim_product`, `load_dim_store`, `load_dim_date`, `load_fact_sales`, `main` — all written and working
- [x] `silver_sales` validated against 5 rules (nulls, valid date, `TotalAmount` math check, referential integrity, no duplicate `OrderID`), tested at 1,028,452 rows
- [x] Discovered and fixed: 21,201 exact duplicate `OrderID` pairs in source data (real data quality issue, not a bug) via `SELECT DISTINCT`
- [x] Discovered and fixed: `999999` test artifact from earlier bronze testing collided with a real `OrderID`, removed from `raw_sales` directly, `load_log` corrected
- [x] All 4 dimension tables tested (`dim_customer` 100,000 / `dim_product` 15,000 / `dim_store` 500 / `dim_date` 181, generated via `generate_series`)
- [x] `fact_sales` tested (1,028,452 rows, matches `silver_sales` exactly)
- [x] Decided: no `FOREIGN KEY` constraints anywhere in silver, deliberate choice for cloud-readiness (most cloud warehouses don't enforce them)

## DONE — Gold layer
- [x] `src/gold/schema.sql`: all six tables (`gold_monthly_sales`, `gold_region_sales`, `gold_customer_segment_sales`, `gold_product_performance`, `gold_store_performance`, `gold_category_sales`)
- [x] `src/gold/loadGold.py`: all six load functions + `main` (runs bronze, silver, and gold schema.sql, then all six loads) — all written and working
- [x] `gold_monthly_sales` tested (6 rows, TotalOrders sums to 1,028,452)
- [x] `gold_region_sales` tested (36 rows, sums to 1,028,452; Region sourced from dim_store, a judgment call since BRD doesn't specify store vs. customer region)
- [x] `gold_customer_segment_sales` tested (24 rows, sums to 1,028,452 — CustomerSegment only has 4 real values (Gold/Silver/Standard/VIP), not 6, so 6 months x 4 segments = 24 is correct; earlier docs incorrectly said 36)
- [x] `gold_product_performance` tested (15,000 rows, sums to 1,028,452; introduced TotalCost/TotalProfit calculation via join to dim_product)
- [x] `gold_store_performance` tested (500 rows, sums to 1,028,452)
- [x] `gold_category_sales` tested (36 rows, sums to 1,028,452)
- [x] Investigated CustomerID DOUBLE vs INTEGER mismatch across layers — confirmed correct, not a bug (see CLAUDE.md for details), sales CSVs store IDs as "5127.0"-style strings, customers.csv stores clean integers

## Next up
- [ ] Automation: schedule `loadSales.py`, `loadMasterData.py`, `loadSilverSales.py`, and `loadGold.py` to run automatically (deferred earlier, still not started)

## Cloud migration (MotherDuck) — in progress, NOT AWS
Earlier plan targeted AWS (see old note below), superseded once cost ruled AWS and Azure out. MotherDuck + Streamlit chosen instead (free tier covers this project's scale). Full reasoning in `CLAUDE.md` under "Cloud Migration Decision (Actual)".
- [x] MotherDuck account created, access token generated, stored as `MOTHERDUCK_TOKEN` env var (never hardcoded)
- [x] `src/bronze/loadMasterData.py` migrated to MotherDuck, ran successfully, row counts match local (100,000 / 15,000 / 500)
- [x] `src/bronze/loadSales.py` migrated to MotherDuck, ran successfully, `load_log` shows all 6 files
- [x] **Fix `OrderID 999999` test artifact before migrating Silver**: removed the row from `sales_202601.csv` and ran the matching `DELETE` on MotherDuck's `bronze.raw_sales`. `raw_sales` now correctly shows 1,081,200 rows, matching local.
- [x] Migrate `src/silver/loadSilverSales.py` to MotherDuck (same connection-string pattern as the two scripts above) — ran successfully, all six tables match local row counts
- [x] Migrate `src/gold/loadGold.py` to MotherDuck — ran successfully
- [x] Re-run full reconciliation check on MotherDuck (SUM(TotalOrders) across all six Gold tables should equal `fact_sales` row count, same check used locally) — all six tables pass (1,028,452 each)
- [ ] Point `streamlit_app/app.py`'s `get_connection()` at MotherDuck instead of local `warehouse.duckdb` (swap documented in `streamlit_app/README.md`)
- [ ] Decide if/when to deploy to Streamlit Community Cloud (only needed if sharing becomes a requirement; not needed for local presentation)

## Dashboard prototype — done
- [x] Streamlit app built (`streamlit_app/app.py`), tested against real local `warehouse.duckdb`
- [x] Found and fixed a real bug: category chart colors were assigned by row/sort position instead of category name, causing colors to shift when filters changed. Fixed with a fixed `CATEGORY_COLOR_MAP`.
- [x] Delivered to and copied onto the user's MacBook (`streamlit_app/app.py`, `requirements.txt`, `README.md`)

## Open questions to check against real data
- Do column names/order ever drift between monthly sales files?
- Is `OrderDate` format consistent across all monthly sales files? Now confirmed clean, 0 rows failed `TRY_CAST` during silver validation testing.

## CORRECTION: OrderID is NOT globally unique
Earlier assumption (based on user's word) turned out to be wrong. 21,201 exact duplicate `OrderID` pairs found in real source data during Silver testing. `silver_sales` now dedupes via `SELECT DISTINCT`. Worth remembering if this assumption comes up again anywhere else.

## Gotchas hit during bronze/silver build (for reference)
- macOS Numbers app converts `.csv` to `.numbers` on open/save instead of editing in place — use a text editor (or VS Code) to edit CSVs directly, or explicitly "Export To → CSV" if using Numbers/Excel
- Easy to mix up shell prompt (`%`) vs Python interactive prompt (`>>>`) — shell commands like `python script.py` only work at `%`; Python code only works at `>>>`
- A fix agreed on in chat can fail to actually get saved to the file on disk (happened multiple times). When an error doesn't match the code being discussed, check the real file contents on disk (`cat filename`) before assuming a new bug
- `TO_CHAR` does not exist in DuckDB — use `MONTHNAME(date)` or `strftime(date, '%B')` instead
- Test data inserted during earlier development (e.g. a manually-added `OrderID` for testing reconciliation) can silently collide with real data later — clean up test rows once their purpose is served, or use an ID clearly outside the real range
- Watch for fabricated code that doesn't match the actual schema (a function once appeared with invented columns like `FirstName`/`Email`/`Phone` that don't exist in the real `customers.csv`) — check against the real, established schema, not just for syntax errors
- A file can become genuinely corrupted (duplicated/interleaved content from a different file pasted into the wrong place) rather than just missing an edit — if errors seem to come from a totally different part of the file than expected, `cat` the whole file rather than assuming just one line is wrong
- Table names for Gold tables should match the BRD exactly (`gold_monthly_sales`, `gold_category_sales`, etc.) even when the schema prefix makes it feel redundant — these are named requirements in the BRD, not free naming choices like bronze/silver table names were
- A type mismatch across layers (e.g. `DOUBLE` vs `INTEGER` on the same conceptual ID) isn't automatically a bug — check the actual source data before "fixing" it; in this case the mismatch was required, since two source files formatted the same ID differently
