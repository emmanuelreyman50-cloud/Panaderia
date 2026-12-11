/**
 * Notificaciones temporales accesibles.
 */

const ICONS = {
    success: "✓",
    error: "!",
    warning: "!",
    info: "i",
};

let container = null;

function getContainer() {
    if (container && document.body.contains(container)) {
        return container;
    }
    container = document.getElementById("toast-container");
    if (!container) {
        container = document.createElement("div");
        container.id = "toast-container";
        container.className = "toast-container";
        container.setAttribute("role", "status");
        container.setAttribute("aria-live", "polite");
        container.setAttribute("aria-atomic", "true");
        document.body.appendChild(container);
    }
    return container;
}

export function showToast(message, type = "info", { timeout = 5000 } = {}) {
    const host = getContainer();
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;

    const icon = document.createElement("span");
    icon.className = "toast-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = ICONS[type] || ICONS.info;

    const text = document.createElement("span");
    text.className = "toast-message";
    text.textContent = message;

    const close = document.createElement("button");
    close.type = "button";
    close.className = "toast-close";
    close.setAttribute("aria-label", "Cerrar notificación");
    close.textContent = "×";

    toast.append(icon, text, close);
    host.appendChild(toast);

    let removed = false;
    const remove = () => {
        if (removed) {
            return;
        }
        removed = true;
        toast.classList.add("is-leaving");
        window.setTimeout(() => toast.remove(), 200);
    };

    close.addEventListener("click", remove);
    if (timeout > 0) {
        window.setTimeout(remove, timeout);
    }
    return { close: remove };
}
