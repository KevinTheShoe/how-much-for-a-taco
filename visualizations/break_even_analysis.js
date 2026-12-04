async function initializeBreakEven() {
    const section = document.getElementById(
        "break-even-section"
    );

    if (!section) return;

    const loadJSON = async path => {
        const response = await fetch(path);

        if (!response.ok) {
            throw new Error(`Could not load ${path}`);
        }

        return response.json();
    };

    const [optimizationData, restaurant, spec] = await Promise.all([
        loadJSON("./data/optimal_taco_costs.json"),
        loadJSON("./data/restaurant_taco_price.json"),
        loadJSON("./visualizations/break_even_analysis.json")
    ]);

    const HOURLY_WAGE = 16.82;
    const PREP_MINUTES = 10;
    const MINUTES_PER_TACO = 0.5;

    let optimal = optimizationData.by_filling.ground_beef;
    // Only the cheapest single-store basket is shown.
    const strategy = "single";
    let quantity = 5;
    let includeTime = false;

    const get = id => document.getElementById(id);

    const money = value =>
        `$${Number(value).toFixed(2)}`;

    function preparationMinutes(n) {
        return n === 0
            ? 0
            : PREP_MINUTES + MINUTES_PER_TACO * n;
    }

    function preparationCost(n) {
        return includeTime
            ? preparationMinutes(n) * HOURLY_WAGE / 60
            : 0;
    }

    function groceryCost(n) {
        return optimal[strategy][n].cost;
    }

    function homemadeCost(n) {
        return groceryCost(n) + preparationCost(n);
    }

    function chartMaximum(n) {
        if (n <= 15) return 15;

        const step = n <= 20 ? 5 : 10;

        return Math.min(
            optimal.max_tacos,
            Math.ceil(n / step) * step
        );
    }

    function firstCheaperQuantity() {
        for (let n = 1; n <= optimal.max_tacos; n++) {
            if (homemadeCost(n) < n * restaurant.price) {
                return n;
            }
        }

        return null;
    }

    function chartRows() {
        const rows = [];
        const first = firstCheaperQuantity();

        const maximum = chartMaximum(
            Math.max(quantity, first || 0)
        );

        for (let n = 1; n <= optimal.max_tacos; n++) {
            rows.push({
                quantity: n,
                method: "Homemade",
                cost: homemadeCost(n) / n,
                total: homemadeCost(n),
                selected: n === quantity,
                endpoint: n === maximum,
                firstCheaper: n === first,
                annotation: n === first
                    ? `Cheaper at ${n} tacos`
                    : ""
            });

            rows.push({
                quantity: n,
                method: "Taco Bell",
                cost: restaurant.price,
                total: n * restaurant.price,
                selected: n === quantity,
                endpoint: n === maximum
            });
        }

        return rows;
    }

    spec.datasets = spec.datasets || {};
    spec.datasets.costs = chartRows();


    const embedded = await vegaEmbed(
        "#break-even-chart",
        spec,
        { actions: false, tooltip: false }
    );

    const view = embedded.view;

    const chartElement = get("break-even-chart");
    chartElement.style.position = "relative";

    function createOverlay(className) {
        const element = document.createElement("div");
        element.className = className;
        element.hidden = true;
        chartElement.appendChild(element);
        return element;
    }

    const homeTip = createOverlay("be-simple-tooltip");
    const bellTip = createOverlay("be-simple-tooltip");
    const cheaperLabel = createOverlay("be-cheaper-label");

    const arrow = document.createElementNS(
        "http://www.w3.org/2000/svg", "svg"
    );

    arrow.setAttribute("class", "be-cheaper-arrow");
    arrow.setAttribute("width", "65");
    arrow.setAttribute("height", "48");
    arrow.setAttribute("viewBox", "0 0 65 48");

    arrow.innerHTML = `
        <path d="M58 3 Q24 8 9 39"
              fill="none"
              stroke="#36399a"
              stroke-width="1.8"/>
        <path d="M7 29 L9 39 L19 35"
              fill="none"
              stroke="#36399a"
              stroke-width="1.8"/>
    `;

    chartElement.appendChild(arrow);

    function coordinates(n, cost) {
        const origin = view.origin();
        const xs = view.scale("x");
        const ys = view.scale("y");

        return {
            x: origin[0] + xs(n),
            y: origin[1] + ys(cost)
        };
    }

    function renderTip(element, title, total, n) {
        element.replaceChildren();

        const heading = document.createElement("strong");
        heading.textContent = title;
        element.appendChild(heading);

        for (const [label, value] of [
            ["Total cost", money(total)],
            ["Cost per taco", money(total / n)]
        ]) {
            const row = document.createElement("div");
            const key = document.createElement("span");
            const amount = document.createElement("span");

            key.textContent = label + ":";
            amount.textContent = value;

            row.append(key, amount);
            element.appendChild(row);
        }

        element.hidden = false;
    }

    function positionTip(element, point, above) {
        const width = element.offsetWidth;
        const height = element.offsetHeight;

        const x = Math.max(
            0,
            Math.min(
                chartElement.clientWidth - width,
                point.x + 12
            )
        );

        element.style.left = x + "px";
        element.style.top = (
            above ? point.y - height - 12 : point.y + 14
        ) + "px";
    }

    function hideTooltips() {
        homeTip.hidden = true;
        bellTip.hidden = true;
    }

    function renderHover(n) {
        if (!Number.isInteger(n) ||
            n < 1 ||
            n > optimal.max_tacos) {
            hideTooltips();
            return;
        }

        const home = homemadeCost(n);
        const bell = restaurant.price * n;

        const homePoint = coordinates(n, home / n);
        const bellPoint = coordinates(n, restaurant.price);

        renderTip(homeTip, "Homemade", home, n);
        renderTip(bellTip, "Taco Bell", bell, n);

        positionTip(
            homeTip,
            homePoint,
            homePoint.y < bellPoint.y
        );

        positionTip(
            bellTip,
            bellPoint,
            bellPoint.y <= homePoint.y
        );
    }

    function renderCheaperLabel() {
        const n = firstCheaperQuantity();

        if (n === null) {
            cheaperLabel.hidden = true;
            arrow.style.display = "none";
            return;
        }

        const domain = view.scale("x").domain();

        if (n < domain[0] || n > domain[1]) {
            cheaperLabel.hidden = true;
            arrow.style.display = "none";
            return;
        }

        const point = coordinates(
            n, homemadeCost(n) / n
        );

        cheaperLabel.textContent =
            `Cheaper at ${n} tacos`;

        cheaperLabel.hidden = false;
        cheaperLabel.style.left = (point.x + 22) + "px";
        cheaperLabel.style.top = (point.y - 75) + "px";

        arrow.style.display = "block";
        arrow.style.left = (point.x - 9) + "px";
        arrow.style.top = (point.y - 44) + "px";
    }

    view.addSignalListener("taco_hover", (_, value) => {
        const n = value?.quantity?.[0];

        if (n === undefined) {
            hideTooltips();
        } else {
            renderHover(Number(n));
        }
    });

    chartElement.addEventListener(
        "pointerleave", hideTooltips
    );

    view.addSignalListener(
        "taco_view_quantity",
        () => {
            hideTooltips();
            requestAnimationFrame(renderCheaperLabel);
        }
    );



    function resetView() {
        const maximum = chartMaximum(
            Math.max(quantity, firstCheaperQuantity() || 0)
        );

        return view.signal(
            "taco_view_quantity",
            [0, maximum]
        ).runAsync();
    }



    function renderBasket(result) {
        const basket = get("break-even-basket");
        basket.replaceChildren();

        for (const product of result.basket) {
            const row = document.createElement("li");
            row.className = "be-ingredient";

            const information = document.createElement("div");
            information.className = "be-ingredient-info";

            const name = document.createElement("strong");
            name.textContent = product.name;

            const details = document.createElement("span");
            details.className = "be-ingredient-detail";

            details.textContent =
                `${product.packages} × ` +
                `${product.package_quantity} ${product.unit}`;

            const price = document.createElement("strong");
            price.className = "be-ingredient-price";
            price.textContent = money(product.cost);

            information.append(name, details);
            row.append(information, price);
            basket.appendChild(row);
        }
    }

    async function update() {
        const result = optimal[strategy][quantity];

        const grocery = groceryCost(quantity);
        const time = preparationCost(quantity);
        const home = grocery + time;
        const tacoBell = quantity * restaurant.price;
        const savings = tacoBell - home;
        const first = firstCheaperQuantity();

        // Every single-store basket comes from one store,
        // e.g. "King Soopers 30th St": show the chain as the
        // receipt header and the location beside the list size.
        const store = result.stores[0] || "";
        const location = store.startsWith(result.chain)
            ? store.slice(result.chain.length).trim()
            : store;

        get("be-receipt-store").textContent = result.chain;

        get("break-even-basket-description").textContent =
            [location, `Shopping list for ${quantity} tacos`]
                .filter(Boolean)
                .join(" · ");

        get("be-grocery-total").textContent =
            money(grocery);

        get("be-time-row").hidden = !includeTime;
        get("be-adjusted-row").hidden = !includeTime;

        get("be-time-label").textContent =
            `Preparation time (${preparationMinutes(quantity)} min)`;

        get("be-time-cost").textContent =
            money(time);

        get("be-adjusted-total").textContent =
            money(home);

        get("be-restaurant-total").textContent =
            money(tacoBell);

        get("break-even-savings-label").textContent =
            savings >= 0
                ? "Total savings"
                : "Additional homemade cost";

        get("break-even-savings").textContent =
            money(Math.abs(savings));

        renderBasket(result);

        await view.change(
            "costs",
            vega.changeset()
                .remove(() => true)
                .insert(chartRows())
        ).runAsync();

        hideTooltips();
        renderCheaperLabel();
    }

    // Serialize chart updates so rapid input changes
    // do not trigger overlapping Vega renders.
    let pending = Promise.resolve();

    function refresh() {
        pending = pending
            .then(update)
            .catch(error => {
                console.error("Break-even update:", error);
            });
    }

    const fillingCards = section.querySelectorAll(
        "[data-filling]"
    );

    fillingCards.forEach(card => {
        card.addEventListener("click", () => {
            optimal = optimizationData.by_filling[
                card.dataset.filling
            ];

            fillingCards.forEach(other => {
                other.classList.toggle(
                    "active", other === card
                );

                other.setAttribute(
                    "aria-pressed", String(other === card)
                );
            });

            refresh();

            pending = pending
                .then(resetView)
                .catch(console.error);
        });
    });

    const input = get("break-even-input");

    input.max = optimal.max_tacos;
    input.value = quantity;

    input.addEventListener("input", () => {
        const value = input.valueAsNumber;

        if (
            Number.isInteger(value) &&
            value >= 1 &&
            value <= optimal.max_tacos
        ) {
            quantity = value;
            refresh();
            resetView().catch(console.error);
        }
    });

    input.addEventListener("change", () => {
        const value = input.valueAsNumber;

        if (Number.isFinite(value)) {
            quantity = Math.max(
                1,
                Math.min(
                    optimal.max_tacos,
                    Math.round(value)
                )
            );
        }

        input.value = quantity;
        refresh();
    });

    get("be-include-time").addEventListener(
        "change", event => {
            includeTime = event.target.checked;
            refresh();
        }
    );

    await update();
    await resetView();
    renderCheaperLabel();
}

initializeBreakEven().catch(error => {
    console.error("Break-even visualization:", error);
});
