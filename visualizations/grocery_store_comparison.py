from palette import (
    COST_GRADIENT,
    FOOTNOTE,
    GRID,
    INGREDIENT_COLORS,
    LAVENDER,
    MUTED_TEXT,
    OUTLINE,
    PURPLE,
    TEXT,
)

# Grocery ingredient cost analysis
# Generates interactive Altair visualizations.

from pathlib import Path
import altair as alt

OUT = Path(__file__).resolve().parent

import pandas as pd
import numpy as np

import re
import warnings

# pandas warns when a search pattern has ( ) groups; that is harmless here
warnings.filterwarnings("ignore", message="This pattern is interpreted as a regular expression")

taco_url = "https://docs.google.com/spreadsheets/d/1RWPS1Lo1_g9m3ugts_QB1S70XB-E3NXFj1Nlq_VV6jo/export?format=csv&gid=0"
grocery_url = "https://docs.google.com/spreadsheets/d/1oed4rw16q7xCDLGL_zmAbCfmiMF4bB4g0CSErmCDt6E/export?format=csv&gid=442184386"

taco = pd.read_csv(taco_url)
grocery = pd.read_csv(grocery_url)

# Fix a typo in the source data
taco["item_name"] = taco["item_name"].replace("Cruncy Taco Supreme", "Crunchy Taco Supreme")

print(taco.shape, grocery.shape)
print("Stores:", grocery["brand"].unique())
print(grocery["unit"].value_counts().head(15))

def normalize_unit(unit, price_per):
	# Returns (standard_unit, price_per_standard_unit)
	u = str(unit).strip().lower().replace(".", "")
	if u in ("lb", "lbs", "pound"):
		return "lb", price_per
	if u in ("oz", "ounce"):
		return "lb", price_per * 16
	if u in ("gal", "gallon"):
		return "gal", price_per
	if u in ("fl oz", "floz", "fz", "fl_oz"):
		return "gal", price_per * 128
	if u in ("qt", "quart"):
		return "gal", price_per * 4
	if u in ("ea", "each", "ct", "count"):
		return "ea", price_per
	return None, np.nan

grocery = grocery.dropna(subset=["name", "price_per"]).copy()
grocery["name_lower"] = grocery["name"].str.lower()
std = grocery.apply(lambda r: normalize_unit(r["unit"], r["price_per"]), axis=1)
grocery["std_unit"] = [s[0] for s in std]
grocery["std_price"] = [s[1] for s in std]
grocery = grocery[grocery["std_price"] > 0]

print(grocery["std_unit"].value_counts(dropna=False))

# Words that rule a product out for every ingredient. \b = whole word only, so "chips" won't block "chipotle".
COMMON_EXCLUDE = r"\b(chips?|crackers?|seasoning|mix|soups?|candy|dog food|cat food|pet food|baby food|frozen dinner|meal kit|scented|candle|wipes)\b"

