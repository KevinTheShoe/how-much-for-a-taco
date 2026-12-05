// Reusable scroll-driven storytelling.
//
// Markup:
//   <section class="scrolly">
//     <div class="scrolly-steps"> <div class="scrolly-step">…</div> … </div>
//     <div class="scrolly-graphic"> <div class="scrolly-figure">…</div> </div>
//   </section>
//
// Any element inside the figure with data-reveal="n" appears from step n
// (counting from 1) and disappears again when scrolling back above it.
// Layout (sticky positioning, transitions, breakpoints) lives in style.css.

const HYSTERESIS = 16; // px a step must pass the trigger line, to avoid flicker

// Options, for stories that differ from the default side-by-side one:
//   onStage(shown, total)   the stage changed
//   onScroll(stage, p)      every scrolled frame; p is how far (0–1) into the stage
//   fits()                  whether the figure can be pinned (default: measured)
// A step without .scrolly-text is itself the thing that crosses the trigger line.
export function scrollytelling(root, { onStage, onScroll, fits } = {}) {
	const steps = [...root.querySelectorAll('.scrolly-step')];
	const figure = root.querySelector('.scrolly-figure');
	const reveals = [...root.querySelectorAll('[data-reveal]')];
	let stage = 0;
	let isStatic = false;
	let queued = false;

	function apply(next) {
		stage = next;
		// in static mode everything is shown at once
		const shown = isStatic ? steps.length : stage;
		for (const node of reveals) {
			const visible = Number(node.dataset.reveal) <= shown;
			node.classList.toggle('is-revealed', visible);
			node.inert = !visible; // no clicks, focus or screen reader access
		}
		steps.forEach((step, i) => step.classList.toggle('is-active', i + 1 === stage));
		root.dataset.stage = stage;
		onStage?.(shown, steps.length);
	}

	// a step takes over once the top of its text rises above this height
	function triggerLine() {
		const height = window.innerHeight;
		if (fits) return height * 0.5;
		if (!root.classList.contains('is-stacked')) return height * 0.7;
		// stacked: the text is read in the space below the graphic
		const below = Math.min(figure.offsetHeight, height);
		return below + (height - below) * 0.7;
	}

	function update() {
		queued = false;
		const line = triggerLine();
		const tops = steps.map((step) => (step.querySelector('.scrolly-text') ?? step).getBoundingClientRect().top);
		let next = stage || 1;
		while (next < steps.length && tops[next] <= line - HYSTERESIS) next++;
		while (next > 1 && tops[next - 1] > line + HYSTERESIS) next--;
		if (next !== stage) apply(next);
		if (onScroll && !isStatic) {
			const box = steps[stage - 1].getBoundingClientRect();
			onScroll(stage, Math.min(1, Math.max(0, (line - box.top) / box.height)));
		}
	}

	function queue() {
		if (queued) return;
		queued = true;
		requestAnimationFrame(update);
	}

	// pick the layout that suits the window
	function measure() {
		root.classList.toggle('is-stacked', !fits && window.matchMedia('(max-width: 900px)').matches);
		// a graphic taller than the window can't be pinned without cutting it off
		// (stacked layouts also need room under the graphic for the text)
		const height = [...figure.children].reduce((sum, child) => sum + child.offsetHeight, 0);
		const room = window.innerHeight * (root.classList.contains('is-stacked') ? 0.82 : 1);
		const tooTall = fits ? !fits() : height > room;
		const changed = tooTall !== isStatic;
		isStatic = tooTall;
		root.classList.toggle('is-static', isStatic);
		if (changed) apply(stage || 1);
		// Centre the pinned figure by where it sticks, not by stretching it to
		// the window's height, which would leave blank space around the section.
		const spare = window.innerHeight - figure.offsetHeight;
		const stacked = root.classList.contains('is-stacked');
		figure.style.top = `${stacked ? 0 : Math.max(0, spare / 2)}px`;
		queue();
	}

	root.classList.add('is-ready');
	apply(1);
	measure();
	window.addEventListener('scroll', queue, { passive: true });
	window.addEventListener('resize', measure);
	new ResizeObserver(measure).observe(figure);
}
