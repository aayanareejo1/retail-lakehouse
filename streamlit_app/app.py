"""
ABC Retail - Gold Layer Dashboard
==================================

Run locally with:   streamlit run app.py

Data source
-----------
Connects to the MotherDuck warehouse (md:abc_retail). The token is read from
`.streamlit/secrets.toml` (motherduck_token), never hardcoded.

How to make changes
--------------------
- Filters (top of page):    edit the "Filters (top of page)" section in
                              main(). Each filter is a st.popover containing
                              a multiselect, so the button just shows the
                              filter name and the selected options only
                              appear once you click it open.
- City map:                  clicking a city marker sets st.session_state
                              ["selected_city"], which every query function
                              below applies as an extra filter on top of the
                              popover filters. "Clear city filter" resets it.
                              CITY_COORDS is hardcoded (dim_store has no
                              lat/lon columns), approximate, real-world
                              coordinates for the 17 cities that actually
                              appear in dim_store, checked against MotherDuck
                              directly before writing this. Each city is
                              drawn as a large semi-transparent circle
                              (an approximation of the city's area, not a
                              real administrative boundary, real boundary
                              polygons for these specific cities aren't
                              available as a reliable free dataset, checked
                              before deciding on this approach) with a fixed
                              color per city (CITY_COLOR_MAP, one Plotly
                              trace per city so a legend appears
                              automatically). Both size and opacity scale
                              with that city's sales, big and dark for a top
                              performer, small and light for a low one.
- Visual style:               inject_css() near the top of main() adds
                              card-style containers, a pill look for the
                              popover filter buttons, and custom KPI cards
                              in place of plain st.metric. It targets
                              Streamlit's internal data-testid attributes,
                              which can change between Streamlit versions,
                              if the layout looks off after an upgrade,
                              check this function first.
- Profit color:               profit_color() returns green for >= 0, red
                              for negative. Used on the Total profit KPI
                              card and the TotalProfit column in both
                              performance tables (via pandas Styler).
- KPI numbers:               edit the "Headline numbers" section
- Charts:                    each chart is its own function below - edit
                              colors, chart type, or add a new one by
                              copying the pattern
- Performance tables:        product and store performance are sortable
                              tables (st.dataframe), limited to a top-N
                              slice (see the "Show top N" slider) so they
                              don't render as huge lists
- Colors:                    all defined once at the top in PALETTE, change
                              there and every chart updates
"""

import duckdb
import pandas as pd
import plotly.graph_objects as go
import plotly.colors as pcolors
import streamlit as st

# ---------------------------------------------------------------------------
# Palette (same colors used in the presentation deck, validated for
# colorblind-safe adjacent contrast - see the dataviz skill if you touch these)
# ---------------------------------------------------------------------------
PALETTE = {
    "blue": "#2a78d6",
    "orange": "#eb6834",
    "aqua": "#1baf7a",
    "yellow": "#eda100",
    "magenta": "#e87ba4",
    "green": "#008300",
}
CATEGORICAL = list(PALETTE.values())

CATEGORY_COLOR_MAP = {
    "Beauty": PALETTE["magenta"],
    "Electronics": PALETTE["yellow"],
    "Fashion": PALETTE["blue"],
    "Food": PALETTE["aqua"],
    "Home": PALETTE["orange"],
    "Sports": PALETTE["green"],
}

SEGMENT_COLOR_MAP = {
    "Gold": PALETTE["yellow"],
    "Silver": PALETTE["blue"],
    "Standard": PALETTE["aqua"],
    "VIP": PALETTE["magenta"],
}

INK = "#0b0b0b"
SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SURFACE = "#fcfcfb"

# Status colors, reserved for profit/loss, kept separate from the
# categorical palette above so they never get reused as a "7th category".
STATUS_GREEN = PALETTE["green"]
STATUS_RED = "#c23b3b"


def profit_color(value):
    return STATUS_GREEN if value >= 0 else STATUS_RED


