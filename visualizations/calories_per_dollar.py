from palette import (
    GRID,
    LAVENDER,
    PURPLE,
)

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

hover = alt.selection_point(
    fields=["item_name"],
    on="pointerover",
    clear="pointerout",
    empty=False
)

bars = alt.Chart(data).mark_bar(
    cornerRadiusEnd=4
).encode(
    x=alt.X(
        "calories_per_dollar:Q",
        title="Calories per dollar"
    ),
    y=alt.Y(
        "item_name:N",
        title=None,
        sort="-x"
    ),
    color=alt.condition(
        hover,
        alt.value(LAVENDER),
        alt.value(PURPLE)
    ),
    tooltip=[
        alt.Tooltip("item_name:N", title="Item"),
        alt.Tooltip("item_price:Q", title="Price", format="$.2f"),
        alt.Tooltip("item_total_calories:Q", title="Calories"),
        alt.Tooltip(
            "calories_per_dollar:Q",
            title="Calories per dollar",
            format=".1f"
        )
    ]
).add_params(hover)

labels = alt.Chart(data).mark_text(
    align="left",
    dx=5,
    fontSize=12
).encode(
    x="calories_per_dollar:Q",
    y=alt.Y("item_name:N", sort="-x"),
    text=alt.Text("calories_per_dollar:Q", format=".0f")
)

chart = (bars + labels).properties(
    width=500,
    height=alt.Step(28),
    title="Which Taco Bell items give you the most calories per dollar?"
).configure(
    font="Calibri"
).configure_view(
    stroke=None
).configure_axis(
    gridColor=GRID
).configure_title(
    fontSize=20,
    anchor="start"
)

chart.save(str(OUT / "calories_per_dollar.json"))
print("Created calories_per_dollar.json")
