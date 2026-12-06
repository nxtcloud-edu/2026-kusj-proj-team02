import "@testing-library/jest-dom/vitest";

window.requestAnimationFrame = (callback: FrameRequestCallback): number => (
  window.setTimeout(() => callback(performance.now()), 0)
);
Element.prototype.scrollIntoView = () => undefined;
window.scrollTo = () => undefined;
