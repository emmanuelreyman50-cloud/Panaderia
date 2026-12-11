/**
 * Cliente HTTP compartido del frontend.
 * Gestiona JSON, CSRF y errores uniformes de la API.
 */

export class ApiError extends Error {
    constructor(message, { status = 0, code = "error", details = {} } = {}) {
        super(message);
        this.name = "ApiError";
        this.status = status;
        this.code = code;
        this.details = details || {};
    }
}

function readCookie(name) {
    const target = `${name}=`;
    for (const part of document.cookie.split(";")) {
        const value = part.trim();
        if (value.startsWith(target)) {
            return decodeURIComponent(value.slice(target.length));
        }
    }
    return "";
}

let csrfRequest = null;

export async function ensureCsrfToken() {
    const current = readCookie("csrf_token");
    if (current) {
        return current;
    }
    if (!csrfRequest) {
        csrfRequest = fetch("/api/auth/csrf", {
            method: "GET",
            credentials: "same-origin",
            headers: { Accept: "application/json" },
        })
            .then((response) => (response.ok ? response.json() : null))
            .then((payload) => {
                if (payload && payload.data && payload.data.csrf_token) {
                    return payload.data.csrf_token;
                }
                return readCookie("csrf_token");
            })
            .catch(() => "")
            .finally(() => {
                csrfRequest = null;
            });
    }
    return csrfRequest;
}

export async function apiFetch(url, options = {}) {
    const {
        method = "GET",
        body = null,
        headers = {},
        csrf = false,
        expect = "json",
        signal = null,
    } = options;

    const finalHeaders = {
        Accept: "application/json",
        ...headers,
    };

    if (csrf) {
        const token = await ensureCsrfToken();
        if (token) {
            finalHeaders["X-CSRF-Token"] = token;
        }
    }

    const init = {
        method,
        credentials: "same-origin",
        headers: finalHeaders,
    };
    if (signal) {
        init.signal = signal;
    }

    if (body !== null && body !== undefined) {
        if (body instanceof FormData) {
            init.body = body;
        } else {
            finalHeaders["Content-Type"] = "application/json";
            init.body = JSON.stringify(body);
        }
    }

    let response;
    try {
        response = await fetch(url, init);
    } catch (error) {
        if (error && error.name === "AbortError") {
            throw error;
        }
        throw new ApiError(
            "No fue posible conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.",
            { code: "network_error" }
        );
    }

    if (expect === "blob") {
        if (!response.ok) {
            throw new ApiError("No fue posible descargar el archivo.", {
                status: response.status,
            });
        }
        return response.blob();
    }

    const contentType = response.headers.get("content-type") || "";
    const isJson = contentType.includes("application/json");
    const payload = isJson ? await response.json().catch(() => null) : null;

    if (!response.ok) {
        if (response.status === 401 && url.startsWith("/api/admin/")) {
            const error = new ApiError(
                "Tu sesión expiró. Inicia sesión nuevamente.",
                { status: 401, code: "not_authenticated" }
            );
            error.redirectToLogin = true;
            throw error;
        }
        const info = (payload && payload.error) || {};
        throw new ApiError(
            info.message || "No fue posible completar la solicitud.",
            {
                status: response.status,
                code: info.code || "http_error",
                details: info.details || {},
            }
        );
    }

    if (!payload) {
        return {};
    }
    return payload.data !== undefined ? payload.data : payload;
}
