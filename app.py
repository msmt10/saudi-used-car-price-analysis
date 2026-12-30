import json

import altair as alt
import pandas as pd
import streamlit as st

from analysis_tasks import TrimComparison, clean_data, group_regions, load_data

st.set_page_config(page_title="Saudi Used Car Prices", page_icon="🚗", layout="wide")

# ---------- Settings ----------

BLUE = "#338CED"
ORANGE = "#E76624"
CARD = "#0E2340"
GRID = "#1E3A5F"
TEXT = "#EAF1FA"
MUTED = "#9DB2CC"
MIN_LISTINGS = 5  # groups smaller than this are hidden, because their median is unreliable

# Where each city is on the map: (longitude, latitude)
CITIES = {
    "Riyadh": (46.68, 24.71), "Dammam": (50.10, 26.43), "Jeddah": (39.19, 21.49),
    "Al-Medina": (39.61, 24.47), "Qassim": (43.97, 26.33), "Al-Ahsa": (49.59, 25.38),
    "Makkah": (39.83, 21.39), "Aseer": (42.60, 19.10), "Tabouk": (36.57, 28.38),
    "Taef": (40.42, 21.27), "Khobar": (50.20, 26.22), "Jubail": (49.66, 27.01),
    "Jazan": (42.55, 16.89), "Abha": (42.51, 18.22), "Hail": (41.69, 27.52),
    "Hafar Al-Batin": (45.96, 28.43), "Al-Baha": (41.47, 20.01), "Yanbu": (38.06, 24.09),
    "Najran": (44.13, 17.49), "Al-Jouf": (39.87, 29.81), "Al-Namas": (42.13, 19.12),
    "Arar": (41.02, 30.98), "Qurayyat": (37.34, 31.33), "Besha": (42.60, 20.00),
    "Wadi Dawasir": (44.78, 20.46), "Sakaka": (40.21, 29.97), "Sabya": (42.63, 17.15),
}

# Your notebook's results: how much R² drops when each attribute is removed
R2_DROPS = {
    "Age + mileage together": 0.304, "Engine size": 0.148, "Make": 0.108, "Car age": 0.102,
    "Mileage": 0.044, "Trim": 0.022, "Region": 0.004, "Origin": 0.001, "Gear type": 0.001,
}

# config.toml sets the colors. This only fills the cards and trims the empty space around the page.
st.html(f"""
<style>
  [class*="st-key-card"], [data-testid="stMetric"] {{ background: {CARD}; }}
  .stMainBlockContainer {{ padding: 3rem 2.5rem 2rem; }}
</style>
""")


# ---------- Data ----------

@st.cache_data
def get_cars():
    cars, _ = clean_data(load_data("UsedCarsSA_Unclean_EN.csv"))
    cars = group_regions(cars)
    cars["Options"] = cars["Options"].fillna("Unknown")
    # Two Toyota names were translated wrongly: فورتشنر (Fortuner) and سيكويا (Sequoia)
    cars["Type"] = cars["Type"].replace({"Furniture": "Fortuner", "Ciocca": "Sequoia"})
    return cars


@st.cache_data
def get_trim_gaps():
    """Your Q2 comparison, using the same cars as the notebook."""
    cars = get_cars()
    usable = cars[(cars["Options"] != "Unknown") & ~cars["Low_Mileage_Flag"]]
    return TrimComparison().run(usable)


@st.cache_data
def get_outline():
    with open("saudi_outline.json") as file:
        return json.load(file)


def price_summary(data, columns):
    """Median price per group, without the very small groups."""
    summary = data.groupby(columns)["Price"].agg(
        Price="median",
        Low=lambda prices: prices.quantile(0.25),
        High=lambda prices: prices.quantile(0.75),
        Listings="size",
    )
    return summary[summary["Listings"] >= MIN_LISTINGS].reset_index()


# ---------- Charts ----------

