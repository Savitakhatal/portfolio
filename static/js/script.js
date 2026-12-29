const sections = document.querySelectorAll("main section[id]");
const navLinks = document.querySelectorAll(".navbar .nav-link[href^='#']");
const navbar = document.querySelector(".navbar");
const topButton = document.getElementById("topBtn");
const navigation = document.getElementById("navbarNav");

function updatePageState() {
    let activeSection = "home";

    sections.forEach(section => {
        if (section.getBoundingClientRect().top <= 150) {
            activeSection = section.id;
        }
    });

    navLinks.forEach(link => {
        const isActive = link.getAttribute("href") === `#${activeSection}`;
        link.classList.toggle("active", isActive);
        if (isActive) {
            link.setAttribute("aria-current", "location");
        } else {
            link.removeAttribute("aria-current");
        }
    });

    navbar.classList.toggle("scrolled", window.scrollY > 20);
    topButton.classList.toggle("visible", window.scrollY > 400);
}

window.addEventListener("scroll", updatePageState, { passive: true });
window.addEventListener("resize", updatePageState);
updatePageState();

topButton.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: "smooth" });
});

navLinks.forEach(link => {
    link.addEventListener("click", () => {
        if (navigation.classList.contains("show")) {
            bootstrap.Collapse.getOrCreateInstance(navigation).hide();
        }
    });
});

const revealElements = document.querySelectorAll(
    ".skill-card, .project-card, .certificate-card, .info-card, .fact-card, .stats-row > div"
);

if ("IntersectionObserver" in window) {
    const revealObserver = new IntersectionObserver(entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add("show");
                revealObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.12 });

    revealElements.forEach(element => {
        element.classList.add("reveal");
        revealObserver.observe(element);
    });
} else {
    revealElements.forEach(element => element.classList.add("show"));
}

const contactNotice = document.querySelector(".contact-notice");
if (contactNotice) {
    contactNotice.scrollIntoView({ behavior: "smooth", block: "center" });
}