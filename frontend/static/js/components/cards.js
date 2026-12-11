/**
 * Tarjetas reutilizables del sitio público.
 */

import { el } from "../core/dom.js";

const PRODUCT_PLACEHOLDER = "/static/img/product-placeholder.svg";
const CATEGORY_PLACEHOLDER = "/static/img/category-placeholder.svg";

export function productCard(product) {
    const image = el("img", {
        src: product.image_url || PRODUCT_PLACEHOLDER,
        alt: `Fotografía de ${product.name}`,
        loading: "lazy",
        width: "400",
        height: "300",
    });

    const imageWrap = el("div", { class: "product-card-image" }, [image]);
    if (!product.is_available) {
        imageWrap.appendChild(
            el("span", {
                class: "availability-badge availability-unavailable",
                text: "No disponible",
            })
        );
    }

    const body = el("div", { class: "product-card-body" }, [
        el("span", {
            class: "product-card-category",
            text: product.category?.name || "Producto",
        }),
        el("h3", { text: product.name }),
        el("p", {
            class: "product-card-description",
            text: product.short_description || product.description || "",
        }),
        el("div", { class: "product-card-footer" }, [
            el("span", { class: "product-price", text: product.price_formatted }),
            el("span", {
                class: "card-arrow",
                "aria-hidden": "true",
                text: "→",
            }),
        ]),
    ]);

    return el(
        "article",
        { class: "product-card" },
        el(
            "a",
            {
                class: "product-card-link",
                href: `/producto/${encodeURIComponent(product.slug)}`,
                "aria-label": `Ver ${product.name}`,
            },
            [imageWrap, body]
        )
    );
}

export function categoryCard(category) {
    const count = Number(category.product_count) || 0;
    const image = el("img", {
        src: category.image_url || CATEGORY_PLACEHOLDER,
        alt: `Categoría ${category.name}`,
        loading: "lazy",
        width: "480",
        height: "300",
    });

    return el(
        "article",
        { class: "category-card category-card-public" },
        el(
            "a",
            {
                class: "category-card-link",
                href: `/catalogo?categoria=${encodeURIComponent(category.slug)}`,
                "aria-label": `Ver productos de ${category.name}`,
            },
            [
                el("div", { class: "category-card-image" }, [
                    image,
                    el("span", {
                        class: "category-count",
                        text: `${count} ${count === 1 ? "producto" : "productos"}`,
                    }),
                ]),
                el("div", { class: "category-card-body" }, [
                    el("h2", { text: category.name }),
                    el("p", {
                        text:
                            category.description ||
                            "Descubre nuestra selección de esta categoría.",
                    }),
                    el("span", { class: "text-link" }, [
                        "Ver productos ",
                        el("span", { "aria-hidden": "true", text: "→" }),
                    ]),
                ]),
            ]
        )
    );
}

export function skeletonProducts(count = 8) {
    const fragment = document.createDocumentFragment();
    for (let index = 0; index < count; index += 1) {
        fragment.appendChild(
            el("article", { class: "product-card skeleton-card", "aria-hidden": "true" }, [
                el("div", { class: "skeleton skeleton-image" }),
                el("div", { class: "skeleton skeleton-line" }),
                el("div", { class: "skeleton skeleton-line short" }),
            ])
        );
    }
    return fragment;
}