ingredients = {
	"beef": {
		"include": r"ground beef",
		"exclude": r"broth|jerky|stick|patties|patty|meatball",
		"calories": {"lb": 1150},          # 80/20 ground beef, raw
	},
	"lettuce": {
		"include": r"iceberg|shredded lettuce",
		"exclude": r"salad kit|dressing",
		"calories": {"lb": 64, "ea": 75},  # 1 head ≈ 1.2 lb
	},
	"cheese": {
		"include": r"cheddar",
		"exclude": r"sauce|dip|popcorn|mac|goldfish|cheez|spread|crisps|bites",
		"calories": {"lb": 1830},
	},
	"tortilla": {
		"include": r"flour tortilla",
		"exclude": r"strips",
		"calories": {"lb": 1380},
	},
	"shell": {
		"include": r"taco shell",
		"exclude": r"",
		"calories": {"lb": 2130},
	},
	"potato": {
		"include": r"russet|potatoes",
		"exclude": r"sweet|mashed|fries|tots|salad|hash|instant|flakes|wedges",
		"calories": {"lb": 350, "ea": 290},   # 1 russet ≈ 0.8 lb
	},
	"chipotle_sauce": {
		"include": r"chipotle.*(sauce|mayo|aioli)|(sauce|mayo|aioli).*chipotle",
		"exclude": r"hot sauce|peppers in adobo|salsa",
		"calories": {"lb": 2270, "gal": 18900},
	},
	"sour_cream": {
		"include": r"sour cream",
		"exclude": r"onion|dip|chive",
		"calories": {"lb": 900, "gal": 7500},
	},
	"tomato": {
		"include": r"tomato",
		"exclude": r"sauce|paste|ketchup|juice|salsa|sun dried|canned|diced|crushed|puree|stewed|seed|plant|bouillon|rotel",
		"calories": {"lb": 82, "ea": 22},
	},
	"three_cheese_blend": {
		"include": r"mexican.*(blend|style)|(three|3) cheese|fiesta blend",
		"exclude": r"sauce|dip|rice|bowl|enchilada|burrito",
		"calories": {"lb": 1800},
	},
	"chalupa_shell": {
		"include": r"flatbread|naan",      # closest grocery substitute
		"exclude": r"pizza|cracker|crisps",
		"calories": {"lb": 1320},
	},
	"spicy_ranch": {
		"include": r"ranch",
		"exclude": r"dip mix|doritos|crackers|popcorn|seasoning|style chips",
		"calories": {"lb": 1950, "gal": 16300},
	},
	"flatbread": {
		"include": r"flatbread|naan",
		"exclude": r"pizza|cracker|crisps",
		"calories": {"lb": 1320},
	},
	"onions": {
		"include": r"onion",
		"exclude": r"ring|powder|soup|dip|green|salt|flake|crispy|fried|sour cream|garlic",
		"calories": {"lb": 180, "ea": 44},
	},
	"red_sauce": {
		"include": r"enchilada sauce|red chile sauce",   # closest grocery substitute
		"exclude": r"green|verde",
		"calories": {"lb": 180, "gal": 1500},
	},
	"beans": {
		"include": r"refried bean",
		"exclude": r"dip",
		"calories": {"lb": 410},
	},
	"nacho_cheese_sauce": {
		"include": r"nacho cheese|queso|cheese dip|cheese sauce",
		"exclude": r"doritos|tortilla chips|mac|popcorn|fresco|blanco cheese$|crumbl",
		"calories": {"lb": 640, "gal": 5300},
	},
	"creamy_jalapeno_sauce": {
		"include": r"jalape[nñ]o.*(ranch|dressing|sauce|dip)",   # closest grocery substitute
		"exclude": r"hot sauce|cheese|popper",
		"calories": {"lb": 1950, "gal": 16300},
	},
	"seasoned_rice": {
		"include": r"white rice|long grain|spanish rice|mexican rice",
		"exclude": r"cake|crisp|krispies|vinegar|cereal|noodle|pudding|cauliflower|bowl|frozen",
		"calories": {"lb": 1650},          # dry rice
	},
	"chicken": {
		"include": r"chicken breast",
		"exclude": r"nugget|tender|patty|patties|soup|broth|sandwich|salad|strips|breaded|fried|lunch|deli|sliced|canned",
		"calories": {"lb": 545},           # boneless skinless, raw
	},
}

# Make sure every ingredient column in the Taco Bell data has an entry
taco_ingredients = [c.replace("_calories", "") for c in taco.columns if c.endswith("_calories") and c != "item_total_calories"]
missing = [i for i in taco_ingredients if i not in ingredients]
print("Ingredients in Taco Bell data:", len(taco_ingredients))
print("Missing from lookup table:", missing if missing else "none")

rows = []
matches = []

for ing, spec in ingredients.items():
	hit = grocery["name_lower"].str.contains(spec["include"], regex=True, na=False)
	exclude = spec["exclude"] + ("|" if spec["exclude"] else "") + COMMON_EXCLUDE
	hit &= ~grocery["name_lower"].str.contains(exclude, regex=True, na=False)
	hit &= grocery["std_unit"].isin(spec["calories"].keys())

	found = grocery[hit].copy()
	found["ingredient"] = ing
	found["cal_per_unit"] = found["std_unit"].map(spec["calories"])
	found["dollars_per_1000_cal"] = found["std_price"] / found["cal_per_unit"] * 1000
	matches.append(found)

matches = pd.concat(matches, ignore_index=True)

# Median price per 1,000 calories for each store and ingredient
price_table = (
	matches.groupby(["brand", "ingredient"])["dollars_per_1000_cal"]
	.median()
	.unstack("ingredient")
)

# Sanity check: look for wrong matches and add words to "exclude" if needed
for ing in ingredients:
	sample = matches.loc[matches["ingredient"] == ing, "name"].drop_duplicates().head(5).tolist()
	print(f"{ing}:")
	for s in sample:
		print("   ", s)

match_counts = matches.groupby(["ingredient", "brand"]).size().unstack("brand").fillna(0).astype(int)
match_counts

MAX_MISSING = 4

# reindex makes sure every ingredient has a column, even one with no matches anywhere
price_table = price_table.reindex(columns=taco_ingredients)
missing_per_store = price_table.isna().sum(axis=1)
print("Ingredients with no match, per store:")
print(missing_per_store.sort_values())

# Stores missing a few ingredients get the all-store median for those; stores missing too many are dropped
kept = missing_per_store[missing_per_store <= MAX_MISSING].index
filled = price_table.loc[kept].fillna(price_table.median())

# calories used: menu items x ingredients
cal_matrix = taco.set_index("item_name")[[i + "_calories" for i in taco_ingredients]].fillna(0)
cal_matrix.columns = taco_ingredients