# Approximate real-world coordinates for the 17 cities confirmed present in
# silver.dim_store (checked via a direct MotherDuck query before writing
# this, not assumed). dim_store itself has no lat/lon columns, this is a
# static lookup, not derived from the warehouse.
CITY_COORDS = {
    "Abha": (18.2465, 42.5117),
    "Al Kharj": (24.1550, 47.3350),
    "Buraydah": (26.3260, 43.9750),
    "Dammam": (26.4207, 50.0888),
    "Dhahran": (26.2361, 50.1046),
    "Diriyah": (24.7332, 46.5758),
    "Hail": (27.5114, 41.7208),
    "Jazan": (16.8894, 42.5706),
    "Jeddah": (21.4858, 39.1925),
    "Khamis Mushait": (18.3000, 42.7333),
    "Khobar": (26.2794, 50.2083),
    "Madinah": (24.5247, 39.5692),
    "Makkah": (21.3891, 39.8579),
    "Riyadh": (24.7136, 46.6753),
    "Tabuk": (28.3998, 36.5715),
    "Taif": (21.2703, 40.4158),
    "Yanbu": (24.0895, 38.0618),
}

_CITY_NAMES_SORTED = sorted(CITY_COORDS.keys())
_ALPHABET = pcolors.qualitative.Alphabet
CITY_COLOR_MAP = {city: _ALPHABET[i % len(_ALPHABET)] for i, city in enumerate(_CITY_NAMES_SORTED)}

SAUDI_BOUNDS = dict(west=34.0, east=56.5, south=15.0, north=32.5)

st.set_page_config(page_title="ABC Retail - Gold Layer Dashboard", layout="wide")


def inject_css():
    """Card-style containers, pill-shaped popover filters, and a
    modernized font stack. Targets Streamlit's internal data-testid
    attributes (stVerticalBlockBorderWrapper for st.container(border=True),
    stPopover for the filter buttons), which are not part of Streamlit's
    public API and can change between versions. If a future Streamlit
    upgrade makes the layout look wrong, check this function first."""
    st.markdown(f"""
    <style>
    html, body, [class*="css"] {{
        font-family: -apple-system, "Segoe UI", Arial, sans-serif;
    }}
    .stApp {{
        background-color: {SURFACE};
    }}
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        border-radius: 16px !important;
        border: 1px solid #e7e8ec !important;
        box-shadow: 0 1px 2px rgba(20,21,26,0.04), 0 8px 24px rgba(20,21,26,0.06);
        background-color: #ffffff;
        padding: 6px 4px;
    }}
    div[data-testid="stPopover"] > button {{
        border-radius: 999px !important;
        border: 1px solid #e7e8ec !important;
        box-shadow: 0 1px 2px rgba(20,21,26,0.04), 0 8px 24px rgba(20,21,26,0.06);
        padding: 6px 16px !important;
    }}
    .kpi-card {{
        background: #ffffff; border: 1px solid #e7e8ec; border-radius: 16px;
        padding: 14px 16px 12px; box-shadow: 0 1px 2px rgba(20,21,26,0.04), 0 8px 24px rgba(20,21,26,0.06);
    }}
    .kpi-label {{
        font-size: 11px; font-weight: 700; text-transform: uppercase;
        letter-spacing: .04em; color: {MUTED};
    }}
    .kpi-value {{
        font-size: 22px; font-weight: 700; margin-top: 6px; letter-spacing: -0.01em;
        color: {INK};
    }}
    </style>
    """, unsafe_allow_html=True)


