/**
 * Panel administrativo: dashboard, CRUD, mensajes, configuración y respaldos.
 */

import { apiFetch } from "../core/api.js";
import { formatBytes, formatDate } from "../core/format.js";
import {
    clear,
    el,
    qs,
    qsa,
    setFieldError,
    clearFieldErrors,
    showFormStatus,
    setButtonLoading,
} from "../core/dom.js";
import { showToast } from "../core/toast.js";

const PRODUCT_PLACEHOLDER = "/static/img/product-placeholder.svg";
const CATEGORY_PLACEHOLDER = "/static/img/category-placeholder.svg";

const SECTIONS = {
    dashboard: { title: "Dashboard", breadcrumb: "Dashboard" },
    products: { title: "Productos", breadcrumb: "Productos" },
    categories: { title: "Categorías", breadcrumb: "Categorías" },
    messages: { title: "Mensajes", breadcrumb: "Mensajes" },
    settings: { title: "Información de la tienda", breadcrumb: "Información" },
    backups: { title: "Copias de seguridad", breadcrumb: "Respaldos" },
};

const state = {
    section: "dashboard",
    categories: [],
    products: { page: 1, search: "", status: "", categoryId: "", totalPages: 1 },
    messages: { page: 1, totalPages: 1, total: 0 },
    editingProduct: null,
    editingCategory: null,
    removeProductImage: false,
    removeCategoryImage: false,
};

const pageTitle = qs("#admin-page-title");
const breadcrumb = qs("#breadcrumb-current");

/* ------------------------------------------------------------------------- */
/* Utilidades generales                                                      */
/* ------------------------------------------------------------------------- */

function handleError(error, fallback = "No fue posible completar la solicitud.") {
    if (error && error.redirectToLogin) {
        window.location.assign("/admin/iniciar-sesion");
        return;
    }
    showToast(error?.message || fallback, "error");
}

function openDialog(dialog) {
    if (!dialog) {
        return;
    }
    if (typeof dialog.showModal === "function") {
        if (!dialog.open) {
            dialog.showModal();
        }
    } else {
        dialog.setAttribute("open", "");
    }
    document.body.classList.add("modal-open");
}

function closeDialog(dialog) {
    if (!dialog) {
        return;
    }
    if (typeof dialog.close === "function" && dialog.open) {
        dialog.close();
    } else {
        dialog.removeAttribute("open");
    }
    if (!document.querySelector("dialog[open]")) {
        document.body.classList.remove("modal-open");
    }
}

function openModalError(form, field, message) {
    setFieldError(form, field, message);
}

function itemImage(src, fallback = PRODUCT_PLACEHOLDER) {
    return el("img", {
        src: src || fallback,
        alt: "",
        loading: "lazy",
        width: "80",
        height: "80",
    });
}

/* ------------------------------------------------------------------------- */
/* Navegación                                                                */
/* ------------------------------------------------------------------------- */

function activateSection(name, { updateHash = true } = {}) {
    const key = SECTIONS[name] ? name : "dashboard";
    state.section = key;

    qsa(".sidebar-link[data-section]").forEach((button) => {
        button.classList.toggle("is-active", button.dataset.section === key);
    });
    qsa("[data-section-panel]").forEach((panel) => {
        panel.classList.toggle("is-active", panel.dataset.sectionPanel === key);
    });

    const meta = SECTIONS[key];
    if (pageTitle) {
        pageTitle.textContent = meta.title;
    }
    if (breadcrumb) {
        breadcrumb.textContent = meta.breadcrumb;
    }
    document.title = `${meta.title} | Panel administrativo`;

    if (updateHash && window.location.hash !== `#${key}`) {
        window.history.replaceState(null, "", `#${key}`);
    }
    closeSidebar();

    if (key === "dashboard") {
        loadDashboard();
    } else if (key === "products") {
        loadProductSection();
    } else if (key === "categories") {
        loadCategories({ render: true });
    } else if (key === "messages") {
        state.messages.page = 1;
        loadMessages(1);
    } else if (key === "settings") {
        loadSettings();
    } else if (key === "backups") {
        loadBackups();
    }
}

function sectionFromHash() {
    const hash = window.location.hash.replace("#", "");
    return SECTIONS[hash] ? hash : "dashboard";
}

/* ------------------------------------------------------------------------- */
/* Barra lateral móvil y sesión                                              */
/* ------------------------------------------------------------------------- */

const sidebar = qs("#admin-sidebar");
const overlay = qs("#sidebar-overlay");

function openSidebar() {
    sidebar?.classList.add("is-open");
    if (overlay) {
        overlay.hidden = false;
    }
}

function closeSidebar() {
    sidebar?.classList.remove("is-open");
    if (overlay) {
        overlay.hidden = true;
    }
}

qs("#sidebar-open")?.addEventListener("click", openSidebar);
qs("#sidebar-close")?.addEventListener("click", closeSidebar);
overlay?.addEventListener("click", closeSidebar);

qsa(".sidebar-link[data-section]").forEach((button) => {
    button.addEventListener("click", () => activateSection(button.dataset.section));
});

qsa("[data-goto-section]").forEach((button) => {
    button.addEventListener("click", () => activateSection(button.dataset.gotoSection));
});

qs("#logout-button")?.addEventListener("click", async () => {
    try {
        await apiFetch("/api/admin/logout", { method: "POST", csrf: true });
    } catch (error) {
        if (!error.redirectToLogin) {
            handleError(error, "No fue posible cerrar la sesión.");
        }
    } finally {
        window.location.assign("/admin/iniciar-sesion");
    }
});

/* ------------------------------------------------------------------------- */
/* Dashboard                                                                 */
/* ------------------------------------------------------------------------- */

function setStat(id, value) {
    const node = qs(`#${id}`);
    if (node) {
        node.textContent = String(value ?? "—");
    }
}

