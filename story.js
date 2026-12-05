// Story behaviour after the break-even calculator: data-driven takeaways.
// Takeaways are read from the same files the charts are drawn from.

const money = (n) => '$' + n.toFixed(2);
const strong = (text) => {
	const node = document.createElement('strong');
	node.textContent = text;
	return node;
};
const write = (id, ...parts) => document.getElementById(id).replaceChildren(...parts);

const storeNames = { Kingsoopers: 'King Soopers', Wholefoods: 'Whole Foods' };
const storeName = (name) => storeNames[name] ?? name;
const isStore = (text) => /^(King ?[Ss]oopers|Safeway|Whole ?[Ff]oods)$/.test(text);
const isPrice = (text) => /^\$\d+\.\d{2}$/.test(text);


// ---------- break-even takeaway ----------

// fades in once the reader uses the calculator, or has scrolled past it without
{
	const takeaway = document.getElementById('be-takeaway');
	const figure = takeaway.closest('.scrolly-figure');
	const show = () => takeaway.classList.remove('is-waiting');
	takeaway.classList.add('is-waiting');

	figure.addEventListener('input', show);
	figure.addEventListener('change', show);
	figure.addEventListener('click', (e) => {
		if (e.target.closest('.be-filling-card, #break-even-chart')) show();
	});

	const next = document.querySelector('.be-transition');
	const passed = () => {
		if (next.getBoundingClientRect().top > window.innerHeight * 0.85) return;
		show();
		window.removeEventListener('scroll', passed);
	};
	window.addEventListener('scroll', passed, { passive: true });
	passed();
}


// ---------- calories per dollar ----------

async function calories() {
	const response = await fetch('./visualizations/calories_per_dollar.json');
	const spec = await response.json();
	const items = Object.values(spec.datasets)[0];

	const best = items.reduce((a, b) => (b.calories_per_dollar > a.calories_per_dollar ? b : a));
	const taco = items.find((item) => item.item_name === 'Crunchy Taco');
	write('calories-takeaway',
		'At just ', strong(money(best.item_price)), ', the ', strong(best.item_name), ' provides ',
		strong(`${(best.calories_per_dollar / taco.calories_per_dollar).toFixed(1)} times`),
		' as many calories per dollar as a Crunchy Taco.');

	// narrow screens: wrap long names so the bars keep their room
	if (window.matchMedia('(max-width: 600px)').matches) {
		for (const layer of spec.layer) {
			Object.assign(layer.encoding.y.axis, {
				labelExpr: "split(replace(datum.label, /^(.{8,20}) /, '$1|'), '|')",
				labelFontSize: 11,
				labelPadding: 4,
			});
		}
		spec.height = { step: 32 };
	}

	await vegaEmbed('#calories-per-dollar', spec, { actions: false, renderer: 'svg' });
}


// ---------- chart files drawn by Matplotlib ----------

// Matplotlib draws text as shapes but keeps each string in a comment
async function loadSvg(file) {
	const response = await fetch(file);
	if (!response.ok) throw new Error(`${file}: ${response.status}`);
	const svg = new DOMParser().parseFromString(await response.text(), 'image/svg+xml').documentElement;
	const walker = svg.ownerDocument.createTreeWalker(svg, NodeFilter.SHOW_COMMENT);
	const texts = [];
	while (walker.nextNode()) texts.push(walker.currentNode.data.trim());
	return { svg, texts };
}

async function grocery() {
	const { texts } = await loadSvg('./visualizations/grocery_store_comparison.svg');
	const names = texts.filter(isStore);
	const totals = texts.filter(isPrice).map((t) => Number(t.slice(1)));
	if (!names.length || names.length !== totals.length) return;

	const stores = names.map((name, i) => ({ name: storeName(name), total: totals[i] }))
		.sort((a, b) => a.total - b.total);
	const low = stores[0];
	const high = stores[stores.length - 1];
	const count = Number(texts.join(' ').match(/each of the (\d+) menu items/)?.[1]);
	if (!count) return;
	write('grocery-takeaway',
		strong(low.name), ' is the cheapest overall: an average of ', strong(money(low.total / count)),
		' in ingredients per item, ',
		strong(`${Math.round((1 - low.total / high.total) * 100)}% less`),
		` than ${high.name} (${money(high.total / count)}).`);
}


// ---------- ingredient breakdown sizing ----------

// the chart is a fixed size: shrink it to fit, but not so far that it can't be read
const box = document.getElementById('ingredient-cost-breakdown');
const frame = box.querySelector('iframe');
new ResizeObserver(() => {
	const scale = Math.min(1, Math.max(0.6, box.clientWidth / 1116));
	frame.style.transformOrigin = 'top left';
	frame.style.transform = `scale(${scale})`;
	frame.style.marginBottom = `${-1220 * (1 - scale)}px`;
}).observe(box);


// ---------- heatmap takeaway ----------

async function heatmap() {
	const { texts } = await loadSvg('./visualizations/menu_item_cost_heatmap.svg');
	const stores = texts.filter(isStore);
	const prices = texts.filter(isPrice).map((t) => Number(t.slice(1)));
	const rows = prices.length / stores.length;
	// text order in the file: store names, item names, then cell prices row by row
	const items = texts.slice(stores.length, stores.length + rows);
	if (!Number.isInteger(rows) || !rows) return;

	let widest;
	const exceptions = new Map(); // store → items it wins instead of the overall cheapest
	const columnTotals = stores.map((_, j) => items.reduce((sum, __, i) => sum + prices[i * stores.length + j], 0));
	const overall = columnTotals.indexOf(Math.min(...columnTotals));
	items.forEach((item, i) => {
		const row = prices.slice(i * stores.length, (i + 1) * stores.length);
		const gap = Math.max(...row) - Math.min(...row);
		const winner = row.indexOf(Math.min(...row));
		if (row[winner] < row[overall]) exceptions.set(winner, [...(exceptions.get(winner) ?? []), item]);
		if (!widest || gap > widest.gap) widest = { item, row, gap };
	});
	const low = Math.min(...widest.row);
	const high = Math.max(...widest.row);
	const list = new Intl.ListFormat('en-US');
	const wins = [...exceptions].map(([j, won]) =>
		`${storeName(stores[j])} is cheaper than ${storeName(stores[overall])} for the ${list.format(won)}. `);
	write('heatmap-takeaway',
		wins.length ? 'Not always: ' : '', ...wins,
		'The biggest gap is the ', strong(widest.item), ': ',
		strong(money(low)), ` in ingredients at ${storeName(stores[widest.row.indexOf(low)])} versus `,
		strong(money(high)), ` at ${storeName(stores[widest.row.indexOf(high)])}.`);
}

for (const task of [calories, grocery, heatmap]) task().catch(console.error);
