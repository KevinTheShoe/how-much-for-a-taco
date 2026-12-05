from pathlib import Path
import matplotlib

matplotlib.use("Agg")

OUT = Path(__file__).resolve().parent

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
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

fig, ax = plt.subplots(figsize=(10, 0.55 * len(totals) + 2))

# * marks stores where some ingredient prices had to be estimated
estimated = missing_per_store.reindex(totals.index)
store_names = [s.replace("_", " ").title() + ("*" if estimated[s] > 0 else "") for s in totals.index]
colors = ["#2a9d8f" if i == 0 else "#c9c9c9" for i in range(len(totals))]

bars = ax.barh(store_names, totals.values, color=colors, height=0.6)
ax.invert_yaxis()

# value labels at the end of each bar
for bar, value in zip(bars, totals.values):
	ax.text(value + totals.max() * 0.01, bar.get_y() + bar.get_height() / 2,
		f"${value:.2f}", va="center", fontsize=11)

ax.set_title("Which grocery store has the cheapest overall prices for recreating Taco Bell items?",
	loc="left", fontsize=15, fontweight="bold", pad=28)
ax.text(0, 1.02,
	f"Ingredient cost to make one of each of the {len(taco)} menu items "
	f"(Taco Bell would charge ${taco_bell_total:.2f})",
	transform=ax.transAxes, fontsize=11, color="#555555")

ax.set_xlabel("Total ingredient cost ($)")
ax.xaxis.set_major_formatter(lambda x, pos: f"${x:.0f}")
for side in ("top", "right", "left"):
	ax.spines[side].set_visible(False)
ax.tick_params(axis="y", length=0, labelsize=11)
ax.grid(axis="x", color="#eeeeee")
ax.set_axisbelow(True)
ax.set_xlim(0, totals.max() * 1.15)

if (estimated > 0).any():
	ax.text(0, -0.08 - 0.6 / len(totals), "* Some ingredients not sold at this store; priced at the all-store median",
		transform=ax.transAxes, fontsize=9, color="#777777", va="top")

plt.tight_layout()
fig.savefig(OUT / "grocery_store_comparison.svg", bbox_inches="tight")
plt.close(fig)

cheapest = totals.index[0]
print(f"Cheapest: {cheapest} at ${totals.iloc[0]:.2f}, "
	f"{(1 - totals.iloc[0] / totals.iloc[-1]) * 100:.0f}% less than the most expensive store ({totals.index[-1]}).")

# Rows = menu items (cheapest at top), columns = stores (cheapest overall on the left)
heat = item_costs[totals.index]
heat = heat.loc[heat.mean(axis=1).sort_values().index]

# One color per store. A cell is filled with its store's color only if that store is the cheapest for the item.
store_palette = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#9b6a3c"]
store_colors = dict(zip(heat.columns, store_palette))

def text_color_for(hex_color):
	# Dark text on light fills, white text on dark fills
	r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
	luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
	return "#191919" if luminance > 0.45 else "white"

n_rows, n_cols = heat.shape
fig, ax = plt.subplots(figsize=(1.6 * n_cols + 4, 0.45 * n_rows + 2))

for row in range(n_rows):
	cheapest_col = heat.iloc[row].values.argmin()
	for col in range(n_cols):
		value = heat.iloc[row, col]
		is_best = col == cheapest_col
		fill = store_colors[heat.columns[col]] if is_best else "#f3f3f3"
		# Each cell is a rectangle with a white border, which leaves a small gap between cells
		ax.add_patch(plt.Rectangle((col - 0.5, row - 0.5), 1, 1,
			facecolor=fill, edgecolor="white", linewidth=2))
		ax.text(col, row, f"${value:.2f}", ha="center", va="center", fontsize=10,
			color=text_color_for(fill) if is_best else "#666666",
			fontweight="bold" if is_best else "normal")

ax.set_xlim(-0.5, n_cols - 0.5)
ax.set_ylim(n_rows - 0.5, -0.5)   # first item at the top

# Proper store names for display (the data uses lowercase keys)
store_display = {"kingsoopers": "King Soopers", "safeway": "Safeway", "wholefoods": "Whole Foods"}
def display_name(store):
	return store_display.get(store.lower(), store.replace("_", " ").title())

