/**
 * Página de inicio: categorías destacadas y productos recientes.
 */

import { apiFetch } from "../core/api.js";
import { el, clear } from "../core/dom.js";
import { categoryCard, productCard, skeletonProducts } from "../components/cards.js";
import { showToast } from "../core/toast.js";

const categoriesHost = document.getElementById("home-categories");
const productsHost = document.getElementById("home-products");

function emptyBlock(title, message, { catalogLink = false } = {}) {
    return el("div", { class: "empty-state" }, [
        el("img", { src: "/static/img/empty-products.svg", alt: "", "aria-hidden": "true" }),
        el("h2", { text: title }),
        el("p", { text: message }),
        catalogLink
            ? el("a", { class: "btn btn-secondary", href: "/catalogo", text: "Ver el catálogo" })
            : null,
    ]);
}

async function loadHome() {
    if (productsHost) {
        clear(productsHost);
        productsHost.appendChild(skeletonProducts(4));
    }
    try {
        const data = await apiFetch("/api/public/home");
        if (categoriesHost) {
            clear(categoriesHost);
            const categories = (data.categories || []).slice(0, 6);
            if (categories.length === 0) {
                categoriesHost.appendChild(
                    el("div", { class: "notice-box", text: "Muy pronto publicaremos nuestras categorías." })
                );
            } else {
                categories.forEach((category) => categoriesHost.appendChild(categoryCard(category)));
            }
        }
        if (productsHost) {
            clear(productsHost);
            const products = data.featured_products || [];
            if (products.length === 0) {
                productsHost.appendChild(
                    emptyBlock(
                        "El horno está encendido",
                        "Estamos preparando los primeros productos. Vuelve pronto para descubrirlos.",
                        { catalogLink: true }
                    )
                );
            } else {
                products.forEach((product) => productsHost.appendChild(productCard(product)));
            }
        }
    } catch (error) {
        if (productsHost) {
            clear(productsHost);
            productsHost.appendChild(
                el("div", { class: "notice-box" }, [
                    "No fue posible cargar los productos. ",
                    el("button", {
                        class: "text-button",
                        type: "button",
                        text: "Reintentar",
                        onclick: () => loadHome(),
                    }),
                ])
            );
        }
        if (categoriesHost) {
            clear(categoriesHost);
        }
        showToast(error.message || "No fue posible cargar la página.", "error");
    }
}

loadHome();
