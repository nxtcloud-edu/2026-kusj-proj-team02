document.documentElement.classList.add("js");
const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => entry.isIntersecting && entry.target.classList.add("revealed"));
}, { threshold: 0.15 });
document.querySelectorAll(".reveal").forEach((element) => observer.observe(element));