function renderCategoryChart(items) {
    const host = qs("#dashboard-category-chart");
    if (!host) {
        return;
    }
    clear(host);
    if (!items || items.length === 0) {
        host.appendChild(el("p", { class: "compact-empty", text: "Aún no hay categorías." }));
        return;
    }
    const max = Math.max(...items.map((item) => Number(item.count) || 0), 1);
    items.slice(0, 8).forEach((item) => {
        const count = Number(item.count) || 0;
        host.appendChild(
            el("div", { class: "chart-row" }, [
                el("span", { class: "chart-row-label", text: item.name }),
                el("span", { class: "chart-bar-track" }, [
                    el("span", {
                        class: "chart-bar-fill",
                        style: { width: `${Math.max(2, (count / max) * 100)}%` },
                    }),
                ]),
                el("span", { class: "chart-row-value", text: String(count) }),
            ])
        );
    });
}

function renderMessageChart(items) {
    const host = qs("#dashboard-message-chart");
    if (!host) {
        return;
    }
    clear(host);
    const list = items || [];
    const max = Math.max(...list.map((item) => Number(item.count) || 0), 1);
    list.forEach((item) => {
        const count = Number(item.count) || 0;
        const date = new Date(`${item.date}T12:00:00Z`);
        const label = new Intl.DateTimeFormat("es-CO", { weekday: "short" }).format(date);
        host.appendChild(
            el("div", { class: "mini-bar-item" }, [
                el("span", { class: "mini-bar-value", text: String(count) }),
                el("span", {
                    class: "mini-bar",
                    style: { height: `${Math.max(4, (count / max) * 128)}px` },
                }),
                el("span", { class: "mini-bar-label", text: label }),
            ])
        );
    });
}

function compactProduct(item) {
    return el("div", { class: "compact-item" }, [
        itemImage(item.image_url),
        el("span", { class: "compact-item-body" }, [
            el("strong", { text: item.name }),
            el("span", { text: item.category?.name || "Sin categoría" }),
        ]),
        el("span", { class: "compact-item-meta", text: item.price_formatted }),
    ]);
}

function compactMessage(item) {
    return el("div", { class: "compact-item" }, [
        el("span", { class: "compact-item-body" }, [
            el("strong", { text: item.name }),
            el("span", { text: item.message.slice(0, 80) }),
        ]),
        el("span", { class: "compact-item-meta", text: formatDate(item.created_at) }),
    ]);
}

async function loadDashboard() {
    try {
        const data = await apiFetch("/api/admin/dashboard");
        const stats = data.stats || {};
        setStat("stat-products", stats.total_products);
        setStat("stat-active-products", stats.active_products);
        setStat("stat-inactive-products", stats.inactive_products);
        setStat("stat-categories", stats.total_categories);
        setStat("stat-messages", stats.total_messages);

        const productsNote = qs("#stat-products-note");
        if (productsNote) {
            productsNote.textContent = `${stats.total_categories || 0} categorías en total`;
        }
        const categoriesNote = qs("#stat-categories-note");
        if (categoriesNote) {
            categoriesNote.textContent = `${stats.active_categories || 0} activas · ${stats.inactive_categories || 0} inactivas`;
        }
        const messagesNote = qs("#stat-messages-note");
        if (messagesNote) {
            messagesNote.textContent = `${stats.messages_this_week || 0} en los últimos 7 días`;
        }

        const badge = qs("#messages-nav-count");
        if (badge) {
            badge.textContent = String(stats.total_messages || 0);
            badge.hidden = !(stats.total_messages > 0);
        }

        renderCategoryChart(data.category_distribution);
        renderMessageChart(data.message_activity);

        const productsHost = qs("#dashboard-recent-products");
        if (productsHost) {
            clear(productsHost);
            if (!data.recent_products || data.recent_products.length === 0) {
                productsHost.appendChild(
                    el("p", { class: "compact-empty", text: "Aún no hay productos registrados." })
                );
            } else {
                data.recent_products.forEach((item) =>
                    productsHost.appendChild(compactProduct(item))
                );
            }
        }

        const messagesHost = qs("#dashboard-recent-messages");
        if (messagesHost) {
            clear(messagesHost);
            if (!data.recent_messages || data.recent_messages.length === 0) {
                messagesHost.appendChild(
                    el("p", { class: "compact-empty", text: "No hay mensajes por ahora." })
                );
            } else {
                data.recent_messages.forEach((item) =>
                    messagesHost.appendChild(compactMessage(item))
                );
            }
        }
    } catch (error) {
        handleError(error, "No fue posible cargar el dashboard.");
    }
}

/* ------------------------------------------------------------------------- */
/* Categorías: datos compartidos                                             */
/* ------------------------------------------------------------------------- */

async function loadCategories({ render = false } = {}) {
    try {
        state.categories = await apiFetch("/api/admin/categories");
        refreshCategoryFilters();
        if (render) {
            renderCategoryCards();
        }
        return state.categories;
    } catch (error) {
        handleError(error, "No fue posible cargar las categorías.");
        return [];
    }
}

function refreshCategoryFilters() {
    const select = qs("#product-category-filter");
    if (!select) {
        return;
    }
    const current = select.value;
    clear(select);
    select.appendChild(el("option", { value: "", text: "Todas las categorías" }));
    state.categories.forEach((category) => {
        select.appendChild(el("option", { value: String(category.id), text: category.name }));
    });
    select.value = current;
}

function fillProductCategorySelect(selectedId = "") {
    const select = qs("#product-category");
    if (!select) {
        return;
    }
    clear(select);
    select.appendChild(el("option", { value: "", text: "Selecciona una categoría" }));
    state.categories.forEach((category) => {
        select.appendChild(el("option", { value: String(category.id), text: category.name }));
    });
    select.value = selectedId ? String(selectedId) : "";
}

/* ------------------------------------------------------------------------- */
/* Productos                                                                 */
/* ------------------------------------------------------------------------- */

async function loadProductSection() {
    if (state.categories.length === 0) {
        await loadCategories();
    }
    refreshCategoryFilters();
    await loadProducts();
}

function productQuery() {
    const params = new URLSearchParams({
        page: String(state.products.page),
        page_size: "15",
    });
    if (state.products.search) {
        params.set("search", state.products.search);
    }
    if (state.products.status) {
        params.set("status", state.products.status);
    }
    if (state.products.categoryId) {
        params.set("category_id", state.products.categoryId);
    }
    return params.toString();
}

