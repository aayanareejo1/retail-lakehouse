# ABC Retail — Gold Layer Dashboard (Streamlit prototype)

A working preview of the dashboard discussed for presenting the Gold layer, live-queried
against the warehouse instead of static charts.

## Run it on your Mac

```bash
cd streamlit_app
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# copy your real warehouse.duckdb into this folder, or edit DB_PATH in app.py
cp /path/to/your/project/warehouse.duckdb .

streamlit run app.py
```

It opens in your browser at `http://localhost:8501`. Closing the terminal stops it,
since this is running locally, nothing is shared until you deploy it.

## What you're looking at

- Sidebar: region, category, and month-range filters. These run a live SQL query
  against `fact_sales` joined to the dimension tables, the same join pattern your
  Gold layer scripts use, just parameterized instead of pre-aggregated. That's
  what lets all three filters combine freely, which the pre-aggregated Gold
  tables alone can't do (each one groups by a different dimension).
- Four headline numbers, computed from whatever's currently filtered.
- Three charts: monthly trend, category, region — same chart types and color
  palette as the presentation deck.
- An expandable raw data table at the bottom.

## How to make changes

- **Filters**: edit the "Sidebar filters" section in `main()`. To add a new filter
  (e.g. customer segment), add a `st.sidebar.multiselect(...)` call and a matching
  `WHERE` clause in `query_filtered()`.
- **Headline numbers**: edit the block right after `df = query_filtered(...)` in
  `main()`. Add a new `st.metric(...)` call in the `c1, c2, c3, c4` row (or add a
  5th column) for a new number.
- **Charts**: each chart is its own function (`render_monthly_trend`,
  `render_category_chart`, `render_region_chart`). Copy one of these as a template
  to add a new chart, then call it from `main()`.
- **Colors**: everything pulls from `PALETTE` and `CATEGORY_COLOR_MAP` at the top
  of the file. Change a color there and every chart that uses it updates.
  `CATEGORY_COLOR_MAP` exists so a category always gets the same color regardless
  of which categories are currently filtered in or their sort order — don't
  assign chart colors by row position, that's a real bug we caught and fixed
  while building this (colors were shuffling as filters changed).

## Moving to MotherDuck

Right now `DB_PATH` in `app.py` points at a local `warehouse.duckdb` file so you
can preview this without setting up MotherDuck first. Once the migration happens,
change `get_connection()`:

```python
@st.cache_resource
def get_connection():
    token = st.secrets["motherduck_token"]  # set this in .streamlit/secrets.toml, never hardcode it
    return duckdb.connect(f"md:abc_retail?motherduck_token={token}")
```

Everything else in the file (queries, charts, filters) stays the same, since
MotherDuck speaks the same SQL as local DuckDB.

## Deploying so your manager can open it

When you're ready to share it rather than just present locally:

1. Push this folder to a GitHub repo (the `warehouse.duckdb` file should NOT be
   committed if you've moved to MotherDuck, the app will read from MotherDuck
   directly instead).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in, and point it
   at the repo. It builds and hosts the app for free.
3. Add your MotherDuck token as a secret in the Streamlit Cloud app settings, not
   in the code.

You'll get a public URL your manager can open directly.
