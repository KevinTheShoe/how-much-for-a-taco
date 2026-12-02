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
document.addEventListener('click', e => {
	const picked = e.target.closest('[data-product]');
	if (!picked) return;
	picker[picker_row] = data[picker_row].find((item) => String(item.id) === picked.dataset.product);
	highlightPicked();
});


rowClick(document.querySelector('[data-picker-row="shell"]')); // hacky but we're short on time