function productRow(product) {
    const actions = el("div", { class: "table-actions" }, [
        el("button", {
            class: "table-action",
            type: "button",
            title: product.is_active ? "Desactivar" : "Activar",
            "aria-label": product.is_active ? "Desactivar producto" : "Activar producto",
            dataset: { action: "toggle", id: String(product.id) },
            text: product.is_active ? "◐" : "◑",
        }),
        el("button", {
            class: "table-action",
            type: "button",
            title: "Editar",
            "aria-label": `Editar ${product.name}`,
            dataset: { action: "edit", id: String(product.id) },
            text: "✎",
        }),
        el("button", {
            class: "table-action is-danger",
            type: "button",
            title: "Eliminar",
            "aria-label": `Eliminar ${product.name}`,
            dataset: { action: "delete", id: String(product.id) },
            text: "🗑",
        }),
    ]);

    return el("tr", {}, [
        el("td", {}, [
            el("div", { class: "table-product" }, [
                itemImage(product.image_url),
                el("span", { class: "table-product-body" }, [
                    el("strong", { text: product.name }),
                    el("span", { text: product.short_description || product.description || "" }),
                ]),
            ]),
        ]),
        el("td", { text: product.category?.name || "Sin categoría" }),
        el("td", { class: "table-price", text: product.price_formatted }),
        el("td", {}, [
            el("span", {
                class: `status-pill ${product.is_active ? "status-active" : "status-inactive"}`,
                text: product.is_active ? "Activo" : "Inactivo",
            }),
        ]),
        el("td", {}, actions),
    ]);
}

async function loadProducts() {
    const tbody = qs("#products-tbody");
    const empty = qs("#products-empty");
    if (!tbody) {
        return;
    }
    try {
        const data = await apiFetch(`/api/admin/products?${productQuery()}`);
        state.products.totalPages = Math.max(1, Number(data.total_pages) || 1);
        tbody.replaceChildren();
        if (!data.items || data.items.length === 0) {
            if (empty) {
                empty.hidden = false;
                const paragraph = empty.querySelector("p");
                if (paragraph) {
                    paragraph.textContent =
                        state.products.search ||
                        state.products.status ||
                        state.products.categoryId
                            ? "No hay productos que coincidan con los filtros."
                            : "Aún no hay productos. Crea el primero para comenzar.";
                }
            }
        } else {
            if (empty) {
                empty.hidden = true;
            }
            data.items.forEach((product) => tbody.appendChild(productRow(product)));
        }

        const count = qs("#products-count");
        if (count) {
            count.textContent = `${data.total} ${data.total === 1 ? "producto" : "productos"}`;
        }
        const pagination = qs("#products-pagination");
        if (pagination) {
            pagination.hidden = data.total === 0;
        }
        const status = qs("#products-page-status");
        if (status) {
            status.textContent = `${data.page} / ${Math.max(1, data.total_pages)}`;
        }
        const prev = qs("#products-prev");
        const next = qs("#products-next");
        if (prev) {
            prev.disabled = !data.has_prev;
        }
        if (next) {
            next.disabled = !data.has_next;
        }
    } catch (error) {
        handleError(error, "No fue posible cargar los productos.");
    }
}

function resetProductForm() {
    const form = qs("#product-form");
    if (!form) {
        return;
    }
    form.reset();
    clearFieldErrors(form);
    showFormStatus(qs("#product-form-status"), "");
    qs("#product-id").value = "";
    qs("#product-image-preview").src = PRODUCT_PLACEHOLDER;
    qs("#product-remove-image").hidden = true;
    qs("#product-active").checked = true;
    state.editingProduct = null;
    state.removeProductImage = false;
    const title = qs("#product-modal-title");
    if (title) {
        title.textContent = "Nuevo producto";
    }
    fillProductCategorySelect();
}

function openProductDialog(product = null) {
    resetProductForm();
    fillProductCategorySelect(product?.category?.id || "");
    if (product) {
        state.editingProduct = product;
        qs("#product-modal-title").textContent = "Editar producto";
        qs("#product-id").value = String(product.id);
        qs("#product-name").value = product.name || "";
        qs("#product-price").value = String(product.price_cop ?? "");
        qs("#product-category").value = String(product.category?.id || "");
        qs("#product-active").checked = Boolean(product.is_active);
        qs("#product-description").value = product.description || "";
        qs("#product-image-preview").src = product.image_url || PRODUCT_PLACEHOLDER;
        qs("#product-remove-image").hidden = !product.image_url;
    }
    openDialog(qs("#product-dialog"));
    qs("#product-name")?.focus();
}

async function submitProduct(event) {
    event.preventDefault();
    const form = qs("#product-form");
    const status = qs("#product-form-status");
    const submit = qs("#product-submit");
    clearFieldErrors(form);
    showFormStatus(status, "");

    const name = qs("#product-name").value.trim();
    const description = qs("#product-description").value.trim();
    const priceValue = qs("#product-price").value.trim();
    const categoryId = qs("#product-category").value;
    const active = qs("#product-active").checked;
    const file = qs("#product-image").files?.[0] || null;
    let valid = true;

    if (name.length < 2) {
        openModalError(form, "name", "El nombre debe tener al menos 2 caracteres.");
        valid = false;
    }
    if (description.length < 10) {
        openModalError(form, "description", "La descripción debe tener al menos 10 caracteres.");
        valid = false;
    }
    const price = Number.parseInt(priceValue, 10);
    if (!Number.isFinite(price) || price < 0) {
        openModalError(form, "price", "Ingresa un precio válido en pesos.");
        valid = false;
    }
    if (!categoryId) {
        openModalError(form, "category_id", "Selecciona una categoría.");
        valid = false;
    }
    if (file && file.size > 5 * 1024 * 1024) {
        openModalError(form, "image", "La imagen supera los 5 MB permitidos.");
        showToast("La imagen supera los 5 MB permitidos.", "warning");
        valid = false;
    }
    if (!valid) {
        return;
    }

    const formData = new FormData();
    formData.append("name", name);
    formData.append("description", description);
    formData.append("price", String(price));
    formData.append("category_id", String(categoryId));
    formData.append("is_active", active ? "true" : "false");
    if (file) {
        formData.append("image", file);
    }
    const editing = state.editingProduct;
    if (editing) {
        formData.append("remove_image", state.removeProductImage ? "true" : "false");
    }

    setButtonLoading(submit, true);
    try {
        if (editing) {
            await apiFetch(`/api/admin/products/${editing.id}`, {
                method: "PUT",
                body: formData,
                csrf: true,
            });
            showToast("Producto actualizado correctamente.", "success");
        } else {
            await apiFetch("/api/admin/products", {
                method: "POST",
                body: formData,
                csrf: true,
            });
            showToast("Producto creado correctamente.", "success");
        }
        closeDialog(qs("#product-dialog"));
        await loadProducts();
        await loadCategories();
    } catch (error) {
        Object.entries(error.details || {}).forEach(([field, message]) => {
            openModalError(form, field, message);
        });
        showFormStatus(status, error.message || "No fue posible guardar el producto.", "error");
        showToast(error.message || "No fue posible guardar el producto.", "error");
    } finally {
        setButtonLoading(submit, false, "Guardar producto");
    }
}

