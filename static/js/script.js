// =============================================================
// CoffeeVision AI — Global Script (Home Page)
// =============================================================

// ---------------------------
// Smooth Scroll
// ---------------------------
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener("click", function (e) {
        const target = document.querySelector(this.getAttribute("href"));
        if (target) {
            e.preventDefault();
            target.scrollIntoView({ behavior: "smooth" });
        }
    });
});

// ---------------------------
// Fade Animation on Scroll
// ---------------------------
const cards = document.querySelectorAll(
    ".feature-card, .stat-card, .workflow-card, .future-card"
);

const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add("fade-up");
        }
    });
}, { threshold: 0.1 });

cards.forEach(card => observer.observe(card));

// ---------------------------
// Navbar active link highlight
// ---------------------------
const currentPath = window.location.pathname;
document.querySelectorAll(".nav-link").forEach(link => {
    if (link.getAttribute("href") === currentPath) {
        link.classList.add("active");
    }
});