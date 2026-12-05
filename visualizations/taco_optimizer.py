from pathlib import Path
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP
from math import lcm
from collections import Counter
import json
import re

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

MAX_TACOS = 100

RECIPE = {
    "shell": {
        "serving": Fraction(1),
        "unit": "count",
    },
    "filling": {
        "serving": Fraction(3, 2),
        "unit": "ounces",
    },
    "lettuce": {
        "serving": Fraction(1, 2),
        "unit": "ounces",
    },
    "cheese": {
        "serving": Fraction(1, 2),
        "unit": "ounces",
    }
}

CHAINS = ["King Soopers", "Safeway", "Whole Foods"]


def identify_chain(store):
    normalized = re.sub(r"[^a-z]", "", store.lower())

    for chain in CHAINS:
        if chain.lower().replace(" ", "") in normalized:
            return chain

    return None


def load_products():
    ingredients = {}

    # picker.json holds every ingredient's products,
    # keyed by ingredient name.
    picker = json.loads(
        (DATA / "picker.json").read_text()
    )

    for ingredient, recipe in RECIPE.items():
        raw = picker[ingredient]

        products = []

        for product in raw:
            if product.get("unit") != recipe["unit"]:
                continue


            try:
                units = Fraction(str(product["units"]))
                price = Decimal(str(product["price"]))

                if not price.is_finite():
                    continue

                cents = int(
                    (price * 100).quantize(
                        Decimal("1"),
                        rounding=ROUND_HALF_UP
                    )
                )

            except (ValueError, TypeError, ArithmeticError):
                continue

            if units <= 0 or cents <= 0:
                continue

            store = product.get("store", "")
            chain = identify_chain(store)

            if chain is None:
                continue

            products.append({
                "id": product["id"],
                "name": product["name"],
                "store": store,
                "chain": chain,
                "units": units,
                "unit": recipe["unit"],
                "price_cents": cents
            })

        if not products:
            raise ValueError(
                f"No valid products for {ingredient}"
            )

        ingredients[ingredient] = products


    return ingredients


def optimize_ingredient(products, serving):
    if not products:
        return None

    scale = lcm(
        serving.denominator,
        *(p["units"].denominator for p in products)
    )

    serving_units = int(serving * scale)
    maximum = MAX_TACOS * serving_units

    if maximum > 200000:
        raise ValueError(
            "Unexpected package quantity precision."
        )

    # Keep the cheapest product for each package size.
    candidates = {}

    for product in products:
        size = min(
            int(product["units"] * scale),
            maximum
        )

        existing = candidates.get(size)

        if (
            existing is None
            or product["price_cents"]
            < existing["price_cents"]
        ):
            candidates[size] = product

    # Remove dominated package options.
    options = []
    cheapest_price = float("inf")

    for size in sorted(candidates, reverse=True):
        product = candidates[size]

        if product["price_cents"] < cheapest_price:
            options.append((size, product))
            cheapest_price = product["price_cents"]

    dp = [0] + [float("inf")] * maximum
    choice = [-1] * (maximum + 1)

    for demand in range(1, maximum + 1):
        for i, (size, product) in enumerate(options):
            remaining = max(0, demand - size)

            cost = (
                product["price_cents"]
                + dp[remaining]
            )

            if cost < dp[demand]:
                dp[demand] = cost
                choice[demand] = i

    def basket(quantity):
        remaining = quantity * serving_units
        counts = Counter()

        while remaining > 0:
            index = choice[remaining]
            size, product = options[index]

            counts[index] += 1
            remaining = max(0, remaining - size)

        return [
            {
                "id": options[i][1]["id"],
                "name": options[i][1]["name"],
                "store": options[i][1]["store"],
                "packages": count,
                "package_quantity": float(
                    options[i][1]["units"]
                ),
                "unit": options[i][1]["unit"],
                "package_price": (
                    options[i][1]["price_cents"] / 100
                ),
                "cost": (
                    count
                    * options[i][1]["price_cents"]
                    / 100
                )
            }
            for i, count in counts.items()
        ]

    return {
        "costs": [
            int(dp[n * serving_units])
            for n in range(MAX_TACOS + 1)
        ],
        "basket": basket
    }


def optimize_recipe(ingredients, store=None):
    solutions = {}

    for ingredient, recipe in RECIPE.items():
        products = ingredients[ingredient]

        if store is not None:
            products = [
                p for p in products
                if p["store"] == store
            ]

        solution = optimize_ingredient(
            products,
            recipe["serving"]
        )

        if solution is None:
            return None

        solutions[ingredient] = solution

    results = []

    for n in range(MAX_TACOS + 1):
        total_cents = sum(
            s["costs"][n]
            for s in solutions.values()
        )

        basket = [
            {"ingredient": ingredient, **product}
            for ingredient, solution in solutions.items()
            for product in solution["basket"](n)
        ]

        results.append({
            "quantity": n,
            "cost_cents": total_cents,
            "cost": total_cents / 100,
            "stores": sorted({
                p["store"] for p in basket
            }),
            "basket": basket
        })

    return results