qs("#add-product")?.addEventListener("click", () => openProductDialog());
qs("#product-form")?.addEventListener("submit", submitProduct);

qs("#product-image")?.addEventListener("change", (event) => {
    const file = event.target.files?.[0];
    const preview = qs("#product-image-preview");
    if (!file || !preview) {
        return;
    }
    if (file.size > 5 * 1024 * 1024) {
        showToast("La imagen supera los 5 MB permitidos.", "warning");
        event.target.value = "";
        return;
    }
    preview.src = URL.createObjectURL(file);
    state.removeProductImage = false;
    qs("#product-remove-image").hidden = true;
});

qs("#product-remove-image")?.addEventListener("click", () => {
    state.removeProductImage = true;
    qs("#product-image").value = "";
    qs("#product-image-preview").src = PRODUCT_PLACEHOLDER;
    qs("#product-remove-image").hidden = true;
});

qs("#products-tbody")?.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) {
        return;
    }
    const id = Number(button.dataset.id);
    const row = button.closest("tr");
    const name = row?.querySelector(".table-product-body strong")?.textContent || "este producto";

    if (button.dataset.action === "edit") {
        const product = await findAdminProduct(id);
        if (product) {
            openProductDialog(product);
        }
        return;
    }

    if (button.dataset.action === "toggle") {
        const makingActive = button.textContent === "◑";
        try {
            await apiFetch(`/api/admin/products/${id}/status`, {
                method: "PATCH",
                body: { is_active: makingActive },
                csrf: true,
            });
            showToast(
                makingActive ? "Producto activado." : "Producto marcado como no disponible.",
                "success"
            );
            await loadProducts();
        } catch (error) {
            handleError(error, "No fue posible cambiar el estado del producto.");
        }
        return;
    }

    if (button.dataset.action === "delete") {
        const confirmed = await askConfirm({
            title: "Eliminar producto",
            message: `¿Eliminar «${name}» permanentemente? Esta acción no se puede deshacer y también eliminará su imagen si no está en uso.`,
            confirmLabel: "Eliminar producto",
        });
        if (!confirmed) {
            return;
        }
        try {
            await apiFetch(`/api/admin/products/${id}`, {
                method: "DELETE",
                csrf: true,
            });
            showToast("Producto eliminado permanentemente.", "success");
            await loadProducts();
            await loadCategories();
        } catch (error) {
            handleError(error, "No fue posible eliminar el producto.");
        }
    }
});

async function findAdminProduct(id) {
    try {
        return await apiFetch(`/api/admin/products/${id}`);
    } catch (error) {
        handleError(error, "No fue posible cargar el producto.");
        return null;
    }
}

let productSearchTimer = null;
qs("#product-search")?.addEventListener("input", (event) => {
    window.clearTimeout(productSearchTimer);
    productSearchTimer = window.setTimeout(() => {
        state.products.search = event.target.value.trim();
        state.products.page = 1;
        loadProducts();
    }, 350);
});

qs("#product-status-filter")?.addEventListener("change", (event) => {
    state.products.status = event.target.value;
    state.products.page = 1;
    loadProducts();
});

qs("#product-category-filter")?.addEventListener("change", (event) => {
    state.products.categoryId = event.target.value;
    state.products.page = 1;
    loadProducts();
});

qs("#clear-product-filters")?.addEventListener("click", () => {
    state.products = { page: 1, search: "", status: "", categoryId: "", totalPages: 1 };
    const search = qs("#product-search");
    const status = qs("#product-status-filter");
    const category = qs("#product-category-filter");
    if (search) {
        search.value = "";
    }
    if (status) {
        status.value = "";
    }
    if (category) {
        category.value = "";
    }
    loadProducts();
});

qs("#products-prev")?.addEventListener("click", () => {
    if (state.products.page > 1) {
        state.products.page -= 1;
        loadProducts();
    }
});

qs("#products-next")?.addEventListener("click", () => {
    if (state.products.page < state.products.totalPages) {
        state.products.page += 1;
        loadProducts();
    }
});

/* ------------------------------------------------------------------------- */
/* Categorías                                                                */
/* ------------------------------------------------------------------------- */

function categoryCard(category) {
    const count = Number(category.product_count) || 0;
    return el("article", { class: "admin-category-card" }, [
        el("div", { class: "admin-category-image" }, [
            itemImage(category.image_url, CATEGORY_PLACEHOLDER),
            el("span", {
                class: `status-pill ${category.is_active ? "status-active" : "status-inactive"}`,
                text: category.is_active ? "Activa" : "Inactiva",
            }),
        ]),
        el("div", { class: "admin-category-body" }, [
            el("div", { class: "admin-category-top" }, [
                el("h3", { text: category.name }),
                el("span", {
                    class: "admin-category-count",
                    text: `${count} ${count === 1 ? "producto" : "productos"}`,
                }),
            ]),
            el("p", { text: category.description || "Sin descripción." }),
            el("div", { class: "admin-card-actions" }, [
                el("button", {
                    class: "btn btn-ghost",
                    type: "button",
                    dataset: { action: "edit", id: String(category.id) },
                    text: "Editar",
                }),
                el("button", {
                    class: "btn btn-ghost",
                    type: "button",
                    dataset: { action: "toggle", id: String(category.id) },
                    text: category.is_active ? "Desactivar" : "Activar",
                }),
                el("button", {
                    class: "btn btn-danger-ghost",
                    type: "button",
                    dataset: { action: "delete", id: String(category.id) },
                    text: "Eliminar",
                }),
            ]),
        ]),
    ]);
}

