/**
 * Pequeños ayudantes de DOM para construir HTML seguro.
 */

export function el(tag, props = {}, children = []) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
        if (value === null || value === undefined || value === false) {
            continue;
        }
        if (key === "class") {
            node.className = value;
        } else if (key === "text") {
            node.textContent = String(value);
        } else if (key === "html") {
            node.innerHTML = value;
        } else if (key === "dataset") {
            Object.assign(node.dataset, value);
        } else if (key === "style" && typeof value === "object") {
            Object.assign(node.style, value);
        } else if (key.startsWith("on") && typeof value === "function") {
            node.addEventListener(key.slice(2).toLowerCase(), value);
        } else if (value === true) {
            node.setAttribute(key, "");
        } else {
            node.setAttribute(key, String(value));
        }
    }
    const list = Array.isArray(children) ? children : [children];
    for (const child of list) {
        if (child === null || child === undefined || child === false) {
            continue;
        }
        node.appendChild(
            child instanceof Node ? child : document.createTextNode(String(child))
        );
    }
    return node;
}

export function clear(node) {
    while (node.firstChild) {
        node.removeChild(node.firstChild);
    }
}

export function qs(selector, root = document) {
    return root.querySelector(selector);
}

export function qsa(selector, root = document) {
    return Array.from(root.querySelectorAll(selector));
}

export function setFieldError(form, field, message) {
    const target = form.querySelector(`[data-error-for="${field}"]`);
    const input = form.querySelector(`[name="${field}"]`);
    if (target) {
        target.textContent = message || "";
        target.hidden = !message;
    }
    if (input) {
        if (message) {
            input.setAttribute("aria-invalid", "true");
        } else {
            input.removeAttribute("aria-invalid");
        }
    }
}

export function clearFieldErrors(form) {
    form.querySelectorAll("[data-error-for]").forEach((node) => {
        node.textContent = "";
        node.hidden = true;
    });
    form.querySelectorAll("[aria-invalid]").forEach((node) => {
        node.removeAttribute("aria-invalid");
    });
}

export function showFormStatus(node, message, type = "error") {
    if (!node) {
        return;
    }
    node.textContent = message || "";
    node.className = "form-status";
    if (message) {
        node.classList.add("is-visible", `is-${type}`);
    }
}

export function setButtonLoading(button, loading, idleLabel = "") {
    if (!button) {
        return;
    }
    if (loading) {
        if (!button.dataset.idleLabel) {
            button.dataset.idleLabel = button.textContent;
        }
        button.disabled = true;
        button.textContent = "Procesando…";
    } else {
        button.disabled = false;
        button.textContent = button.dataset.idleLabel || idleLabel || "Guardar";
        delete button.dataset.idleLabel;
    }
}

export function debounce(fn, wait = 300) {
    let timer = null;
    return (...args) => {
        window.clearTimeout(timer);
        timer = window.setTimeout(() => fn(...args), wait);
    };
}
