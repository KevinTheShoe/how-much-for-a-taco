import { scrollytelling } from '../scrollytelling.js';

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
    // `optimal`, `quantity` and `includeTime` are what is on screen right now.
    let quantity = 1;
    let includeTime = false;

    // The reader's own selections. The guided story never writes to these.
    const user = { filling: "ground_beef", quantity: 1, includeTime: false };

    // Set while the story is driving the screen, null once the reader is.
    // `drawn` is how far along x the homemade line reaches (0 = hidden).
    let guide = { stage: 0, drawn: 0 };

    const get = id => document.getElementById(id);

    const money = value =>
        `$${Number(value).toFixed(2)}`;

    function preparationMinutes(n) {
        return n === 0
            ? 0
            : PREP_MINUTES + MINUTES_PER_TACO * n;
    }

    function preparationCost(n, timed = includeTime) {
        return timed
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

    function firstCheaperQuantity(data = optimal, timed = includeTime) {
        for (let n = 1; n <= data.max_tacos; n++) {
            const home = data[strategy][n].cost + preparationCost(n, timed);

            if (home < n * restaurant.price) {
                return n;
            }
        }

        return null;
    }

    // Sentence under the chart. It matches the chart: ground beef without
    // time during the guided story, the reader's own choices afterwards.
    // It never depends on the quantity.
    function renderTakeaway() {
        const choice = guide
            ? { filling: "ground_beef", includeTime: false }
            : user;
        const filling = section
            .querySelector(`[data-filling="${choice.filling}"] span`)
            .textContent.toLowerCase();
        const data = optimizationData.by_filling[choice.filling];
        const first = firstCheaperQuantity(data, choice.includeTime);
        const time =
            `${choice.includeTime ? "" : "without "}` +
            "accounting for preparation time";

        const bold = text => {
            const node = document.createElement("strong");
            node.textContent = text;
            return node;
        };

        const middle = first === null
            ? [" taco, making them from your grocery ingredients " +
               "doesn't start saving money within ",
               bold(`${data.max_tacos} tacos`), ", "]
            : [" taco, you'd need to make at least ",
               bold(`${first} ${first === 1 ? "taco" : "tacos"}`),
               " from your grocery ingredients to start saving money, "];

        get("be-takeaway").replaceChildren(
            "For a ", bold(filling), ...middle, bold(time), "."
        );
    }

    // The first time one more taco makes each taco dearer, and why.
    function firstRise() {
        // ounces of filling per taco, as in taco_optimizer.py
        const FILLING_OUNCES = 1.5;

        const filling = section.querySelector(
            "[data-filling].active"
        ).dataset.filling;
        const food = {
            ground_beef: "pack of beef",
            chicken: "pack of chicken",
            vegetarian: "can of beans"
        }[filling];

        for (let n = 2; n <= optimal.max_tacos; n++) {
            if (homemadeCost(n) / n <= homemadeCost(n - 1) / (n - 1)) {
                continue;
            }

            const pack = optimal[strategy][n - 1].basket.find(
                item => item.ingredient === "filling"
            );
            const ounces = pack.packages * pack.package_quantity;

            return {
                quantity: n,
                note: [
                    `Cost jumps at ${n} tacos:`,
                    ...(ounces < n * FILLING_OUNCES
                        ? [`one ${ounces} oz ${food}`,
                           "is no longer enough"]
                        : ["you need to buy more groceries"])
                ]
            };
        }

        return null;
    }

    function chartRows() {
        const rows = [];
        const first = firstCheaperQuantity();
        const rise = firstRise();
        const top = extentRows()[0].cost;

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
                // only while 11 to 13 tacos are selected
                riseNote: n === rise?.quantity &&
                    quantity >= n && quantity < 14
                    ? rise.note
                    : null,
                // ends of the leader, as shares of the chart's height
                riseFrom: homemadeCost(n) / n + top * 0.03,
                riseTo: homemadeCost(n) / n + top * 0.27,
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

        return guide ? guidedRows(rows) : rows;
    }

    // The same rows, limited to what the story has revealed so far.
    function guidedRows(rows) {
        const { stage, drawn } = guide;

        // Once the homemade line is complete (15 tacos), its label
        // and the Taco Bell line appear together.
        const complete =
            drawn >= Math.max(15, firstCheaperQuantity() || 0);

        const visible = rows.filter(row =>
            row.method === "Homemade"
                ? row.quantity <= drawn
                : complete
        );

        // The break-even annotation waits for its own step.
        if (stage < 3) {
            visible.forEach(row => {
                row.firstCheaper = false;
                row.annotation = "";
            });
        }

        // The tip of the line, between two whole numbers of tacos.
        const whole = Math.floor(drawn);

        if (drawn > whole && whole >= 1) {
            const from = homemadeCost(whole) / whole;
            const to = homemadeCost(whole + 1) / (whole + 1);

            visible.push({
                quantity: drawn,
                method: "Homemade",
                cost: from + (to - from) * (drawn - whole)
            });
        }

        return visible;
    }

    // Tallest point of the full data, so the y axis holds still
    // while parts of the lines are hidden.
    function extentRows() {
        let top = restaurant.price;

        for (let n = 1; n <= optimal.max_tacos; n++) {
            top = Math.max(top, homemadeCost(n) / n);
        }

        return [{ cost: top }];
    }

    spec.datasets = spec.datasets || {};
    spec.datasets.costs = chartRows();
    spec.datasets.extent = extentRows();
    spec.layer.push({
        data: { name: "extent" },
        mark: { type: "point", opacity: 0 },
        encoding: {
            y: { field: "cost", type: "quantitative", title: "Cost per taco" }
        }
    });


    // Annotation where the homemade line first goes back up: a short
    // leader from the point to a two-line note in the space above.
    const riseY = field => ({
        field,
        type: "quantitative",
        title: "Cost per taco"
    });
    const riseX = { field: "quantity", type: "quantitative" };
    const riseOnly = [{ filter: "isValid(datum.riseNote)" }];

    spec.layer.push(
        {
            transform: riseOnly,
            mark: { type: "rule", color: "#36399a", strokeWidth: 1 },
            encoding: {
                x: riseX,
                y: riseY("riseFrom"),
                y2: { field: "riseTo" }
            }
        },
        {
            transform: riseOnly,
            mark: {
                type: "text",
                color: "#36399a",
                dy: -39,
                fontSize: 13,
                fontWeight: "bold"
            },
            encoding: {
                x: riseX,
                y: riseY("riseTo"),
                text: { field: "riseNote" }
            }
        }
    );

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
            [location, `Shopping list for ${quantity} ` +
                    (quantity === 1 ? "taco" : "tacos")]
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

        await view
            .change(
                "costs",
                vega.changeset()
                    .remove(() => true)
                    .insert(chartRows())
            )
            .change(
                "extent",
                vega.changeset()
                    .remove(() => true)
                    .insert(extentRows())
            )
            .runAsync();

        hideTooltips();
        renderCheaperLabel();
    }

    // Serialize chart updates so rapid input changes
    // do not trigger overlapping Vega renders.
    let pending = Promise.resolve();

    let queued = false;

    function refresh() {
        renderTakeaway();

        // One waiting update is enough: it reads the latest state,
        // so fast scrolling never builds up a backlog.
        if (queued) return;
        queued = true;

        pending = pending
            .then(() => {
                queued = false;
                return update();
            })
            .catch(error => {
                console.error("Break-even update:", error);
            });
    }

    const fillingCards = section.querySelectorAll(
        "[data-filling]"
    );

    fillingCards.forEach(card => {
        card.addEventListener("click", () => {
            user.filling = card.dataset.filling;
            showFilling(user.filling);
            refresh();

            pending = pending
                .then(resetView)
                .catch(console.error);
        });
    });

    function showFilling(filling) {
        optimal = optimizationData.by_filling[filling];

        fillingCards.forEach(card => {
            const active = card.dataset.filling === filling;

            card.classList.toggle("active", active);
            card.setAttribute("aria-pressed", String(active));
        });
    }

    const input = get("break-even-input");
    const timeToggle = get("be-include-time");

    input.max = optimal.max_tacos;
    input.value = quantity;

    input.addEventListener("input", () => {
        const value = input.valueAsNumber;

        if (
            Number.isInteger(value) &&
            value >= 1 &&
            value <= optimal.max_tacos
        ) {
            quantity = user.quantity = value;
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

        input.value = user.quantity = quantity;
        refresh();
    });

    timeToggle.addEventListener(
        "change", event => {
            includeTime = user.includeTime = event.target.checked;
            refresh();
        }
    );

    // ---------- Scroll story ----------

    // Ground beef, no preparation time: what the story talks about.
    const storyData = optimizationData.by_filling.ground_beef;
    const breakEven = firstCheaperQuantity(storyData, false);
    const lastDrawn = Math.max(15, breakEven || 0);

    // Until changed, the reader starts where the story leaves off.
    user.quantity = breakEven || 1;

    const story = get("be-story");
    const reducedMotion =
        window.matchMedia("(prefers-reduced-motion: reduce)");
    // Smaller windows can't hold the whole graphic, so are not pinned.
    const pinnable =
        window.matchMedia("(min-width: 951px) and (min-height: 660px)");

    function show(state) {
        showFilling(state.filling);
        quantity = state.quantity;
        includeTime = state.includeTime;
        input.value = quantity;
        timeToggle.checked = includeTime;
        refresh();
    }

    // The line reaches this many tacos before the algorithm is mentioned.
    const ALGORITHM_NOTE_AT = 4;
    const algorithmNote = get("be-algorithm-note");

    function showGuided(stage, progress) {
        let drawn = stage === 1 ? 0 : lastDrawn;
        let tacos = stage === 1 ? 1 : breakEven || lastDrawn;

        if (stage === 2) {
            // finish a little early, to rest on the whole line
            const p = reducedMotion.matches
                ? 1
                : Math.min(1, progress / 0.8);

            drawn = Math.round((1 + p * (lastDrawn - 1)) * 20) / 20;
            tacos = Math.floor(drawn);
        }

        algorithmNote.classList.toggle(
            "is-waiting", drawn < ALGORITHM_NOTE_AT
        );

        if (guide &&
            guide.stage === stage &&
            guide.drawn === drawn) {
            return;
        }

        guide = { stage, drawn };
        show({
            filling: "ground_beef",
            quantity: tacos,
            includeTime: false
        });
    }

    // Reveals are handled by scrollytelling(); this decides what is
    // usable and which narration is showing.
    function onStage(stage, last) {
        const interactive = stage === last;
        const narration = story.querySelectorAll(".be-narration p");

        narration.forEach((text, i) =>
            text.classList.toggle("is-active", i + 1 === stage)
        );

        // shown and usable only at the final step
        story.querySelectorAll(
            ".be-filling-picker, .break-even-quantity-control, " +
            ".be-time-control, .be-chart-panel"
        ).forEach(node => {
            node.inert = !interactive;
        });

        if (interactive) {
            algorithmNote.classList.remove("is-waiting");
            if (!guide) return;
            guide = null;
            hideTooltips();
            show(user);
        } else {
            showGuided(stage, 0);
        }

        // back to the default x range, discarding any pan or zoom
        pending = pending.then(resetView).catch(console.error);
    }

    // The chart's height follows the window, never the story's stage.
    function fitChart() {
        const height = pinnable.matches
            ? Math.max(250, Math.min(400, window.innerHeight - 450))
            : 400;

        pending = pending
            .then(() => view.height(height).resize().runAsync())
            .catch(console.error);
    }

    // While pinned, a plain wheel scrolls the page instead of zooming
    // the chart; pinch or Ctrl/⌘ + wheel still zooms.
    chartElement.addEventListener("wheel", event => {
        if (!story.classList.contains("is-static") &&
            !event.ctrlKey &&
            !event.metaKey) {
            event.stopPropagation();
        }
    }, { capture: true });

    await resetView();
    fitChart();
    window.addEventListener("resize", fitChart);

    scrollytelling(story, {
        onStage,
        onScroll(stage, progress) {
            if (stage === 2 && guide) showGuided(stage, progress);
        },
        fits: () => pinnable.matches
    });
}

initializeBreakEven().catch(error => {
    console.error("Break-even visualization:", error);
});
