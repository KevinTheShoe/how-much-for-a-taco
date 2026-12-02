import shells from './data/shells.json' with { type: 'json' };
import fillings from './data/fillings.json' with { type: 'json' };
import cheeses from './data/cheeses.json' with { type: 'json' };
import lettuces from './data/lettuces.json' with { type: 'json' };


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


function rowClick(el, data) {
	// remove active from siblings
	for (const sibling of el.parentElement.children) {
		sibling.classList.remove('picker-active');
	}
	// give active to self
	el.classList.add('picker-active');
	// change results to corresponding data
	document.getElementById('picker-results').replaceChildren(...data.map(productCard));
}


document.getElementById('shell-row').addEventListener('click', function() {
	rowClick(this, shells);
});
document.getElementById('filling-row').addEventListener('click', function() {
	rowClick(this, fillings);
});
document.getElementById('cheese-row').addEventListener('click', function() {
	rowClick(this, cheeses);
});
document.getElementById('lettuce-row').addEventListener('click', function() {
	rowClick(this, lettuces);
});


rowClick(document.getElementById('shell-row'), shells); // hacky but we're short on time
