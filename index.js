import data from './data/picker.json' with { type: 'json' };


let picker_row = 'shell';
let picker = {
	'shell': data.shell[0],
	'filling': data.filling[0],
	'cheese': data.cheese[0],
	'lettuce': data.lettuce[0],
}


// element factories
function el(tag, cls, text) {
	const node = document.createElement(tag);
	if (cls) node.className = cls;
	if (text !== undefined) node.textContent = text;
	return node;
}
export function img(src) {
	const node = el('img');
	node.loading = 'lazy';
	node.src = src;
	return node;
}

// formatting utils
export function money(n) {
	return '$' + n.toFixed(2);
}

function productCard(p) {
	const card = el('div', 'card');

	// image, price, price per, coupons, name, store, time of last scan
	card.append(img(p.image));
	const line = el('div', 'price-line');
	line.append(el('span', 'price', money(p.price)), el('span', 'per', `${p.units} ${p.unit}`));
	card.append(line);
	card.append(el('div', 'name', p.name));
	card.append(el('div', 'meta', p.store));

	// info for history graph
	card.dataset.product = p.id;

	// make clickable
	card.tabIndex = 0;
	card.setAttribute('role', 'button');

	return card;
}


function updateTable() {
	// units per taco (count for shells, ounces for everything else)
	const portions = {
		shell: 1,
		filling: 1.3,
		cheese: 0.5,
		lettuce: 0.25,
	};

	// get servings per item
	const servings = {};
	for (const key in picker) {
		servings[key] = picker[key].units / portions[key];
	}

	// get maximum tacos from a single item
	const max = Math.floor(Math.max(...Object.values(servings)));
	let total = 0;
	let tacos = max;

	// update each row
	for (const key in picker) {
		const item = picker[key];
		const row = document.querySelector(`[data-picker-row="${key}"]`);

		// multiply without exceeding max tacos
		let mult = 1;
		while (Math.floor(servings[key] * (mult + 1)) <= max) {
			mult++;
		}

		row.querySelector('.picker-picked').replaceChildren(productCard(item));
		row.querySelector('.picker-mult').textContent = `x ${mult}`;
		row.querySelector('.picker-cost').textContent = money(item.price * mult);
		row.querySelector('.picker-tacos').textContent = Math.floor(servings[key] * mult);

		total += item.price * mult;
		tacos = Math.min(tacos, Math.floor(servings[key] * mult));
	}

	// compare total cost to taco bell
	const tb_price = 1.99;
	const tb_total = tacos * tb_price;
	const savings = tb_total - total;
	const percent = savings / tb_total * 100;

	document.getElementById('picker-summary').innerHTML = `
		Home: <strong>${money(total)} (${money(total / tacos)} per taco)</strong> for ${tacos} tacos
		<br>
		Taco Bell: <strong>${money(tb_total)} (${money(tb_price)} per taco)</strong> for ${tacos} tacos
		<br>
		${savings >= 0 ? 'Save' : 'Spend'} <strong>${money(Math.abs(savings))} (${Math.abs(percent).toFixed(1)}%)</strong> ${savings >= 0 ? '' : 'more '}at home.
	`;
}


function rowClick(el) {
	// set row
	picker_row = el.dataset.pickerRow;
	// remove active from siblings
	for (const sibling of el.parentElement.children) {
		sibling.classList.remove('picker-active-row');
	}
	// give active to self
	el.classList.add('picker-active-row');
	// change results to corresponding data
	document.getElementById('picker-results').replaceChildren(...data[picker_row].map(productCard));
	highlightPicked();
}

function highlightPicked() {
	// get currently picked IDs
	const picked_ids = Object.values(picker).map(item => String(item.id));
	// go through all product cards on the page and set picker-picked
	document.querySelectorAll('[data-product]').forEach((card) => {
		card.classList.toggle('highlight', picked_ids.includes(card.dataset.product));
	});
}


// row click event handlers
document.querySelectorAll('[data-picker-row]').forEach((el) => {
	el.addEventListener('click', function() { rowClick(this); });
});

// card click event handler
document.getElementById('picker-results').addEventListener('click', e => {
	const picked = e.target.closest('[data-product]');
	if (!picked) return;
	picker[picker_row] = data[picker_row].find((item) => String(item.id) === picked.dataset.product);
	updateTable();
	highlightPicked();
});


updateTable();
rowClick(document.querySelector('[data-picker-row="shell"]')); // hacky but we're short on time
