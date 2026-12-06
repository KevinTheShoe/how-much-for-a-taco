from palette import (
    PURPLE,
    LAVENDER,
    GRID,
    TEXT,
    MUTED_TEXT,
)

# Highlights: the best value, and the Crunchy Taco the story follows
NEUTRAL_BAR = "#cdc9d6"
NEUTRAL_LABEL = "#666666"
REFERENCE_LABEL = "#7a4fa3"   # darker lavender, readable as text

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

best = data["calories_per_dollar"] == data["calories_per_dollar"].max()
reference = data["item_name"] == "Crunchy Taco"
data["bar_color"] = NEUTRAL_BAR
data["label_color"] = NEUTRAL_LABEL
data.loc[reference, ["bar_color", "label_color"]] = [LAVENDER, REFERENCE_LABEL]
data.loc[best, ["bar_color", "label_color"]] = [PURPLE, PURPLE]

# Shared y encoding: items sorted from most to least calories per dollar
y = alt.Y(
    "item_name:N",
    title=None,
    sort=alt.EncodingSortField("calories_per_dollar", order="descending"),
    axis=alt.Axis(labelLimit=320, labelColor=TEXT, labelPadding=8),
)

bars = alt.Chart(data).mark_bar(
    cornerRadiusEnd=4,
).encode(
    color=alt.Color("bar_color:N", scale=None),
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
).encode(
    color=alt.Color("label_color:N", scale=None),
    x="calories_per_dollar:Q",
    y=y,
    text=alt.Text("calories_per_dollar:Q", format=".0f"),
)

# Styling matches the break-even chart: Arial, light grid, same axis sizes.
# The section's heading already asks the question, so the chart has no title.
chart = (bars + labels).properties(
    width="container",
    height=alt.Step(26),
    padding={"left": 5, "top": 5, "right": 30, "bottom": 5},  # room for the longest bar's label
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