def kpi_card(label, value, color=None):
    color = color or INK
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value" style="color:{color};">{value}</div>
        </div>
    """, unsafe_allow_html=True)


def style_profit_column(df):
    """Colors the TotalProfit column green/red by sign. Returns a pandas
    Styler, which st.dataframe renders directly."""
    return df.style.map(lambda v: f"color: {profit_color(v)}; font-weight: 600;", subset=["TotalProfit"])


# ---------------------------------------------------------------------------
# Data access
# ---------------------------------------------------------------------------
@st.cache_resource
def get_connection():
    token = st.secrets["motherduck_token"]
    return duckdb.connect(f"md:abc_retail?motherduck_token={token}")


@st.cache_data
def load_filter_options():
    conn = get_connection()
    regions = conn.execute("SELECT DISTINCT Region FROM silver.dim_store ORDER BY 1").df()["Region"].tolist()
    categories = conn.execute("SELECT DISTINCT Category FROM silver.dim_product ORDER BY 1").df()["Category"].tolist()
    segments = conn.execute("SELECT DISTINCT CustomerSegment FROM silver.dim_customer ORDER BY 1").df()["CustomerSegment"].tolist()
    genders = conn.execute("SELECT DISTINCT Gender FROM silver.dim_customer ORDER BY 1").df()["Gender"].tolist()
    months = conn.execute("SELECT DISTINCT Year, Month FROM silver.dim_date ORDER BY 1, 2").df()
    return regions, categories, segments, genders, months


def _sql_list(values):
    return "'" + "','".join(values) + "'"


def _base_where(regions, categories, segments, genders, month_keys, city):
    month_list = ",".join(str(m) for m in month_keys)
    clause = f"""
        s.Region IN ({_sql_list(regions)})
        AND p.Category IN ({_sql_list(categories)})
        AND c.CustomerSegment IN ({_sql_list(segments)})
        AND c.Gender IN ({_sql_list(genders)})
        AND (d.Year * 100 + d.Month) IN ({month_list})
    """
    if city:
        clause += f" AND s.City = '{city}'"
    return clause


@st.cache_data
def query_filtered(regions, categories, segments, genders, month_keys, city):
    """Live SQL against fact_sales + dimensions, filtered by the popover
    selections plus an optional city (set by clicking the map). Same join
    pattern the Gold layer scripts use, just parameterized instead of
    pre-aggregated, so every filter combines freely."""
    conn = get_connection()
    query = f"""
        SELECT
            d.Year, d.Month, d.MonthName,
            s.Region,
            p.Category,
            c.CustomerSegment,
            c.Gender,
            f.Quantity,
            f.TotalAmount,
            f.CustomerID,
            p.Cost AS ProductCost
        FROM silver.fact_sales f
        JOIN silver.dim_store s ON f.StoreID = s.StoreID
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        JOIN silver.dim_customer c ON f.CustomerID = c.CustomerID
        WHERE {_base_where(regions, categories, segments, genders, month_keys, city)}
    """
    return conn.execute(query).df()


@st.cache_data
def query_city_sales(regions, categories, segments, genders, month_keys):
    """Sales aggregated by city, for the map. Deliberately does not take a
    city filter itself, this is what populates the map you click on."""
    conn = get_connection()
    query = f"""
        SELECT
            s.City,
            s.Region,
            COUNT(*) AS TotalOrders,
            SUM(f.TotalAmount) AS TotalSales
        FROM silver.fact_sales f
        JOIN silver.dim_store s ON f.StoreID = s.StoreID
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        JOIN silver.dim_customer c ON f.CustomerID = c.CustomerID
        WHERE {_base_where(regions, categories, segments, genders, month_keys, None)}
        GROUP BY s.City, s.Region
    """
    return conn.execute(query).df()


@st.cache_data
def query_product_performance(regions, categories, segments, genders, month_keys, city, top_n):
    conn = get_connection()
    query = f"""
        SELECT
            p.ProductID,
            p.ProductName,
            p.Category,
            p.Brand,
            SUM(f.Quantity) AS UnitsSold,
            COUNT(*) AS TotalOrders,
            SUM(f.TotalAmount) AS TotalSales,
            SUM(f.Quantity * p.Cost) AS TotalCost,
            SUM(f.TotalAmount - (f.Quantity * p.Cost)) AS TotalProfit
        FROM silver.fact_sales f
        JOIN silver.dim_store s ON f.StoreID = s.StoreID
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        JOIN silver.dim_customer c ON f.CustomerID = c.CustomerID
        WHERE {_base_where(regions, categories, segments, genders, month_keys, city)}
        GROUP BY p.ProductID, p.ProductName, p.Category, p.Brand
        ORDER BY TotalSales DESC
        LIMIT {top_n}
    """
    return conn.execute(query).df()


@st.cache_data
def query_store_performance(regions, categories, segments, genders, month_keys, city, top_n):
    conn = get_connection()
    query = f"""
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
            SUM(f.TotalAmount - (f.Quantity * p.Cost)) AS TotalProfit
        FROM silver.fact_sales f
        JOIN silver.dim_store s ON f.StoreID = s.StoreID
        JOIN silver.dim_product p ON f.ProductID = p.ProductID
        JOIN silver.dim_date d ON f.OrderDate = d.FullDate
        JOIN silver.dim_customer c ON f.CustomerID = c.CustomerID
        WHERE {_base_where(regions, categories, segments, genders, month_keys, city)}
        GROUP BY s.StoreID, s.StoreName, s.Region, s.City
        ORDER BY TotalSales DESC
        LIMIT {top_n}
    """
    return conn.execute(query).df()


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def chart_layout(fig, title):
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=INK, family="Arial"), x=0),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        font=dict(color=SECONDARY, family="Arial"),
        margin=dict(l=10, r=10, t=50, b=10),
        showlegend=False,
    )
    fig.update_xaxes(showgrid=False, linecolor=MUTED)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False)
    return fig


def render_monthly_trend(df):
    monthly = df.groupby(["Year", "Month", "MonthName"], as_index=False)["TotalAmount"].sum()
    monthly = monthly.sort_values(["Year", "Month"])
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=monthly["MonthName"], y=monthly["TotalAmount"],
        mode="lines+markers",
        line=dict(color=PALETTE["blue"], width=2),
        marker=dict(size=8, color=PALETTE["blue"], line=dict(color="#ffffff", width=2)),
        hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>",
    ))
    st.plotly_chart(chart_layout(fig, "Monthly sales trend"), width='stretch')


def render_category_chart(df):
    cat = df.groupby("Category", as_index=False)["TotalAmount"].sum().sort_values("TotalAmount", ascending=True)
    colors = [CATEGORY_COLOR_MAP.get(c, MUTED) for c in cat["Category"]]
    fig = go.Figure(go.Bar(
        x=cat["TotalAmount"], y=cat["Category"], orientation="h",
        marker_color=colors,
        hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>",
    ))
    st.plotly_chart(chart_layout(fig, "Sales by category"), width='stretch')


def render_segment_chart(df):
    seg = df.groupby("CustomerSegment", as_index=False)["TotalAmount"].sum().sort_values("TotalAmount", ascending=True)
    colors = [SEGMENT_COLOR_MAP.get(s, MUTED) for s in seg["CustomerSegment"]]
    fig = go.Figure(go.Bar(
        x=seg["TotalAmount"], y=seg["CustomerSegment"], orientation="h",
        marker_color=colors,
        hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>",
    ))
    st.plotly_chart(chart_layout(fig, "Sales by customer segment"), width='stretch')


def render_city_map(city_df, selected_city):
    """Interactive, zoomable map (Carto Positron tiles, no token needed),
    locked to a Saudi Arabia bounding box. Each city is one Plotly trace, a
    large semi-transparent circle centered on CITY_COORDS, so Plotly
    auto-generates a legend (one entry per trace/city) and each city keeps
    a fixed, distinct color regardless of filters. Both size and opacity
    scale with that city's sales, big and dark for a top performer, small
    and light for a low one, and the circle itself is a visual
    approximation of the city, not its real administrative boundary.
    Returns the raw plotly_chart selection event so main() can react to a
    click without this function needing to know about session_state."""
    city_df = city_df.copy()
    city_df["Lat"] = city_df["City"].map(lambda c: CITY_COORDS.get(c, (None, None))[0])
    city_df["Lon"] = city_df["City"].map(lambda c: CITY_COORDS.get(c, (None, None))[1])
    missing = city_df[city_df["Lat"].isna()]["City"].tolist()
    if missing:
        st.caption(f"No coordinates on file for: {', '.join(missing)}, excluded from the map.")
    city_df = city_df.dropna(subset=["Lat", "Lon"])

    max_sales = city_df["TotalSales"].max() if len(city_df) else 1
    min_sales = city_df["TotalSales"].min() if len(city_df) else 0
    sales_range = (max_sales - min_sales) or 1
    fig = go.Figure()
    for row in city_df.itertuples():
        is_selected = row.City == selected_city
        rel = (row.TotalSales - min_sales) / sales_range
        size = 16 + 26 * rel
        opacity = 0.30 + 0.65 * rel
        fig.add_trace(go.Scattermapbox(
            lat=[row.Lat], lon=[row.Lon],
            mode="markers",
            marker=dict(
                size=(size + 6) if is_selected else size,
                color=CITY_COLOR_MAP.get(row.City, MUTED),
                opacity=min(opacity, 1.0),
            ),
            name=row.City,
            legendgroup=row.City,
            customdata=[[row.City, row.Region, row.TotalSales]],
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>$%{customdata[2]:,.0f}<extra></extra>",
        ))

    fig.update_layout(
        mapbox=dict(
            style="carto-positron",
            center=dict(lat=24.5, lon=45.0),
            zoom=4.6,
            bounds=SAUDI_BOUNDS,
        ),
        margin=dict(l=0, r=140, t=30, b=0),
        title=dict(text="Sales by city (click a city to filter the whole page)", font=dict(size=16, color=INK, family="Arial"), x=0),
        legend=dict(title=dict(text="City"), font=dict(size=11)),
        height=560,
    )
    return st.plotly_chart(fig, width='stretch', on_select="rerun", selection_mode="points", key="city_map")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    inject_css()

    regions_all, categories_all, segments_all, genders_all, months_df = load_filter_options()
    month_labels = [f"{int(r.Year)}-{int(r.Month):02d}" for r in months_df.itertuples()]

    # ---- Filters (top of page, above the title) ----
    f1, f2, f3, f4, f5 = st.columns(5)
    with f1:
        with st.popover("Region", width='stretch'):
            sel_regions = st.multiselect("Region", regions_all, default=regions_all, label_visibility="collapsed")
    with f2:
        with st.popover("Category", width='stretch'):
            sel_categories = st.multiselect("Category", categories_all, default=categories_all, label_visibility="collapsed")
    with f3:
        with st.popover("Customer segment", width='stretch'):
            sel_segments = st.multiselect("Customer segment", segments_all, default=segments_all, label_visibility="collapsed")
    with f4:
        with st.popover("Gender", width='stretch'):
            sel_genders = st.multiselect("Gender", genders_all, default=genders_all, label_visibility="collapsed")
    with f5:
        with st.popover("Months", width='stretch'):
            sel_months = st.multiselect("Months", month_labels, default=month_labels, label_visibility="collapsed")

    if not sel_regions or not sel_categories or not sel_segments or not sel_genders or not sel_months:
        st.warning("Select at least one option in every filter (Region, Category, Customer segment, Gender, Months).")
        return

    selected_city = st.session_state.get("selected_city")
    if selected_city:
        b1, b2 = st.columns([6, 1])
        b1.info(f"Filtered to city: {selected_city}")
        if b2.button("Clear city filter"):
            st.session_state["selected_city"] = None
            st.rerun()

    st.write("")

    month_keys = tuple(sorted(int(m.replace("-", "")) for m in sel_months))
    filter_args = (tuple(sel_regions), tuple(sel_categories), tuple(sel_segments), tuple(sel_genders), month_keys)
    df = query_filtered(*filter_args, selected_city)

    st.title("ABC Retail - Gold Layer Dashboard")
    st.caption("Live query against the Bronze -> Silver -> Gold warehouse. Built during an SNB internship using a fictional retail chain.")

    # ---- Headline numbers (custom KPI cards, profit colored green/red) ----
    total_sales = df["TotalAmount"].sum()
    total_orders = len(df)
    total_units = df["Quantity"].sum()
    active_customers = df["CustomerID"].nunique()
    total_cost = (df["Quantity"] * df["ProductCost"]).sum()
    total_profit = total_sales - total_cost

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        kpi_card("Total sales", f"${total_sales / 1e6:,.1f}M")
    with c2:
        kpi_card("Total orders", f"{total_orders:,}")
    with c3:
        kpi_card("Units sold", f"{total_units:,}")
    with c4:
        kpi_card("Active customers", f"{active_customers:,}")
    with c5:
        kpi_card("Total cost", f"${total_cost / 1e6:,.1f}M")
    with c6:
        kpi_card("Total profit", f"${total_profit / 1e6:,.1f}M", color=profit_color(total_profit))

    st.write("")

    # ---- Charts (each in a card container) ----
    with st.container(border=True):
        render_monthly_trend(df)

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            render_category_chart(df)
    with col2:
        with st.container(border=True):
            render_segment_chart(df)

    # City map: uses only the popover filters, not the city filter itself,
    # so every city always shows up regardless of which one is selected.
    with st.container(border=True):
        city_df = query_city_sales(*filter_args)
        map_event = render_city_map(city_df, selected_city)
    if map_event and map_event.selection and map_event.selection.get("points"):
        clicked_city = map_event.selection["points"][0]["customdata"][0]
        if clicked_city != selected_city:
            st.session_state["selected_city"] = clicked_city
            st.rerun()

    st.write("")

    # ---- Performance tables (product, store), profit colored green/red ----
    top_n = st.slider("Show top N (products and stores)", min_value=5, max_value=50, value=10, step=5)

    with st.container(border=True):
        st.subheader(f"Top {top_n} products by sales")
        product_df = query_product_performance(*filter_args, selected_city, top_n)
        st.dataframe(style_profit_column(product_df), width='stretch', hide_index=True)

    with st.container(border=True):
        st.subheader(f"Top {top_n} stores by sales")
        store_df = query_store_performance(*filter_args, selected_city, top_n)
        st.dataframe(style_profit_column(store_df), width='stretch', hide_index=True)

    st.write("")
    with st.expander("View underlying rows"):
        st.dataframe(df.head(1000))


if __name__ == "__main__":
    main()
