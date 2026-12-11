/**
 * Catálogo público: búsqueda, filtro por categoría y paginación.
 * Todo se resuelve mediante la API y se refleja en la URL.
 */

import { apiFetch } from "../core/api.js";
import { clear, el, qs } from "../core/dom.js";
import { productCard, skeletonProducts } from "../components/cards.js";
import { showToast } from "../core/toast.js";

const PAGE_SIZE = 12;

const state = {
    page: 1,
    search: "",
    category: "",
    total: 0,
    totalPages: 1,
    loading: false,
    controller: null,
};

const grid = document.getElementById("catalog-grid");
const results = document.getElementById("catalog-results");
const empty = document.getElementById("catalog-empty");
const emptyTitle = document.getElementById("catalog-empty-title");
const emptyMessage = document.getElementById("catalog-empty-message");
const emptyReset = document.getElementById("catalog-empty-reset");
const pagination = document.getElementById("catalog-pagination");
const pagePrev = document.getElementById("page-prev");
const pageNext = document.getElementById("page-next");
const pageStatus = document.getElementById("page-status");
const clearButton = document.getElementById("clear-filters");
const searchForm = document.getElementById("catalog-search-form");
const searchInput = document.getElementById("catalog-search");
const chips = Array.from(document.querySelectorAll(".category-chips .chip"));

function readUrl() {
    const params = new URLSearchParams(window.location.search);
    const page = Number.parseInt(params.get("pagina") || "1", 10);
    state.page = Number.isFinite(page) && page > 0 ? page : 1;
    state.search = (params.get("buscar") || "").trim();
    state.category = (params.get("categoria") || "").trim();
}

function writeUrl({ replace = true } = {}) {
    const params = new URLSearchParams();
    if (state.search) {
        params.set("buscar", state.search);
    }
    if (state.category) {
        params.set("categoria", state.category);
    }
    if (state.page > 1) {
        params.set("pagina", String(state.page));
    }
    const query = params.toString();
    const url = query ? `?${query}` : window.location.pathname;
    const method = replace ? "replaceState" : "pushState";
    window.history[method]({}, "", url);
}

function filterActive() {
    return Boolean(state.search || state.category);
}

function syncControls() {
    if (searchInput) {
        searchInput.value = state.search;
    }
    chips.forEach((chip) => {
        const value = chip.dataset.category || "";
        const active = value === state.category;
        chip.classList.toggle("is-active", active);
        chip.setAttribute("aria-current", active ? "true" : "false");
    });
    if (clearButton) {
        clearButton.hidden = !filterActive();
    }
}

function renderEmpty() {
    const hasFilters = filterActive();
    emptyTitle.textContent = hasFilters ? "No encontramos productos" : "Aún no hay productos";
    emptyMessage.textContent = hasFilters
        ? "Prueba con otras palabras o cambia de categoría. También puedes limpiar los filtros."
        : "Estamos preparando nuevas delicias. Vuelve pronto para descubrirlas.";
    emptyReset.hidden = !hasFilters;
    emptyReset.textContent = "Ver todos los productos";
    empty.hidden = false;
    pagination.hidden = true;
}

function renderItems(items) {
    clear(grid);
    items.forEach((product) => grid.appendChild(productCard(product)));
    empty.hidden = true;
}

function renderPagination(data) {
    const totalPages = Math.max(1, Number(data.total_pages) || 1);
    if (data.total === 0) {
        pagination.hidden = true;
        return;
    }
    pagination.hidden = false;
    pageStatus.textContent = `Página ${data.page} de ${totalPages}`;
    pagePrev.disabled = !data.has_prev;
    pageNext.disabled = !data.has_next;
}

function renderResultsCount(data) {
    if (data.total === 0) {
        results.textContent = filterActive()
            ? "Sin resultados para tu búsqueda."
            : "Todavía no hay productos publicados.";
        return;
    }
    const noun = data.total === 1 ? "producto" : "productos";
    const suffix = filterActive() ? " con los filtros aplicados" : "";
    results.textContent = `${data.total} ${noun}${suffix}`;
}