# cost ($) = calories used x ($ per calorie)
item_costs = cal_matrix @ (filled.T / 1000)
item_costs = item_costs.round(2)
item_costs

totals = item_costs.sum().sort_values()
taco_bell_total = taco["item_price"].sum()

summary = pd.DataFrame({
	"total_cost": totals.round(2),
	"ingredients_estimated": missing_per_store.reindex(totals.index),
	"savings_vs_taco_bell": (taco_bell_total - totals).round(2),
})
print(f"Taco Bell menu price for one of each item: ${taco_bell_total:.2f}")
summary

# Grocery store cost comparison

def store_name(name):
    return name.replace("_", " ").title()


def save_chart(chart, filename, label_size=10):
    chart = (
        chart.configure(font="DejaVu Sans")
        .configure_view(stroke=None)
        .configure_axis(
            labelFontSize=label_size,
            titleFontSize=12,
            labelLimit=350,
            gridColor=GRID,
            domainColor=TEXT
        )
        .configure_title(
            fontSize=15,
            fontWeight="bold",
            anchor="start",
            subtitleFontSize=10,
            subtitleColor=MUTED_TEXT
        )
        .configure_legend(
            labelFontSize=9
        )
    )
    chart.save(str(OUT / filename))
    print(f"Created {filename}")


estimated = missing_per_store.reindex(totals.index)

store_names = [
    store_name(s) + ("*" if estimated[s] > 0 else "")
    for s in totals.index
]

comparison = pd.DataFrame({
    "store": store_names,
    "cost": totals.values,
    "color": [
        PURPLE if i == 0 else LAVENDER
        for i in range(len(totals))
    ]
})

base = alt.Chart(comparison).encode(
    y=alt.Y(
        "store:N",
        sort=store_names,
        title=None,
        axis=alt.Axis(
            ticks=False,
            domain=False,
            labelFontSize=11
        )
    ),
    x=alt.X(
        "cost:Q",
        title="Total ingredient cost ($)",
        axis=alt.Axis(format="$,.0f"),
        scale=alt.Scale(
            domain=[0, float(totals.max() * 1.15)],
            nice=False
        )
    )
)

bars = base.mark_bar(size=36).encode(
    color=alt.Color(
        "color:N",
        scale=None,
        legend=None
    )
)

labels = base.mark_text(
    align="left",
    dx=6,
    fontSize=11
).encode(
    text=alt.Text("cost:Q", format="$.2f")
)

subtitle = [
    f"Ingredient cost to make one of each of the {len(taco)} menu items "
    f"(Taco Bell would charge ${taco_bell_total:.2f})"
]

chart = (bars + labels).properties(
    width=760,
    height=60 * len(totals),
    title=alt.TitleParams(
        text="Which grocery store has the cheapest overall prices for recreating Taco Bell items?",
        subtitle=subtitle
    )
)

if (estimated > 0).any():
    footnote = alt.Chart(pd.DataFrame({
        "note": [
            "* Some ingredients not sold at this store; "
            "priced at the all-store median"
        ]
    })).mark_text(
        align="left",
        color=FOOTNOTE,
        fontSize=9
    ).encode(
        x=alt.value(0),
        text="note:N"
    ).properties(
        width=760,
        height=20
    )

    chart = alt.vconcat(chart, footnote)

save_chart(chart, "grocery_store_comparison.json", 11)


# Menu item cost heatmap

heat = item_costs[totals.index]
heat = heat.loc[heat.mean(axis=1).sort_values().index]

wins = (
    heat.idxmin(axis=1)
    .value_counts()
    .reindex(heat.columns)
    .fillna(0)
    .astype(int)
)

win_text = ", ".join(
    f"{store_name(s)} {n}"
    for s, n in wins.items()
)

threshold = (
    heat.values.min()
    + (heat.values.max() - heat.values.min()) * 0.6
)

rows = []

for item, values in heat.iterrows():
    cheapest = values.idxmin()

    for store, cost in values.items():
        rows.append({
            "item": item,
            "store": store_name(store),
            "cost": float(cost),
            "cheapest": store == cheapest
        })

heat_data = pd.DataFrame(rows)

base = alt.Chart(heat_data).encode(
    x=alt.X(
        "store:N",
        sort=[store_name(s) for s in heat.columns],
        title=None,
        axis=alt.Axis(
            orient="top",
            labelAngle=0,
            ticks=False,
            domain=False,
            labelFontSize=11
        )
    ),
    y=alt.Y(
        "item:N",
        sort=heat.index.tolist(),
        title=None,
        axis=alt.Axis(
            ticks=False,
            domain=False,
            labelFontSize=10
        )
    )
)