ax.set_xticks(range(n_cols))
ax.set_xticklabels([display_name(s) for s in heat.columns], fontsize=11)
ax.xaxis.tick_top()
ax.set_yticks(range(n_rows))
ax.set_yticklabels(heat.index, fontsize=10)
ax.tick_params(length=0)
for side in ax.spines.values():
	side.set_visible(False)

# A short bar in each store's color under its name, so the colors are easy to match up
for col, store_name in enumerate(heat.columns):
	ax.add_patch(plt.Rectangle((col - 0.3, -0.62), 0.6, 0.08,
		facecolor=store_colors[store_name], clip_on=False))

# Count how many items each store is cheapest for, most wins first
wins = heat.idxmin(axis=1).value_counts().reindex(heat.columns).fillna(0).astype(int)
wins = wins.sort_values(ascending=False)
win_parts = []
for i, (store, n) in enumerate(wins.items()):
	count = "none" if n == 0 else str(n)
	if i == 0:
		win_parts.append(f"{display_name(store)} is cheapest for {count} of {n_rows} items")
	else:
		win_parts.append(f"{display_name(store)} for {count}")
win_text = ", ".join(win_parts[:-1]) + ", and " + win_parts[-1] if len(win_parts) > 1 else win_parts[0]

ax.set_title("Which store is cheapest for each Taco Bell item?",
	loc="left", fontsize=15, fontweight="bold", pad=74)
ax.text(0, 1.0 + 1.0 / n_rows,
	"Ingredient cost per item. Colored = cheapest store for that item.\n"
	f"{win_text}.",
	transform=ax.transAxes, fontsize=10, color="#555555", linespacing=1.5)

plt.tight_layout()
fig.savefig(OUT / "menu_item_cost_heatmap.svg", bbox_inches="tight")
plt.close(fig)

import io
import requests
from PIL import Image

# Group the 20 ingredients into 6 types so the chart stays readable
ingredient_groups = {
	"Meat": ["beef", "chicken"],
	"Cheese": ["cheese", "three_cheese_blend", "nacho_cheese_sauce"],
	"Tortillas & shells": ["tortilla", "shell", "chalupa_shell", "flatbread"],
	"Sauces & sour cream": ["chipotle_sauce", "sour_cream", "spicy_ranch", "red_sauce", "creamy_jalapeno_sauce"],
	"Beans, rice & potato": ["beans", "seasoned_rice", "potato"],
	"Veggies": ["lettuce", "tomato", "onions"],
}

# One picture per ingredient type: a web link or a file path in your Drive.
# If a picture can't be loaded, that type falls back to its color below.
group_images = {
	"Meat": "https://media.istockphoto.com/id/174879690/photo/bolognese-sauce-background.jpg?s=612x612&w=0&k=20&c=Aal6mwDJQncJlNlB1_kaUNW2dyq-lfqD2ehEK6C0RDk=",
	"Cheese": "https://media.istockphoto.com/id/157693713/photo/mixed-grated-cheeses.jpg?s=612x612&w=0&k=20&c=ta3n_a2sIrDSWdnDaehEbmFeffeWBY0V1HNe_sKYsxE=",
	"Tortillas & shells": "https://as1.ftcdn.net/v2/jpg/00/80/58/02/1000_F_80580255_4OqwzNpVC7dVkx0VD8sdqPpRbqmMQ5hK.jpg",
	"Sauces & sour cream": "https://t4.ftcdn.net/jpg/02/76/02/45/360_F_276024554_vSzzORNCZAx2P7qf78JHH9dOlwh1vgkg.jpg",
	"Beans, rice & potato": "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQLXTWRw8jcc_369gwLjY4R5lCcRHR7yB3J960pcZiS3IDHi8cuxFfEHwo&s=10",
	"Veggies": "https://img.magnific.com/free-photo/closeup-shot-fresh-green-lettuce-texture_181624-57140.jpg?semt=ais_hybrid&w=740&q=80",
}
group_colors = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]