async function loadProducts({ scroll = false, pushUrl = false } = {}) {
    if (state.controller) {
        state.controller.abort();
    }
    state.controller = new AbortController();
    state.loading = true;

    if (scroll) {
        grid.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    clear(grid);
    grid.appendChild(skeletonProducts(6));
    empty.hidden = true;
    pagination.hidden = true;
    results.textContent = "Cargando productos…";

    const params = new URLSearchParams({
        page: String(state.page),
        page_size: String(PAGE_SIZE),
    });
    if (state.search) {
        params.set("search", state.search);
    }
    if (state.category) {
        params.set("category", state.category);
    }

    try {
        const data = await apiFetch(`/api/public/products?${params.toString()}`, {
            headers: { Accept: "application/json" },
            signal: state.controller.signal,
        });
        state.total = Number(data.total) || 0;
        state.totalPages = Math.max(1, Number(data.total_pages) || 1);
        if (state.page > state.totalPages) {
            state.page = state.totalPages;
            return loadProducts({ scroll, pushUrl });
        }

        if (!data.items || data.items.length === 0) {
            clear(grid);
            renderEmpty();
        } else {
            renderItems(data.items);
        }
        renderResultsCount(data);
        renderPagination(data);
        writeUrl({ replace: !pushUrl });
    } catch (error) {
        if (error.name === "AbortError") {
            return;
        }
        clear(grid);
        results.textContent = "No fue posible cargar el catálogo.";
        emptyTitle.textContent = "Algo salió mal";
        emptyMessage.textContent = "No pudimos conectar con la tienda. Inténtalo de nuevo.";
        emptyReset.hidden = true;
        empty.hidden = false;
        showToast(error.message || "No fue posible cargar el catálogo.", "error");
    } finally {
        state.loading = false;
    }
}

function selectCategory(slug) {
    if (slug === state.category) {
        return;
    }
    state.category = slug;
    state.page = 1;
    syncControls();
    loadProducts({ scroll: true, pushUrl: true });
}

chips.forEach((chip) => {
    chip.addEventListener("click", (event) => {
        event.preventDefault();
        selectCategory(chip.dataset.category || "");
    });
});

if (searchForm) {
    searchForm.addEventListener("submit", (event) => {
        event.preventDefault();
        state.search = (searchInput.value || "").trim();
        state.page = 1;
        syncControls();
        loadProducts({ scroll: true, pushUrl: true });
    });
}

let searchTimer = null;
if (searchInput) {
    searchInput.addEventListener("input", () => {
        window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(() => {
            const value = searchInput.value.trim();
            if (value === state.search) {
                return;
            }
            state.search = value;
            state.page = 1;
            syncControls();
            loadProducts({ pushUrl: true });
        }, 450);
    });
}

if (clearButton) {
    clearButton.addEventListener("click", () => {
        state.search = "";
        state.category = "";
        state.page = 1;
        syncControls();
        loadProducts({ scroll: true, pushUrl: true });
    });
}

if (emptyReset) {
    emptyReset.addEventListener("click", () => {
        state.search = "";
        state.category = "";
        state.page = 1;
        syncControls();
        loadProducts({ scroll: true, pushUrl: true });
    });
}

if (pagePrev) {
    pagePrev.addEventListener("click", () => {
        if (state.page <= 1) {
            return;
        }
        state.page -= 1;
        writeUrl({ replace: false });
        loadProducts({ scroll: true });
    });
}

if (pageNext) {
    pageNext.addEventListener("click", () => {
        if (state.page >= state.totalPages) {
            return;
        }
        state.page += 1;
        writeUrl({ replace: false });
        loadProducts({ scroll: true });
    });
}

window.addEventListener("popstate", () => {
    readUrl();
    syncControls();
    loadProducts();
});

readUrl();
syncControls();
loadProducts();
