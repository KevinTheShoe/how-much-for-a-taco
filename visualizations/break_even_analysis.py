from pathlib import Path

import altair as alt

from palette import PURPLE, LAVENDER, GRID, TEXT

OUT = Path(__file__).resolve().parent

base = alt.Chart(alt.Data(name="costs"))

x = alt.X(
    "quantity:Q",
    title="Number of tacos",
    scale=alt.Scale(zero=True, nice=False),
    axis=alt.Axis(
        tickMinStep=1,
        format="d",
        grid=False
    )
)

y = alt.Y(
    "cost:Q",
    title="Cost per taco",
    axis=alt.Axis(format="$,.2f"),
    scale=alt.Scale(zero=True)
)

color = alt.Color(
    "method:N",
    scale=alt.Scale(
        domain=["Homemade", "Taco Bell"],
        range=[PURPLE, LAVENDER]
    ),
    legend=None
)

homemade = base.transform_filter(
    alt.datum.method == "Homemade"
).mark_line(
    color=PURPLE,
    strokeWidth=3
).encode(x=x, y=y)

restaurant = base.transform_filter(
    alt.datum.method == "Taco Bell"
).mark_line(
    color=LAVENDER,
    strokeWidth=2.5,
    strokeDash=[7, 5]
).encode(x=x, y=y)

selected = base.transform_filter(
    "datum.selected === true"
)

selection_rule = selected.transform_filter(
    alt.datum.method == "Homemade"
).mark_rule(
    color=TEXT,
    strokeDash=[3, 3],
    opacity=0.3
).encode(x=x)

selected_points = selected.mark_point(
    filled=True,
    size=75
).encode(
    x=x,
    y=y,
    color=color
)

labels = base.transform_filter(
    "datum.endpoint === true"
).mark_text(
    align="right",
    baseline="bottom",
    dx=-5,
    dy=-8,
    fontSize=12,
    fontWeight="bold"
).encode(
    x=x,
    y=y,
    text="method:N",
    color=color
)



hover = alt.selection_point(
    name="taco_hover",
    fields=["quantity"],
    nearest=True,
    on="pointermove",
    clear="pointerout",
    toggle=False,
    empty=False
)

selectors = base.mark_point(
    opacity=0
).encode(
    x=x
).add_params(hover)

hover_rule = base.transform_filter(
    hover
).mark_rule(
    color="#999999",
    strokeDash=[4, 4],
    opacity=0.6
).encode(x=x)

hover_points = base.transform_filter(
    hover
).mark_point(
    filled=True,
    size=90,
    opacity=1
).encode(
    x=x,
    y=y,
    color=color
)

pan_zoom = alt.selection_interval(
    name="taco_view",
    bind="scales",
    encodings=["x"]
)


threshold = base.transform_filter(
    "datum.firstCheaper === true"
)

threshold_leader = threshold.mark_rule(
    color=PURPLE,
    strokeWidth=1
).encode(
    x=x,
    y=y,
    xOffset=alt.value(24),
    yOffset=alt.value(-30),
    x2=alt.X2("quantity:Q"),
    y2=alt.Y2("cost:Q")
)

threshold_label = threshold.mark_text(
    align="left",
    baseline="bottom",
    dx=28,
    dy=-32,
    color=PURPLE,
    fontSize=12,
    fontWeight="bold"
).encode(
    x=x,
    y=y,
    text="annotation:N"
)

chart = (
    homemade
    + restaurant
    + selection_rule
    + selected_points
    + labels
    + threshold_leader
    + threshold_label
    + hover_rule
    + hover_points
    + selectors
).add_params(pan_zoom).properties(
    width="container",
    height=270
).configure(
    font="Arial"
).configure_view(
    stroke=None
).configure_axis(
    gridColor=GRID,
    labelFontSize=11,
    titleFontSize=12,
    titlePadding=12
)

chart.save(str(OUT / "break_even_analysis.json"))

print("Created updated break-even chart.")