def style(chart, height):
    """Give every chart the same look."""
    return (
        chart.properties(height=height, background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor=GRID,
            tickColor=GRID, labelFontSize=12, titleFontSize=12, titleFontWeight="normal",
        )
        .configure_legend(labelColor=MUTED, titleColor=MUTED, titleFontWeight="normal")
    )


def donut(share):
    """A ring that is filled up to `share` (0 to 1)."""
    parts = pd.DataFrame({"part": ["yes", "no"], "value": [share, 1 - share]})
    ring = alt.Chart(parts).mark_arc(innerRadius=40, outerRadius=52, cornerRadius=4).encode(
        theta=alt.Theta("value", stack=True),
        order=alt.Order("part", sort="descending"),
        color=alt.Color("part", legend=None, scale=alt.Scale(domain=["yes", "no"], range=[BLUE, GRID])),
        tooltip=alt.value(None),
    )
    label = alt.Chart(pd.DataFrame({"text": [f"{share:.0%}"]})).mark_text(
        size=22, fontWeight="bold", color=TEXT
    ).encode(text="text")
    return style(ring + label, 125)


def city_map(data):
    cities = data.groupby("Region")["Price"].agg(Listings="size", Price="median").reset_index()
    cities["lon"] = cities["Region"].map(lambda city: CITIES.get(city, (None, None))[0])
    cities["lat"] = cities["Region"].map(lambda city: CITIES.get(city, (None, None))[1])
    cities = cities.dropna(subset=["lon"]).sort_values("Listings", ascending=False)

    country = alt.Chart(alt.Data(values=get_outline())).mark_geoshape(fill="#16355F", stroke="#3B6BA5")
    base = alt.Chart(cities).encode(longitude="lon:Q", latitude="lat:Q")
    circles = base.mark_circle(color=BLUE, opacity=0.75, stroke=TEXT, strokeWidth=1).encode(
        size=alt.Size("Listings", scale=alt.Scale(range=[30, 1500]), legend=None),
        tooltip=[
            alt.Tooltip("Region", title="City"),
            alt.Tooltip("Listings", format=","),
            alt.Tooltip("Price", title="Median price (SAR)", format=",.0f"),
        ],
    )
    main_cities = base.transform_filter(
        alt.FieldOneOfPredicate("Region", ["Riyadh", "Jeddah", "Dammam"])
    )
    names = main_cities.mark_text(dy=-27, size=13, fontWeight="bold", color=TEXT).encode(text="Region")
    return style((country + circles + names).project("mercator"), 370)


def year_chart(data):
    years = price_summary(data, "Year")
    if years.empty:
        return None
    # Years without enough listings stay empty, so the line breaks there
    all_years = range(years["Year"].min(), years["Year"].max() + 1)
    years = years.set_index("Year").reindex(all_years).reset_index()

    base = alt.Chart(years).encode(
        x=alt.X("Year:Q", title="Model year", scale=alt.Scale(nice=False),
                axis=alt.Axis(format="d", grid=False, tickMinStep=1)),
    )
    band = base.mark_area(color=BLUE, opacity=0.18).encode(
        y=alt.Y("Low:Q", title="SAR", axis=alt.Axis(format="~s")), y2="High:Q"
    )
    line = base.mark_line(color=BLUE, strokeWidth=2).encode(y="Price:Q")
    points = base.mark_circle(color=BLUE, size=60, opacity=1).encode(
        y="Price:Q",
        tooltip=[
            alt.Tooltip("Year:Q", title="Model year", format="d"),
            alt.Tooltip("Price:Q", title="Median price (SAR)", format=",.0f"),
            alt.Tooltip("Low:Q", title="25% ask less than", format=",.0f"),
            alt.Tooltip("High:Q", title="25% ask more than", format=",.0f"),
            alt.Tooltip("Listings:Q", format=","),
        ],
    )
    return style(band + line + points, 320)


