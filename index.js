import data from './data/picker.json' with { type: 'json' };


let picker = {
	'row': 'shell',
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
	picker.row = el.dataset.pickerRow;
	// remove active from siblings
	for (const sibling of el.parentElement.children) {
		sibling.classList.remove('picker-active');
	}
	// give active to self
	el.classList.add('picker-active');
	// change results to corresponding data
	document.getElementById('picker-results').replaceChildren(...data[picker.row].map(productCard));
}


// row click event handlers
document.querySelectorAll('[data-picker-row]').forEach((el) => {
	el.addEventListener('click', function() { rowClick(this); });
});


rowClick(document.querySelector('[data-picker-row="shell"]')); // hacky but we're short on time