cells = base.mark_rect().encode(
    color=alt.Color(
        "cost:Q",
        scale=alt.Scale(
            range=COST_GRADIENT,
            domain=[
                float(heat.values.min()),
                float(heat.values.max())
            ]
        ),
        legend=alt.Legend(
            title=None,
            format="$.2f",
            gradientLength=260
        )
    )
)

outlines = base.transform_filter(
    alt.datum.cheapest
).mark_rect(
    fillOpacity=0,
    stroke=OUTLINE,
    strokeWidth=1.5
)

labels = base.transform_filter(
    ~alt.datum.cheapest
).mark_text(
    fontSize=10
).encode(
    text=alt.Text("cost:Q", format="$.2f"),
    color=alt.condition(
        alt.datum.cost > float(threshold),
        alt.value("white"),
        alt.value(OUTLINE)
    )
)

best_labels = base.transform_filter(
    alt.datum.cheapest
).mark_text(
    fontSize=10,
    fontWeight="bold"
).encode(
    text=alt.Text("cost:Q", format="$.2f"),
    color=alt.condition(
        alt.datum.cost > float(threshold),
        alt.value("white"),
        alt.value(OUTLINE)
    )
)

chart = (
    cells + outlines + labels + best_labels
).properties(
    width=420,
    height=alt.Step(32),
    title=alt.TitleParams(
        text="Which store is cheapest for each Taco Bell item?",
        subtitle=(
            "Ingredient cost per item. Boxed = cheapest store. "
            f"Items won: {win_text}"
        )
    )
)

save_chart(chart, "menu_item_cost_heatmap.json")


# Ingredient cost breakdown

ingredient_groups = {
    "Meat": ["beef", "chicken"],
    "Cheese": [
        "cheese", "three_cheese_blend",
        "nacho_cheese_sauce"
    ],
    "Tortillas & shells": [
        "tortilla", "shell", "chalupa_shell", "flatbread"
    ],
    "Sauces & sour cream": [
        "chipotle_sauce", "sour_cream", "spicy_ranch",
        "red_sauce", "creamy_jalapeno_sauce"
    ],
    "Beans, rice & potato": [
        "beans", "seasoned_rice", "potato"
    ],
    "Veggies": ["lettuce", "tomato", "onions"]
}

group_colors = INGREDIENT_COLORS

store = totals.index[0]

ingredient_cost = (
    cal_matrix * (filled.loc[store] / 1000)
)

by_group = pd.DataFrame({
    group: ingredient_cost[
        [i for i in items if i in ingredient_cost.columns]
    ].sum(axis=1)
    for group, items in ingredient_groups.items()
})

by_group = by_group.loc[
    by_group.sum(axis=1)
    .sort_values(ascending=False)
    .index
]

group_order = list(by_group.columns)

breakdown = (
    by_group.rename_axis("item")
    .reset_index()
    .melt(
        id_vars="item",
        var_name="ingredient_group",
        value_name="cost"
    )
)

breakdown["order"] = breakdown[
    "ingredient_group"
].map({
    group: i for i, group in enumerate(group_order)
})

total_data = (
    by_group.sum(axis=1)
    .rename("total")
    .rename_axis("item")
    .reset_index()
)

x_scale = alt.Scale(
    domain=[0, float(total_data["total"].max() * 1.12)],
    nice=False
)

y_axis = alt.Y(
    "item:N",
    sort=by_group.index.tolist(),
    title=None,
    axis=alt.Axis(
        ticks=False,
        domain=False,
        labelFontSize=10
    )
)

bars = alt.Chart(breakdown).mark_bar(
    size=23,
    stroke="white",
    strokeWidth=1.5
).encode(
    x=alt.X(
        "cost:Q",
        stack="zero",
        title="Ingredient cost ($)",
        axis=alt.Axis(format="$.2f"),
        scale=x_scale
    ),
    y=y_axis,
    color=alt.Color(
        "ingredient_group:N",
        title=None,
        scale=alt.Scale(
            domain=group_order,
            range=group_colors
        ),
        legend=alt.Legend(
            orient="bottom",
            columns=6,
            symbolType="square",
            symbolSize=90,
            labelLimit=200
        )
    ),
    order=alt.Order(
        "order:Q",
        sort="ascending"
    )
)

labels = alt.Chart(total_data).mark_text(
    align="left",
    dx=6,
    fontSize=10
).encode(
    x=alt.X("total:Q", scale=x_scale),
    y=y_axis,
    text=alt.Text("total:Q", format="$.2f")
)

chart = (bars + labels).properties(
    width=760,
    height=alt.Step(35),
    title=alt.TitleParams(
        text="What makes each Taco Bell item expensive to make at home?",
        subtitle=(
            f"Ingredient cost per item at {store_name(store)} "
            "(the cheapest store), split by ingredient type"
        )
    )
)

save_chart(chart, "ingredient_cost_breakdown.json")
