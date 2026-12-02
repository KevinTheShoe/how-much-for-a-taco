import shells from './data/shells.json' with { type: 'json' };
import fillings from './data/fillings.json' with { type: 'json' };
import cheeses from './data/cheeses.json' with { type: 'json' };
import lettuces from './data/lettuces.json' with { type: 'json' };

function setActive(el) {
	// remove active from siblings
	for (const sibling of el.parentElement.children) {
		sibling.classList.remove('picker-active');
	}
	// give active to self
	el.classList.add('picker-active');
}

document.getElementById('shell-row').addEventListener('click', function() {
	setActive(this);
});
document.getElementById('filling-row').addEventListener('click', function() {
	setActive(this);
});
document.getElementById('cheese-row').addEventListener('click', function() {
	setActive(this);
});
document.getElementById('lettuce-row').addEventListener('click', function() {
	setActive(this);
});
