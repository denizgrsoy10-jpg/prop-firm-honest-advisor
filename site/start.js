/* Runs before the first paint: the moving page, or the calm one for people who turned motion off. */
document.documentElement.classList.add(window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "still" : "live");
