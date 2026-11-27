# Retail Data Lakehouse

A Bronze/Silver/Gold data lakehouse pipeline for a fictional Saudi retail chain, built during my internship at Saudi National Bank (SNB) with my manager on the ETL team.

ABC Retail receives monthly sales exports and customer/product/store master data as flat CSV files, with no validation, no history, and no way to answer a question like "which region performed best last month" without opening files by hand. This project builds a pipeline that ingests that raw data, validates and cleans it, models it into a star schema, and produces business ready reporting tables, then presents them through a live dashboard.

## Background

- **Situation and task**: ABC Retail needed raw monthly exports turned into trusted reporting data.
- **Action**: Engineered the pipeline in Python and DuckDB with my manager on SNB's ETL team during summer 2026, using the medallion architecture, SHA 256 change detection and a SQL validation layer, so every run is repeatable and checked.
- **Result**: The pipeline processes over 1 million rows with zero duplicate loads, and it caught 21,201 duplicate orders plus mismatched ID types that were breaking joins.
- **Next step**: Improved the project in my CPS510 databases course in fall 2026, rebuilding the model in Oracle normalized to BCNF with a team of three, so one dataset serves both analytics and a fully normalized database. This repository holds the Python and DuckDB version.

## Features

- **Bronze layer**: raw data loaded exactly as received. Monthly sales files use file level hash detection (new / unchanged / changed) so rerunning the pipeline never duplicates data; master data (customers, products, stores) uses a full refresh pattern since it represents current state, not history.
- **Silver layer**: cleaned, validated data modeled into a star schema (`dim_customer`, `dim_product`, `dim_store`, `dim_date`, `fact_sales`). Validation covers null checks, date parsing, a `TotalAmount` math check, referential integrity, and removal of exact duplicate order rows found in the source data.
- **Gold layer**: six business ready reporting tables (monthly, regional, customer segment, product, store, and category sales performance), matching the project's Business Requirements Document exactly. Every table is reconciled against `fact_sales`'s row count to confirm no orders were lost or double counted.
- **Cloud warehouse**: migrated from a local DuckDB file to MotherDuck (hosted DuckDB), chosen after comparing it against AWS, Azure, and Google Cloud at this project's actual scale. MotherDuck's free tier covers it with no rewrite of the pipeline SQL.
- **Interactive dashboard**: a Streamlit app querying the Gold/Silver layers live, with region, category, customer segment, gender, and month filters, an interactive city level sales map of Saudi Arabia, and top N product/store performance tables with profit shown in green/red.

## Tech stack

| Layer | Technology |
|---|---|
| Orchestration / scripting | Python |
| Query engine | DuckDB (SQL in Python), hosted on MotherDuck |
| Database structure | One warehouse, three schemas: `bronze`, `silver`, `gold` |
| Dashboard | Streamlit + Plotly |
| Version control | Git / GitHub (code only; data files and the local `.duckdb` file are gitignored) |

## Getting started

### Prerequisites

- Python 3.10+
- A [MotherDuck](https://motherduck.com) account and access token (free tier)

### 1. Clone and install

```bash
git clone https://github.com/aayanareejo1/retail-lakehouse.git
cd retail-lakehouse
python3 -m venv venv
source venv/bin/activate
pip install -r streamlit_app/requirements.txt
```

### 2. Configure your MotherDuck token

Set it as an environment variable for the pipeline scripts:

```bash
export MOTHERDUCK_TOKEN="your_token_here"
```

For the dashboard, create `streamlit_app/.streamlit/secrets.toml` (gitignored, never commit it):

```toml
motherduck_token = "your_token_here"
```

### 3. Add your source data

Place the raw CSVs under `data/raw/` (gitignored, not included in this repo):

```
data/raw/customers.csv
data/raw/products.csv
data/raw/stores.csv
data/raw/Sales/sales_YYYYMM.csv
```

### 4. Run the pipeline

```bash
python src/bronze/loadMasterData.py
python src/bronze/loadSales.py
python src/silver/loadSilverSales.py
python src/gold/loadGold.py
```

### 5. Run the dashboard

```bash
cd streamlit_app
streamlit run app.py
```

## Project structure

```
retail-lakehouse/
├── data/
│   └── raw/                 # source CSVs (gitignored)
├── src/
│   ├── bronze/               # schema.sql, loadSales.py, loadMasterData.py
│   ├── silver/                # schema.sql, loadSilverSales.py
│   └── gold/                  # schema.sql, loadGold.py
├── streamlit_app/
│   ├── app.py                 # dashboard
│   ├── requirements.txt
│   └── .streamlit/            # secrets.toml (gitignored)
├── docs/
│   ├── ABC_Retail_BRD.pdf                       # business requirements
│   └── ABC_Retail_Lakehouse_Documentation.docx  # full project documentation
└── .gitignore
```

## Security

- `MOTHERDUCK_TOKEN` is read from an environment variable, never hardcoded.
- `streamlit_app/.streamlit/secrets.toml` is gitignored. Create your own from the example above, never commit it.
- Raw data files and the local `warehouse.duckdb` file are gitignored, not part of version control.

## License

MIT