function renderCategoryCards() {
    const host = qs("#categories-grid");
    const empty = qs("#categories-empty");
    if (!host) {
        return;
    }
    clear(host);
    if (state.categories.length === 0) {
        if (empty) {
            empty.hidden = false;
        }
        return;
    }
    if (empty) {
        empty.hidden = true;
    }
    state.categories.forEach((category) => host.appendChild(categoryCard(category)));
}

function resetCategoryForm() {
    const form = qs("#category-form");
    if (!form) {
        return;
    }
    form.reset();
    clearFieldErrors(form);
    showFormStatus(qs("#category-form-status"), "");
    qs("#category-id").value = "";
    qs("#category-image-preview").src = CATEGORY_PLACEHOLDER;
    qs("#category-remove-image").hidden = true;
    qs("#category-active").checked = true;
    state.editingCategory = null;
    state.removeCategoryImage = false;
    const title = qs("#category-modal-title");
    if (title) {
        title.textContent = "Nueva categoría";
    }
}

function openCategoryDialog(category = null) {
    resetCategoryForm();
    if (category) {
        state.editingCategory = category;
        qs("#category-modal-title").textContent = "Editar categoría";
        qs("#category-id").value = String(category.id);
        qs("#category-name").value = category.name || "";
        qs("#category-description").value = category.description || "";
        qs("#category-active").checked = Boolean(category.is_active);
        qs("#category-image-preview").src = category.image_url || CATEGORY_PLACEHOLDER;
        qs("#category-remove-image").hidden = !category.image_url;
    }
    openDialog(qs("#category-dialog"));
    qs("#category-name")?.focus();
}

async function submitCategory(event) {
    event.preventDefault();
    const form = qs("#category-form");
    const status = qs("#category-form-status");
    const submit = qs("#category-submit");
    clearFieldErrors(form);
    showFormStatus(status, "");

    const name = qs("#category-name").value.trim();
    const description = qs("#category-description").value.trim();
    const active = qs("#category-active").checked;
    const file = qs("#category-image").files?.[0] || null;
    let valid = true;

    if (name.length < 2) {
        openModalError(form, "name", "El nombre debe tener al menos 2 caracteres.");
        valid = false;
    }
    if (file && file.size > 5 * 1024 * 1024) {
        openModalError(form, "image", "La imagen supera los 5 MB permitidos.");
        showToast("La imagen supera los 5 MB permitidos.", "warning");
        valid = false;
    }
    if (!valid) {
        return;
    }

    const formData = new FormData();
    formData.append("name", name);
    formData.append("description", description);
    formData.append("is_active", active ? "true" : "false");
    if (file) {
        formData.append("image", file);
    }
    const editing = state.editingCategory;
    if (editing) {
        formData.append("remove_image", state.removeCategoryImage ? "true" : "false");
    }

    setButtonLoading(submit, true);
    try {
        if (editing) {
            await apiFetch(`/api/admin/categories/${editing.id}`, {
                method: "PUT",
                body: formData,
                csrf: true,
            });
            showToast("Categoría actualizada correctamente.", "success");
        } else {
            await apiFetch("/api/admin/categories", {
                method: "POST",
                body: formData,
                csrf: true,
            });
            showToast("Categoría creada correctamente.", "success");
        }
        closeDialog(qs("#category-dialog"));
        await loadCategories({ render: true });
        refreshCategoryFilters();
    } catch (error) {
        Object.entries(error.details || {}).forEach(([field, message]) => {
            openModalError(form, field, message);
        });
        showFormStatus(status, error.message || "No fue posible guardar la categoría.", "error");
        showToast(error.message || "No fue posible guardar la categoría.", "error");
    } finally {
        setButtonLoading(submit, false, "Guardar categoría");
    }
}

qs("#add-category")?.addEventListener("click", () => openCategoryDialog());
qs("#categories-empty-add")?.addEventListener("click", () => openCategoryDialog());
qs("#category-form")?.addEventListener("submit", submitCategory);

qs("#category-image")?.addEventListener("change", (event) => {
    const file = event.target.files?.[0];
    const preview = qs("#category-image-preview");
    if (!file || !preview) {
        return;
    }
    if (file.size > 5 * 1024 * 1024) {
        showToast("La imagen supera los 5 MB permitidos.", "warning");
        event.target.value = "";
        return;
    }
    preview.src = URL.createObjectURL(file);
    state.removeCategoryImage = false;
    qs("#category-remove-image").hidden = true;
});

qs("#category-remove-image")?.addEventListener("click", () => {
    state.removeCategoryImage = true;
    qs("#category-image").value = "";
    qs("#category-image-preview").src = CATEGORY_PLACEHOLDER;
    qs("#category-remove-image").hidden = true;
});

qs("#categories-grid")?.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) {
        return;
    }
    const id = Number(button.dataset.id);
    const category = state.categories.find((item) => Number(item.id) === id);
    if (!category) {
        return;
    }

    if (button.dataset.action === "edit") {
        openCategoryDialog(category);
        return;
    }

    if (button.dataset.action === "toggle") {
        try {
            await apiFetch(`/api/admin/categories/${id}/status`, {
                method: "PATCH",
                body: { is_active: !category.is_active },
                csrf: true,
            });
            showToast(
                category.is_active ? "Categoría desactivada." : "Categoría activada.",
                "success"
            );
            await loadCategories({ render: true });
        } catch (error) {
            handleError(error, "No fue posible cambiar el estado de la categoría.");
        }
        return;
    }

    if (button.dataset.action === "delete") {
        const confirmed = await askConfirm({
            title: "Eliminar categoría",
            message: `¿Eliminar «${category.name}» permanentemente? Solo es posible si no tiene productos asociados.`,
            confirmLabel: "Eliminar categoría",
        });
        if (!confirmed) {
            return;
        }
        try {
            await apiFetch(`/api/admin/categories/${id}`, {
                method: "DELETE",
                csrf: true,
            });
            showToast("Categoría eliminada permanentemente.", "success");
            await loadCategories({ render: true });
        } catch (error) {
            handleError(
                error,
                "No fue posible eliminar la categoría. Verifica que no tenga productos."
            );
        }
    }
});

