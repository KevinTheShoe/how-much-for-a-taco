from palette import (
    GRID,
    TEXT,
    MUTED_TEXT,
)

TEAL = "#2a9d8f"

from pathlib import Path
import altair as alt
import pandas as pd

OUT = Path(__file__).resolve().parent

TACO_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1RWPS1Lo1_g9m3ugts_QB1S70XB-E3NXFj1Nlq_VV6jo/"
    "export?format=csv&gid=0"
)

taco = pd.read_csv(TACO_URL)

data = taco[
    ["item_name", "item_price", "item_total_calories"]
].dropna().copy()

data["item_name"] = data["item_name"].replace(
    "Cruncy Taco Supreme",
    "Crunchy Taco Supreme"
)

data = data[data["item_price"] > 0]

data["calories_per_dollar"] = (
    data["item_total_calories"] / data["item_price"]
)

# Shared y encoding: items sorted from most to least calories per dollar
y = alt.Y(
    "item_name:N",
    title=None,
    sort=alt.EncodingSortField("calories_per_dollar", order="descending"),
    axis=alt.Axis(labelLimit=320, labelColor=TEXT, labelPadding=8),
)

bars = alt.Chart(data).mark_bar(
    cornerRadiusEnd=4,
    color=TEAL,
).encode(
    x=alt.X(
        "calories_per_dollar:Q",
        title="Calories per dollar",
        axis=alt.Axis(tickCount=6),
    ),
    y=y,
)

labels = alt.Chart(data).mark_text(
    align="left",
    dx=6,
    fontSize=13,
    fontWeight="bold",
    color=TEAL,
).encode(
    x="calories_per_dollar:Q",
    y=y,
    text=alt.Text("calories_per_dollar:Q", format=".0f"),
)

# Styling matches the break-even chart: Arial, light grid, same axis sizes.
# The section's heading already asks the question, so the chart has no title.
chart = (bars + labels).properties(
    width="container",
    height=alt.Step(26),
).configure(
    font="Arial",
).configure_view(
    stroke=None,
).configure_axis(
    gridColor=GRID,
    domainColor="#cccccc",
    tickColor="#cccccc",
    labelColor=MUTED_TEXT,
    labelFontSize=13,
    titleFontSize=15,
    titleColor=TEXT,
    titlePadding=12,
).configure_axisY(
    grid=False,
    ticks=False,
    domain=False,
)

chart.save(str(OUT / "calories_per_dollar.json"))
print("Created calories_per_dollar.json")
