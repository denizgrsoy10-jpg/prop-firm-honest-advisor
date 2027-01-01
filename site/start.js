/* Runs before the first paint: the moving page, or the calm one for people who turned motion off and for old browsers. */
document.documentElement.classList.add(window.matchMedia("(prefers-reduced-motion: reduce)").matches || !(window.CSS && CSS.supports("height", "1svh")) ? "still" : "live");