/* ------------------------------------------------------------------------- */
/* Mensajes                                                                  */
/* ------------------------------------------------------------------------- */

function messageCard(message) {
    return el("article", { class: "message-card" }, [
        el("div", {}, [
            el("div", { class: "message-card-header" }, [
                el("strong", { text: message.name }),
                el("a", {
                    class: "message-email",
                    href: `mailto:${message.email}`,
                    text: message.email,
                }),
                el("span", { class: "message-date", text: formatDate(message.created_at) }),
            ]),
            el("p", { class: "message-body", text: message.message }),
        ]),
        el("div", { class: "message-actions" }, [
            el("button", {
                class: "btn btn-danger-ghost btn-small",
                type: "button",
                dataset: { id: String(message.id) },
                text: "Eliminar",
            }),
        ]),
    ]);
}

async function loadMessages(page = 1) {
    const host = qs("#messages-list");
    const empty = qs("#messages-empty");
    if (!host) {
        return;
    }
    try {
        const data = await apiFetch(
            `/api/admin/messages?page=${page}&page_size=10`
        );
        state.messages.page = data.page;
        state.messages.totalPages = Math.max(1, Number(data.total_pages) || 1);
        state.messages.total = data.total;
        clear(host);
        if (!data.items || data.items.length === 0) {
            if (empty) {
                empty.hidden = false;
            }
        } else {
            if (empty) {
                empty.hidden = true;
            }
            data.items.forEach((message) => host.appendChild(messageCard(message)));
        }
        const total = qs("#messages-total");
        if (total) {
            total.textContent = `${data.total} ${data.total === 1 ? "mensaje" : "mensajes"}`;
        }
        const pagination = qs("#messages-pagination");
        if (pagination) {
            pagination.hidden = data.total <= 10;
        }
        const status = qs("#messages-page-status");
        if (status) {
            status.textContent = `Página ${data.page} de ${Math.max(1, data.total_pages)}`;
        }
        const prev = qs("#messages-prev");
        const next = qs("#messages-next");
        if (prev) {
            prev.disabled = !data.has_prev;
        }
        if (next) {
            next.disabled = !data.has_next;
        }
    } catch (error) {
        handleError(error, "No fue posible cargar los mensajes.");
    }
}

qs("#messages-list")?.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-id]");
    if (!button) {
        return;
    }
    const confirmed = await askConfirm({
        title: "Eliminar mensaje",
        message: "¿Eliminar este mensaje permanentemente? Esta acción no se puede deshacer.",
        confirmLabel: "Eliminar mensaje",
    });
    if (!confirmed) {
        return;
    }
    try {
        await apiFetch(`/api/admin/messages/${button.dataset.id}`, {
            method: "DELETE",
            csrf: true,
        });
        showToast("Mensaje eliminado permanentemente.", "success");
        await loadMessages(state.messages.page);
        loadDashboard();
    } catch (error) {
        handleError(error, "No fue posible eliminar el mensaje.");
    }
});

qs("#messages-prev")?.addEventListener("click", () => {
    if (state.messages.page > 1) {
        loadMessages(state.messages.page - 1);
    }
});

qs("#messages-next")?.addEventListener("click", () => {
    if (state.messages.page < state.messages.totalPages) {
        loadMessages(state.messages.page + 1);
    }
});

/* ------------------------------------------------------------------------- */
/* Configuración de la tienda                                                */
/* ------------------------------------------------------------------------- */

function setInput(form, name, value) {
    const field = form.elements.namedItem(name);
    if (field) {
        field.value = value ?? "";
    }
}

function getInput(form, name) {
    const field = form.elements.namedItem(name);
    return field ? field.value : "";
}

async function loadSettings() {
    const form = qs("#settings-form");
    if (!form) {
        return;
    }
    try {
        const data = await apiFetch("/api/admin/settings");
        setInput(form, "business_name", data.business_name);
        setInput(form, "description", data.description);
        setInput(form, "phone", data.phone);
        setInput(form, "email", data.email);
        setInput(form, "address", data.address);
        setInput(form, "facebook", data.facebook);
        setInput(form, "instagram", data.instagram);
        setInput(form, "whatsapp", data.whatsapp);
        const preview = qs("#settings-logo-preview");
        if (preview) {
            preview.src = data.logo_url || "/static/img/brand-mark.svg";
        }
        const remove = qs("#logo-remove");
        if (remove) {
            remove.disabled = !data.logo_url;
        }
        const brandName = qs(".sidebar-brand strong");
        if (brandName && data.business_name) {
            brandName.textContent = data.business_name;
        }
    } catch (error) {
        handleError(error, "No fue posible cargar la configuración.");
    }
}

qs("#settings-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const status = qs("#settings-status");
    const submit = qs("#settings-submit");
    clearFieldErrors(form);
    showFormStatus(status, "");

    const payload = {
        business_name: getInput(form, "business_name").trim(),
        description: getInput(form, "description").trim(),
        phone: getInput(form, "phone").trim(),
        email: getInput(form, "email").trim(),
        address: getInput(form, "address").trim(),
        facebook: getInput(form, "facebook").trim(),
        instagram: getInput(form, "instagram").trim(),
        whatsapp: getInput(form, "whatsapp").trim(),
    };

    if (payload.business_name.length < 2) {
        setFieldError(form, "business_name", "El nombre debe tener al menos 2 caracteres.");
        showFormStatus(status, "Revisa los campos marcados.", "error");
        return;
    }

    setButtonLoading(submit, true);
    try {
        const data = await apiFetch("/api/admin/settings", {
            method: "PUT",
            body: payload,
            csrf: true,
        });
        showFormStatus(status, "Información guardada correctamente.", "success");
        showToast("Información de la tienda actualizada.", "success");
        const brandName = qs(".sidebar-brand strong");
        if (brandName && data.business_name) {
            brandName.textContent = data.business_name;
        }
    } catch (error) {
        Object.entries(error.details || {}).forEach(([field, message]) => {
            setFieldError(form, field, message);
        });
        showFormStatus(status, error.message || "No fue posible guardar la información.", "error");
        showToast(error.message || "No fue posible guardar la información.", "error");
    } finally {
        setButtonLoading(submit, false, "Guardar información");
    }
});