def load_image(src):
	# Loads a picture from a link or a Drive path, crops it to a square, and shrinks it
	try:
		if src.startswith("http"):
			# Some image sites (like Wikimedia) refuse requests that don't name a browser
			r = requests.get(src, headers={"User-Agent": "Mozilla/5.0 (student class project)"}, timeout=20)
			r.raise_for_status()
			img = Image.open(io.BytesIO(r.content))
		else:
			img = Image.open(src)
		img = img.convert("RGB")
		w, h = img.size
		side = min(w, h)
		img = img.crop(((w - side) // 2, (h - side) // 2, (w - side) // 2 + side, (h - side) // 2 + side))
		return np.asarray(img.resize((200, 200)))
	except Exception as e:
		print(f"Couldn't load picture for {src[:60]}... ({e}). Using a color instead.")
		return None

images = {group: load_image(src) for group, src in group_images.items()}

# Use prices from the cheapest store (the winner of the main chart)
store = totals.index[0]
ingredient_cost = cal_matrix * (filled.loc[store] / 1000)

by_group = pd.DataFrame({
	group: ingredient_cost[[i for i in items if i in ingredient_cost.columns]].sum(axis=1)
	for group, items in ingredient_groups.items()
})
by_group = by_group.loc[by_group.sum(axis=1).sort_values(ascending=False).index]
bar_totals = by_group.sum(axis=1).values

# Fixed margins (instead of tight_layout) so the picture tiles stay square.
# The header (title, subtitle, legend) is placed in inches from the top, so it fits any figure height.
fig, ax = plt.subplots(figsize=(11, 0.5 * len(by_group) + 3))
fig_h = fig.get_figheight()
from_top = lambda inches: 1 - inches / fig_h
fig.subplots_adjust(left=0.28, right=0.97, top=from_top(1.35), bottom=0.07)

bar_height = 0.7
ax.set_xlim(0, bar_totals.max() * 1.12)
ax.set_ylim(len(by_group) - 0.5, -0.5)   # first item at the top
ax.set_yticks(range(len(by_group)))
ax.set_yticklabels(by_group.index)

def fill_segment(x0, width, y, img, color):
	# Draws one bar segment, filled with repeated square tiles of a picture
	if width <= 0:
		return
	box = plt.Rectangle((x0, y - bar_height / 2), width, bar_height,
		facecolor=color if img is None else "none", edgecolor="white", linewidth=1.5, zorder=3)
	ax.add_patch(box)
	if img is None:
		return

	# How wide (in dollars) a square tile is, given how tall the bar is on screen
	p0 = ax.transData.transform((0, 0))
	p1 = ax.transData.transform((1, bar_height))
	tile_w = abs(p1[1] - p0[1]) / abs(p1[0] - p0[0])

	x = x0
	while x < x0 + width:
		tile = ax.imshow(img, extent=(x, x + tile_w, y + bar_height / 2, y - bar_height / 2),
			aspect="auto", interpolation="bilinear", zorder=2)
		tile.set_clip_path(box)   # cut the tile off at the edge of the segment
		x += tile_w

for y, item in enumerate(by_group.index):
	left = 0
	for group, color in zip(by_group.columns, group_colors):
		width = by_group.loc[item, group]
		fill_segment(left, width, y, images[group], color)
		left += width
	ax.text(left + bar_totals.max() * 0.01, y, f"${left:.2f}", va="center", fontsize=10)

# imshow resets the axis limits, so set them again
ax.set_xlim(0, bar_totals.max() * 1.12)
ax.set_ylim(len(by_group) - 0.5, -0.5)

fig.text(0.03, from_top(0.35), "What makes each Taco Bell item expensive to make at home?",
	fontsize=15, fontweight="bold", va="center")
fig.text(0.03, from_top(0.62),
	f"Ingredient cost per item at {store.replace('_', ' ').title()} (the cheapest store), split by ingredient type",
	fontsize=10, color="#555555", va="center")

ax.set_xlabel("Ingredient cost ($)")
ax.xaxis.set_major_formatter(lambda x, pos: f"${x:.2f}")
for side in ("top", "right", "left"):
	ax.spines[side].set_visible(False)
ax.tick_params(axis="y", length=0, labelsize=10)
ax.grid(axis="x", color="#eeeeee", zorder=0)
ax.set_axisbelow(True)

# Legend: a small picture (or color square) next to each ingredient type, under the subtitle.
# Each item is placed right after the previous label, measured from the label's actual width,
# so the spacing stays even with any font.
icon_size = 0.24                      # inches
icon_w = icon_size / fig.get_figwidth()
legend_y = from_top(1.0)              # vertical center of the legend row
gap = 0.03                            # space between items, as a fraction of the figure width
renderer = fig.canvas.get_renderer()
x = 0.03
for group, color in zip(by_group.columns, group_colors):
	icon = fig.add_axes([x, legend_y - icon_size / 2 / fig_h, icon_w, icon_size / fig_h])
	if images[group] is not None:
		icon.imshow(images[group])
	else:
		icon.add_patch(plt.Rectangle((0, 0), 1, 1, color=color))
	icon.axis("off")
	label = fig.text(x + icon_w + 0.006, legend_y, group, va="center", fontsize=9.5)
	label_w = label.get_window_extent(renderer).width / fig.bbox.width
	x += icon_w + 0.006 + label_w + gap

plt.close(fig)

# Which ingredient type costs the most across the whole menu?
share = (by_group.sum() / by_group.sum().sum() * 100).sort_values(ascending=False).round(1)
print("Share of total ingredient cost across the menu (%):")
print(share)

import base64
import plotly.graph_objects as go

# Reuses from the picture chart cell above: ingredient_groups, group_colors, images, by_group, ingredient_cost, store

# Friendly names for the hover box
pretty_names = {
	"beef": "Ground beef", "chicken": "Chicken", "cheese": "Cheddar cheese",
	"three_cheese_blend": "Three-cheese blend", "nacho_cheese_sauce": "Nacho cheese sauce",
	"tortilla": "Flour tortilla", "shell": "Taco shell", "chalupa_shell": "Chalupa shell",
	"flatbread": "Flatbread", "chipotle_sauce": "Chipotle sauce", "sour_cream": "Sour cream",
	"spicy_ranch": "Spicy ranch", "red_sauce": "Red sauce", "creamy_jalapeno_sauce": "Creamy jalapeño sauce",
	"beans": "Refried beans", "seasoned_rice": "Seasoned rice", "potato": "Potatoes",
	"lettuce": "Lettuce", "tomato": "Tomatoes", "onions": "Onions",
}

items = list(by_group.index)
n = len(items)
item_totals = by_group.sum(axis=1)
x_max = item_totals.max() * 1.15

# Same layout as the picture chart: 1100 px wide, 50 px per row, header at the top
W, H = 1100, 50 * n + 300
M = dict(l=308, r=33, t=135, b=60)
plot_w = W - M["l"] - M["r"]
plot_h = H - M["t"] - M["b"]
bar_h = 0.7                                   # bar thickness, in rows
px_per_dollar = plot_w / x_max
bar_px = bar_h * plot_h / n
SCALE = 2                                     # draw pictures at 2x so they stay sharp

def to_data_uri(pic):
	# Plotly shows pictures from a text "data URI"
	buf = io.BytesIO()
	pic.save(buf, format="JPEG", quality=85)
	return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

def segment_source(group, width):
	# Builds ONE picture for a whole bar section: square tiles pasted side by side, cut to the exact width.
	# One picture per section means no seams between tiles.
	w_px = max(1, round(width * px_per_dollar * SCALE))
	h_px = max(1, round(bar_px * SCALE))
	tile = Image.fromarray(images[group]).resize((h_px, h_px))
	strip = Image.new("RGB", (w_px, h_px))
	for x in range(0, w_px, h_px):
		strip.paste(tile, (x, 0))
	return to_data_uri(strip)

icon_cache = {}
def icon_source(group):
	if group not in icon_cache:
		icon_cache[group] = to_data_uri(Image.fromarray(images[group]).resize((48, 48)))
	return icon_cache[group]

fig = go.Figure()

for group, color in zip(by_group.columns, group_colors):
	has_pic = images[group] is not None
	widths, hover = [], []
	for row, item in enumerate(items):
		cost = by_group.loc[item, group]
		widths.append(cost if cost > 0 else None)   # None = no segment, so nothing to hover

		# Hover text: the group total, then each ingredient in it
		lines = [f"<b>{item}</b>", f"{group}: <b>${cost:.2f}</b> ({cost / item_totals[item] * 100:.0f}% of ${item_totals[item]:.2f})"]
		for ing in ingredient_groups[group]:
			if ing in ingredient_cost.columns and ingredient_cost.loc[item, ing] > 0:
				lines.append(f"&nbsp;&nbsp;• {pretty_names.get(ing, ing)}: ${ingredient_cost.loc[item, ing]:.2f}")
		hover.append("<br>".join(lines))

	# The bars are almost see-through when there's a picture, so the tiles underneath show.
	# They are still there to catch the mouse for the hover box.
	fig.add_trace(go.Bar(
		x=widths, y=list(range(n)), orientation="h", width=bar_h, name=group,
		marker=dict(color="rgba(255,255,255,0.01)" if has_pic else color, line=dict(color="white", width=1.5)),
		hovertext=hover, hovertemplate="%{hovertext}<extra></extra>", showlegend=False,
	))

	# One tiled picture per bar section, placed under the (see-through) bar
	if has_pic:
		for row, item in enumerate(items):
			start = by_group.loc[item, by_group.columns[:list(by_group.columns).index(group)]].sum()
			width = by_group.loc[item, group]
			if width <= 0:
				continue
			fig.add_layout_image(dict(
				source=segment_source(group, width), xref="x", yref="y",
				x=start, y=row, sizex=width, sizey=bar_h, xanchor="left", yanchor="middle",
				sizing="stretch", layer="below",
			))

# Total at the end of each bar
fig.add_trace(go.Scatter(
	x=item_totals.values + x_max * 0.01, y=list(range(n)), mode="text",
	text=[f"${t:.2f}" for t in item_totals.values], textposition="middle right",
	hoverinfo="skip", showlegend=False, textfont=dict(size=14),
))

# Legend across the top: a picture (or color square) and a label for each ingredient type.
# Positions are worked out in pixels from the left edge of the figure.
CHAR_PX = 7.2                                 # rough width of one letter at size 14; raise it if labels overlap
to_paper_x = lambda px: (px - M["l"]) / plot_w
to_paper_y = lambda px_from_top: 1 + (M["t"] - px_from_top) / plot_h
# Title and subtitle
fig.add_annotation(text="<b>What makes each Taco Bell item expensive to make at home?</b>",
	xref="paper", yref="paper", x=to_paper_x(33), y=to_paper_y(35), xanchor="left", yanchor="middle",
	showarrow=False, font=dict(size=21))
fig.add_annotation(
	text=f"Ingredient cost per item at {store.replace('_', ' ').title()} (the cheapest store), "
		"split by ingredient type. Hover a section for details.",
	xref="paper", yref="paper", x=to_paper_x(33), y=to_paper_y(62), xanchor="left", yanchor="middle",
	showarrow=False, font=dict(size=14, color="#555555"))

legend_px_y = 100
x_px = 33
for group, color in zip(by_group.columns, group_colors):
	if images[group] is not None:
		fig.add_layout_image(dict(
			source=icon_source(group), xref="paper", yref="paper",
			x=to_paper_x(x_px), y=to_paper_y(legend_px_y), sizex=24 / plot_w, sizey=24 / plot_h,
			xanchor="left", yanchor="middle", sizing="stretch", layer="above",
		))
	else:
		fig.add_shape(type="rect", xref="paper", yref="paper",
			x0=to_paper_x(x_px), x1=to_paper_x(x_px + 24),
			y0=to_paper_y(legend_px_y + 12), y1=to_paper_y(legend_px_y - 12),
			fillcolor=color, line=dict(width=0))
	fig.add_annotation(
		text=group, xref="paper", yref="paper", x=to_paper_x(x_px + 30), y=to_paper_y(legend_px_y),
		xanchor="left", yanchor="middle", showarrow=False, font=dict(size=14),
	)
	x_px += 30 + len(group) * CHAR_PX + 34     # icon, label (estimated width), gap

fig.update_layout(
	width=W, height=H, margin=M, barmode="stack", hovermode="closest",
	plot_bgcolor="white", paper_bgcolor="white",
	font=dict(family="Arial, sans-serif", color="#191919"),
	hoverlabel=dict(bgcolor="white", font_size=13, align="left"),
)
fig.update_xaxes(range=[0, x_max], tickprefix="$", tickformat=".2f", title_text="Ingredient cost ($)", tickfont=dict(size=13),
	showgrid=False, showline=True, linecolor="#bdbdbd", zeroline=False, fixedrange=True)
fig.update_yaxes(range=[n - 0.5, -0.5], tickmode="array", tickvals=list(range(n)), ticktext=items, tickfont=dict(size=14),
	showgrid=False, zeroline=False, ticks="", fixedrange=True)

fig.write_html(OUT / "ingredient_cost_breakdown.html", include_plotlyjs=True, full_html=True)
