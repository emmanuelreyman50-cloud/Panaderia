/**
 * Navegación y comportamiento general del sitio público.
 */

export function initNavigation() {
    const toggle = document.querySelector("[data-nav-toggle]");
    const nav = document.querySelector("[data-main-nav]");
    if (!toggle || !nav) {
        return;
    }

    const close = () => {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
    };

    toggle.addEventListener("click", () => {
        const open = nav.classList.toggle("is-open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    nav.addEventListener("click", (event) => {
        if (event.target.closest("a")) {
            close();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            close();
        }
    });

    window.addEventListener("resize", () => {
        if (window.innerWidth > 860) {
            close();
        }
    });
}

/** Marca la página actual si el servidor no lo hizo. */
export function initActiveLink() {
    const path = window.location.pathname;
    const map = {
        "/": "inicio",
        "/catalogo": "catalogo",
        "/categorias": "categorias",
        "/contacto": "contacto",
    };
    const current = map[path] || (path.startsWith("/producto/") ? "catalogo" : "");
    if (!current) {
        return;
    }
    document.querySelectorAll(".nav-link").forEach((link) => {
        link.classList.toggle(
            "is-active",
            link.getAttribute("href") === (current === "inicio" ? "/" : `/${current}`)
        );
    });
}

initNavigation();
initActiveLink();