qs("#logo-upload")?.addEventListener("click", async () => {
    const input = qs("#logo-file");
    const file = input?.files?.[0];
    if (!file) {
        showToast("Selecciona una imagen para el logo.", "warning");
        return;
    }
    if (file.size > 5 * 1024 * 1024) {
        showToast("La imagen supera los 5 MB permitidos.", "warning");
        return;
    }
    const button = qs("#logo-upload");
    const formData = new FormData();
    formData.append("logo", file);
    setButtonLoading(button, true);
    try {
        const data = await apiFetch("/api/admin/settings/logo", {
            method: "POST",
            body: formData,
            csrf: true,
        });
        const preview = qs("#settings-logo-preview");
        if (preview) {
            preview.src = data.logo_url || "/static/img/brand-mark.svg";
        }
        qs("#logo-remove").disabled = false;
        input.value = "";
        showToast("Logo actualizado correctamente.", "success");
    } catch (error) {
        handleError(error, "No fue posible actualizar el logo.");
    } finally {
        setButtonLoading(button, false, "Subir logo");
    }
});

qs("#logo-remove")?.addEventListener("click", async () => {
    const confirmed = await askConfirm({
        title: "Eliminar logo",
        message: "¿Eliminar el logo actual? La tienda usará el logo predeterminado.",
        confirmLabel: "Eliminar logo",
    });
    if (!confirmed) {
        return;
    }
    try {
        const data = await apiFetch("/api/admin/settings/logo", {
            method: "DELETE",
            csrf: true,
        });
        const preview = qs("#settings-logo-preview");
        if (preview) {
            preview.src = data.logo_url || "/static/img/brand-mark.svg";
        }
        qs("#logo-remove").disabled = true;
        showToast("Logo eliminado. Se usará el predeterminado.", "success");
    } catch (error) {
        handleError(error, "No fue posible eliminar el logo.");
    }
});

qs("#recovery-code-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const status = qs("#recovery-code-status");
    const submit = qs("#regenerate-recovery");
    clearFieldErrors(form);
    showFormStatus(status, "");

    const password = getInput(form, "current_password");
    if (!password) {
        setFieldError(form, "current_password", "Ingresa tu contraseña actual.");
        return;
    }

    setButtonLoading(submit, true);
    try {
        const data = await apiFetch("/api/admin/recovery-code", {
            method: "POST",
            body: { current_password: password },
            csrf: true,
        });
        form.reset();
        const codeHost = qs("#new-recovery-code");
        if (codeHost) {
            codeHost.textContent = data.recovery_code || "";
        }
        openDialog(qs("#recovery-code-dialog"));
    } catch (error) {
        Object.entries(error.details || {}).forEach(([field, message]) => {
            setFieldError(form, field, message);
        });
        showFormStatus(status, error.message || "No fue posible generar el código.", "error");
        showToast(error.message || "No fue posible generar el código.", "error");
    } finally {
        setButtonLoading(submit, false, "Generar nuevo código");
    }
});

qs("#copy-new-recovery-code")?.addEventListener("click", async () => {
    const code = qs("#new-recovery-code")?.textContent || "";
    try {
        await navigator.clipboard.writeText(code);
        showToast("Código copiado al portapapeles.", "success");
    } catch {
        showToast("No fue posible copiar. Selecciona el código manualmente.", "warning");
    }
});

/* ------------------------------------------------------------------------- */
/* Respaldos                                                                 */
/* ------------------------------------------------------------------------- */

function backupItem(backup) {
    return el("div", { class: "backup-item" }, [
        el("div", { class: "backup-item-main" }, [
            el("span", { class: "backup-icon", "aria-hidden": "true", text: "▤" }),
            el("span", { class: "backup-item-data" }, [
                el("strong", { text: backup.filename }),
                el("span", {
                    text: `${formatBytes(backup.size)} · ${formatDate(backup.created_at)}`,
                }),
            ]),
        ]),
        el("div", { class: "backup-actions" }, [
            el("a", {
                class: "btn btn-ghost btn-small",
                href: backup.download_url,
                text: "Descargar",
            }),
            el("button", {
                class: "btn btn-secondary btn-small",
                type: "button",
                dataset: { action: "restore", filename: backup.filename },
                text: "Restaurar",
            }),
            el("button", {
                class: "btn btn-danger-ghost btn-small",
                type: "button",
                dataset: { action: "delete", filename: backup.filename },
                text: "Eliminar",
            }),
        ]),
    ]);
}

async function loadBackups() {
    const host = qs("#backups-list");
    const empty = qs("#backups-empty");
    if (!host) {
        return;
    }
    try {
        const data = await apiFetch("/api/admin/backups");
        const items = data.items || [];
        clear(host);
        if (items.length === 0) {
            if (empty) {
                empty.hidden = false;
            }
        } else {
            if (empty) {
                empty.hidden = true;
            }
            items.forEach((backup) => host.appendChild(backupItem(backup)));
        }
    } catch (error) {
        handleError(error, "No fue posible cargar los respaldos.");
    }
}

async function createBackup() {
    const button = qs("#create-backup");
    setButtonLoading(button, true);
    try {
        const backup = await apiFetch("/api/admin/backups", {
            method: "POST",
            csrf: true,
        });
        showToast(`Respaldo creado: ${backup.filename}`, "success");
        await loadBackups();
    } catch (error) {
        handleError(error, "No fue posible crear el respaldo.");
    } finally {
        setButtonLoading(button, false, "Crear respaldo");
    }
}

qs("#create-backup")?.addEventListener("click", createBackup);

