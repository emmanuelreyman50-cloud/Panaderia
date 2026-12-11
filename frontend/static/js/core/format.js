/**
 * Utilidades de formato del frontend.
 */

const COP = new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "COP",
    maximumFractionDigits: 0,
});

export function formatCop(value) {
    const amount = Number(value) || 0;
    return `${COP.format(amount)} COP`;
}

export function formatDate(value) {
    if (!value) {
        return "—";
    }
    const normalized = String(value).replace(" ", "T");
    const date = new Date(normalized.endsWith("Z") ? normalized : `${normalized}Z`);
    if (Number.isNaN(date.getTime())) {
        return String(value);
    }
    return new Intl.DateTimeFormat("es-CO", {
        dateStyle: "medium",
        timeStyle: "short",
    }).format(date);
}

export function formatBytes(size) {
    const value = Number(size) || 0;
    if (value < 1024) {
        return `${value} B`;
    }
    if (value < 1024 * 1024) {
        return `${(value / 1024).toFixed(1)} KB`;
    }
    return `${(value / (1024 * 1024)).toFixed(1)} MB`;
}

export function pluralize(count, singular, plural) {
    return count === 1 ? singular : plural;
}