def filling_matches(product, filling_type):
    name = product["name"].lower()

    vegetarian = any(word in name for word in (
        "bean",
        "plant-based",
        "plant based",
        "soy chorizo",
        "meat alternative",
        "beyond beef",
        "gardein"
    ))

    meat = not vegetarian and any(
        word in name for word in (
            "beef", "pork", "chicken", "turkey",
            "chorizo", "carnitas", "barbacoa",
            "carne asada", "sausage"
        )
    )

    if filling_type == "vegetarian":
        return vegetarian

    if filling_type == "any_meat":
        return meat

    if filling_type == "chicken":
        return meat and "chicken" in name

    if filling_type == "ground_beef":
        return (
            meat
            and "ground beef" in name
            and not any(word in name for word in (
                "pork", "chicken", "turkey", "blend"
            ))
        )

    if filling_type == "ground_turkey":
        return (
            meat
            and "ground turkey" in name
            and not any(word in name for word in (
                "pork", "chicken", "beef", "blend"
            ))
        )

    raise ValueError(f"Unknown filling type: {filling_type}")


def optimize(filling_type="ground_beef"):
    ingredients = load_products()

    ingredients["filling"] = [
        product for product in ingredients["filling"]
        if filling_matches(product, filling_type)
    ]

    if not ingredients["filling"]:
        raise ValueError(f"No fillings for {filling_type}")


    stores = sorted({
        product["store"]
        for products in ingredients.values()
        for product in products
    })

    overall = optimize_recipe(ingredients)

    individual = {}

    for store in stores:
        result = optimize_recipe(
            ingredients,
            store=store
        )

        if result is not None:
            individual[store] = result

    by_chain = {}

    for chain in CHAINS:
        locations = [
            store for store in individual
            if identify_chain(store) == chain
        ]

        if not locations:
            print(f"No complete basket at {chain}")
            continue

        by_chain[chain] = [
            min(
                (
                    individual[store][n]
                    for store in locations
                ),
                key=lambda row: row["cost_cents"]
            )
            for n in range(MAX_TACOS + 1)
        ]

    if not by_chain:
        raise ValueError(
            "No complete single-store basket."
        )

    single = []

    for n in range(MAX_TACOS + 1):
        best_chain = min(
            by_chain,
            key=lambda chain: (
                by_chain[chain][n]["cost_cents"]
            )
        )

        result = by_chain[best_chain][n]

        single.append({
            **result,
            "chain": best_chain
        })

        assert (
            overall[n]["cost_cents"]
            <= result["cost_cents"]
        )

    return {
        "max_tacos": MAX_TACOS,
        "recipe": {
            ingredient: {
                "serving": float(recipe["serving"]),
                "unit": recipe["unit"]
            }
            for ingredient, recipe in RECIPE.items()
        },
        "overall": overall,
        "single": single,
        "by_chain": by_chain
    }



if __name__ == "__main__":
    filling_types = [
        "ground_beef",
        "ground_turkey",
        "any_meat",
        "chicken",
        "vegetarian"
    ]

    products = load_products()["filling"]

    print("\nGround turkey availability:")

    for chain in CHAINS:
        turkey = [
            product for product in products
            if product["chain"] == chain
            and filling_matches(product, "ground_turkey")
        ]

        print(f"\n{chain}: {len(turkey)} products")

        for product in turkey:
            print(
                f"  {product['name']} | "
                f"{product['store']} | "
                f"${product['price_cents'] / 100:.2f}"
            )

    results = {}

    for filling_type in filling_types:
        result = optimize(filling_type)
        results[filling_type] = result

        print(f"\n=== {filling_type.upper()} ===")
        print("Available chains:", list(result["by_chain"]))

        for n in [1, 5, 10, 20, 50, 100]:
            overall = result["overall"][n]
            single = result["single"][n]

            print(
                f"{n:3} tacos | "
                f"Overall: ${overall['cost']:.2f} | "
                f"Single: ${single['cost']:.2f} "
                f"({single['chain']})"
            )

    output = {
        "by_filling": {
            filling_type: {
                "max_tacos": result["max_tacos"],
                "overall": result["overall"],
                "single": result["single"]
            }
            for filling_type, result in results.items()
            if filling_type != "ground_turkey"
        }
    }

    path = DATA / "optimal_taco_costs.json"
    path.write_text(json.dumps(output, indent=2))

    print(f"\nCreated {path}")