qs("#backups-list")?.addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) {
        return;
    }
    const filename = button.dataset.filename;

    if (button.dataset.action === "delete") {
        const confirmed = await askConfirm({
            title: "Eliminar respaldo",
            message: `¿Eliminar el archivo «${filename}»? Esta acción no se puede deshacer.`,
            confirmLabel: "Eliminar respaldo",
        });
        if (!confirmed) {
            return;
        }
        try {
            await apiFetch(`/api/admin/backups/${encodeURIComponent(filename)}`, {
                method: "DELETE",
                csrf: true,
            });
            showToast("Respaldo eliminado.", "success");
            await loadBackups();
        } catch (error) {
            handleError(error, "No fue posible eliminar el respaldo.");
        }
        return;
    }

    if (button.dataset.action === "restore") {
        const confirmed = await askConfirm({
            title: "Restaurar respaldo",
            message:
                "Restaurar reemplazará los datos y las imágenes actuales, y cerrará tu sesión. Antes de restaurar se creará un respaldo de seguridad automático. ¿Deseas continuar?",
            confirmLabel: "Restaurar respaldo",
        });
        if (!confirmed) {
            return;
        }
        setButtonLoading(button, true);
        try {
            const result = await apiFetch(
                `/api/admin/backups/${encodeURIComponent(filename)}/restore`,
                { method: "POST", csrf: true }
            );
            showToast(result.message || "Respaldo restaurado correctamente.", "success");
            window.setTimeout(() => {
                window.location.assign("/admin/iniciar-sesion");
            }, 1500);
        } catch (error) {
            handleError(error, "No fue posible restaurar el respaldo.");
            setButtonLoading(button, false, "Restaurar");
        }
    }
});

qs("#backup-upload-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const input = qs("#backup-file");
    const status = qs("#backup-upload-status");
    const submit = qs("#backup-upload-submit");
    const file = input?.files?.[0];
    if (!file) {
        showFormStatus(status, "Selecciona un archivo ZIP de respaldo.", "warning");
        return;
    }
    if (!file.name.toLowerCase().endsWith(".zip")) {
        showFormStatus(status, "El archivo debe tener extensión .zip.", "error");
        return;
    }

    const confirmed = await askConfirm({
        title: "Restaurar respaldo",
        message:
            "Restaurar reemplazará los datos y las imágenes actuales, y cerrará tu sesión. ¿Deseas continuar?",
        confirmLabel: "Restaurar respaldo",
    });
    if (!confirmed) {
        return;
    }

    const formData = new FormData();
    formData.append("file", file);
    setButtonLoading(submit, true);
    showFormStatus(status, "Validando y restaurando respaldo…", "warning");
    try {
        const result = await apiFetch("/api/admin/backups/restore-upload", {
            method: "POST",
            body: formData,
            csrf: true,
        });
        showFormStatus(status, result.message || "Respaldo restaurado correctamente.", "success");
        showToast(result.message || "Respaldo restaurado correctamente.", "success");
        form.reset();
        window.setTimeout(() => {
            window.location.assign("/admin/iniciar-sesion");
        }, 1500);
    } catch (error) {
        showFormStatus(status, error.message || "No fue posible restaurar el respaldo.", "error");
        showToast(error.message || "No fue posible restaurar el respaldo.", "error");
    } finally {
        setButtonLoading(submit, false, "Validar y restaurar");
    }
});

/* ------------------------------------------------------------------------- */
/* Accesos rápidos                                                           */
/* ------------------------------------------------------------------------- */

qsa("[data-action^='quick-']").forEach((button) => {
    button.addEventListener("click", () => {
        const action = button.dataset.action;
        if (action === "quick-product") {
            activateSection("products");
            window.setTimeout(() => openProductDialog(), 180);
        } else if (action === "quick-category") {
            activateSection("categories");
            window.setTimeout(() => openCategoryDialog(), 180);
        } else if (action === "quick-backup") {
            activateSection("backups");
            window.setTimeout(() => createBackup(), 180);
        }
    });
});

/* ------------------------------------------------------------------------- */
/* Diálogos genéricos                                                        */
/* ------------------------------------------------------------------------- */

function askConfirm({ title, message, confirmLabel = "Confirmar" }) {
    const dialog = qs("#confirm-dialog");
    const titleNode = qs("#confirm-title");
    const messageNode = qs("#confirm-message");
    const accept = qs("#confirm-accept");
    const cancel = qs("#confirm-cancel");
    if (!dialog) {
        return Promise.resolve(window.confirm(message || title || "¿Continuar?"));
    }
    if (titleNode) {
        titleNode.textContent = title || "Confirmar acción";
    }
    if (messageNode) {
        messageNode.textContent = message || "Esta acción no se puede deshacer.";
    }
    if (accept) {
        accept.textContent = confirmLabel;
    }

    return new Promise((resolve) => {
        let settled = false;
        const finish = (value) => {
            if (settled) {
                return;
            }
            settled = true;
            accept?.removeEventListener("click", onAccept);
            cancel?.removeEventListener("click", onCancel);
            dialog.removeEventListener("cancel", onCancelEvent);
            dialog.removeEventListener("close", onClose);
            closeDialog(dialog);
            resolve(value);
        };
        const onAccept = () => finish(true);
        const onCancel = () => finish(false);
        const onCancelEvent = (event) => {
            event.preventDefault();
            finish(false);
        };
        const onClose = () => finish(false);

        accept?.addEventListener("click", onAccept);
        cancel?.addEventListener("click", onCancel);
        dialog.addEventListener("cancel", onCancelEvent);
        dialog.addEventListener("close", onClose);
        openDialog(dialog);
    });
}

document.addEventListener("click", (event) => {
    const closer = event.target.closest("[data-close-dialog]");
    if (!closer) {
        return;
    }
    const dialog = closer.closest("dialog");
    if (dialog) {
        closeDialog(dialog);
        if (dialog.id === "product-dialog") {
            resetProductForm();
        } else if (dialog.id === "category-dialog") {
            resetCategoryForm();
        }
    }
});

qsa("dialog").forEach((dialog) => {
    dialog.addEventListener("close", () => {
        if (!document.querySelector("dialog[open]")) {
            document.body.classList.remove("modal-open");
        }
    });
});

/* ------------------------------------------------------------------------- */
/* Arranque                                                                  */
/* ------------------------------------------------------------------------- */

window.addEventListener("hashchange", () => {
    const target = sectionFromHash();
    if (target !== state.section) {
        activateSection(target, { updateHash: false });
    }
});

activateSection(sectionFromHash(), { updateHash: false });