def heatmap(data, group):
    most_listed = data[group].value_counts().head(10).index.tolist()
    recent = data[data[group].isin(most_listed) & (data["Year"] >= 2012)]
    cells = price_summary(recent, [group, "Year"])
    if len(cells) < 6:  # a few giant squares would not help anyone
        return None
    return style(
        alt.Chart(cells).mark_rect(cornerRadius=3, stroke=CARD, strokeWidth=2).encode(
            x=alt.X("Year:O", title="Model year", axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{group}:N", title=None, sort=most_listed),
            color=alt.Color(
                "Price:Q", title="SAR", legend=alt.Legend(format="~s", gradientLength=200),
                scale=alt.Scale(type="log", range=["#123E78", "#338CED", "#CCE3FD"]),
            ),
            tooltip=[
                alt.Tooltip(f"{group}:N"), alt.Tooltip("Year:O"),
                alt.Tooltip("Price:Q", title="Median price (SAR)", format=",.0f"),
                alt.Tooltip("Listings:Q", format=","),
            ],
        ),
        320,
    )


def show_chart(chart):
    """Draw a chart, or explain why there isn't one."""
    if chart is None:
        st.info(f"Not enough listings. Each point needs at least {MIN_LISTINGS}.")
    else:
        st.altair_chart(chart, theme=None)


# ---------- Page 1: explore prices ----------

def explore_page(cars):
    with st.sidebar:
        st.subheader("Filters")
        counts = cars["Make"].value_counts()
        makes = sorted(counts[counts >= 30].index)
        make = st.selectbox("Make", ["All makes"] + makes)

        regions = ["Riyadh", "Jeddah", "Dammam", "Other"]
        region = st.pills("Region", regions, selection_mode="multi", default=regions)

        trims = ["Standard", "Semi Full", "Full", "Unknown"]
        trim = st.pills("Trim", trims, selection_mode="multi", default=trims)

        first, last = int(cars["Year"].min()), int(cars["Year"].max())
        start, end = st.slider("Model year", first, last, (first, last))

    selected = cars[
        cars["Region_Group"].isin(region)
        & cars["Options"].isin(trim)
        & cars["Year"].between(start, end)
    ]
    if make != "All makes":
        selected = selected[selected["Make"] == make]

    if selected.empty:
        st.warning("No listings match these filters. Choose at least one region and one trim.")
        return

    # Compare makes first. After you pick one make, compare its models.
    group = "Make" if make == "All makes" else "Type"
    group_name = "makes" if group == "Make" else f"{make} models"

    # Number cards
    price = selected["Price"].median()
    gap = price / cars["Price"].median() - 1
    cards = st.columns([1, 1.25, 1.2, 1.1, 1])
    cards[0].metric("🚘 Listings", f"{len(selected):,}", border=True)
    cards[1].metric(
        "💰 Median price (SAR)", f"{price:,.0f}", border=True,
        help=f"{gap:+.0%} compared with all {len(cars):,} cars",
    )
    cards[2].metric("🛣️ Median mileage (km)", f"{selected['Mileage'].median():,.0f}", border=True)
    cards[3].metric("📅 Median model year", f"{selected['Year'].median():.0f}", border=True)
    cards[4].metric("🏷️ Most listed", selected[group].mode()[0], border=True)

    # Row 1: donuts, map, ranking
    left, middle, right = st.columns([1, 2.6, 1.9])

    with left.container(border=True, key="card_share", height="stretch"):
        st.subheader("Quick facts")
        st.caption("Automatic gear")
        st.altair_chart(donut((selected["Gear_Type"] == "Automatic").mean()), theme=None)
        st.caption("Full trim")
        st.altair_chart(donut((selected["Options"] == "Full").mean()), theme=None)

    with middle.container(border=True, key="card_map", height="stretch"):
        st.subheader("Where the cars are listed")
        st.altair_chart(city_map(selected), theme=None)
        st.caption("Bigger circle = more listings. Point at a city for details.")

    with right.container(border=True, key="card_top", height="stretch"):
        st.subheader(f"Most expensive {group_name}")
        top = price_summary(selected, group).nlargest(10, "Price")
        if top.empty:
            show_chart(None)
        else:
            st.dataframe(
                top[[group, "Price"]],
                hide_index=True,
                height="content",
                column_config={
                    group: "Make" if group == "Make" else "Model",
                    "Price": st.column_config.ProgressColumn(
                        "Median price (SAR)", format="localized", min_value=0,
                        max_value=float(top["Price"].max()), color=BLUE,
                    ),
                },
            )

    # Row 2: line and heatmap
    left, right = st.columns(2)

    with left.container(border=True, key="card_year", height="stretch"):
        st.subheader("Median price by model year")
        show_chart(year_chart(selected))
        st.caption("The shaded area holds the middle half of the prices.")

    with right.container(border=True, key="card_heat", height="stretch"):
        st.subheader(f"Price by year for the most listed {group_name}")
        show_chart(heatmap(selected, group))
        st.caption("Lighter = higher median price. Empty = too few listings.")


# ---------- Page 2: key findings ----------

def findings_page():
    gaps = get_trim_gaps()["Median_Percent_From_Standard"]
    cards = st.columns(4)
    cards[0].metric("🔧 Strongest single attribute", "Engine size", border=True)
    cards[1].metric("📈 Price differences explained", "73%", border=True, help="R² of the full model, on log price")
    cards[2].metric("⭐ Full vs Standard trim", f"{gaps['Full']:+.0f}%", border=True)
    cards[3].metric("✨ Semi Full vs Standard trim", f"{gaps['Semi Full']:+.0f}%", border=True)

    left, right = st.columns([2, 1])

    with left.container(border=True, key="card_drivers", height="stretch"):
        st.subheader("What is most strongly linked to price?")
        drops = pd.DataFrame({"Attribute": R2_DROPS.keys(), "Drop": R2_DROPS.values()})
        base = alt.Chart(drops).encode(
            y=alt.Y("Attribute", sort="-x", title=None, axis=alt.Axis(labelLimit=200)),
            x=alt.X("Drop", title="Drop in R² when removed", axis=alt.Axis(tickCount=6)),
        )
        bars = base.mark_bar(size=22, cornerRadiusEnd=4).encode(
            color=alt.condition(
                alt.datum.Attribute == "Age + mileage together", alt.value(ORANGE), alt.value(BLUE)
            ),
            tooltip=["Attribute", alt.Tooltip("Drop", format=".3f")],
        )
        labels = base.mark_text(align="left", dx=6, color=TEXT, size=12).encode(
            text=alt.Text("Drop", format=".3f")
        )
        st.altair_chart(style(bars + labels, 380), theme=None)
        st.caption("Blue = one attribute removed. Orange = age and mileage removed together.")

    with right.container(border=True, key="card_about", height="stretch"):
        st.subheader("What this means")
        st.markdown(
            "- **Age and mileage together** have the strongest link with price.\n"
            "- **Engine size** is the strongest single attribute.\n"
            "- **Region** matters very little for similar cars: 0% to 1.4% from Riyadh.\n"
            "- **Trim gaps** compare cars with the same make, model, year and mileage band."
        )
        st.subheader("About the data")
        st.markdown(
            "- [Saudi Arabia Used Cars Dataset](https://www.kaggle.com/datasets/turkibintalib/"
            "saudi-arabia-used-cars-dataset), collected from Syarah in 2021.\n"
            "- These are **asking** prices, not final sale prices.\n"
            "- The results show links, not causes."
        )


# ---------- Run the app ----------

cars = get_cars()

with st.sidebar:
    st.title("🚗 Saudi Used Cars")
    page = st.radio("Page", ["📊 Explore prices", "🔍 Key findings"])
    st.divider()

st.title("Saudi Used Car Prices")
st.caption(f"{len(cars):,} listings from 2021. Asking prices, not final sale prices.")

if page == "📊 Explore prices":
    explore_page(cars)
else:
    findings_page()
