/**
 * Formulario público de contacto.
 */

import { apiFetch } from "../core/api.js";
import {
    clearFieldErrors,
    setFieldError,
    showFormStatus,
    setButtonLoading,
} from "../core/dom.js";
import { showToast } from "../core/toast.js";

const form = document.getElementById("contact-form");
const status = document.getElementById("contact-status");
const submit = document.getElementById("contact-submit");
const messageField = document.getElementById("contact-message");
const counter = document.getElementById("message-counter");
const nameField = document.getElementById("contact-name");
const emailField = document.getElementById("contact-email");

const FIELD_ALIASES = {
    nombre: "name",
    "correo electrónico": "email",
    mensaje: "message",
};

function updateCounter() {
    if (!messageField || !counter) {
        return;
    }
    counter.textContent = `${messageField.value.length} / 2000`;
}

function validate() {
    let valid = true;
    clearFieldErrors(form);

    const name = nameField.value.trim();
    const email = emailField.value.trim();
    const message = messageField.value.trim();

    if (name.length < 2) {
        setFieldError(form, "name", "Escribe tu nombre (mínimo 2 caracteres).");
        valid = false;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        setFieldError(form, "email", "Ingresa un correo electrónico válido.");
        valid = false;
    }
    if (message.length < 10) {
        setFieldError(form, "message", "Cuéntanos un poco más (mínimo 10 caracteres).");
        valid = false;
    }
    return valid;
}

if (messageField) {
    messageField.addEventListener("input", updateCounter);
    updateCounter();
}

if (form) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        showFormStatus(status, "");
        if (!validate()) {
            showFormStatus(status, "Revisa los campos marcados.", "error");
            return;
        }

        const payload = {
            name: nameField.value.trim(),
            email: emailField.value.trim(),
            message: messageField.value.trim(),
            website: document.getElementById("contact-website")?.value || "",
        };

        setButtonLoading(submit, true);
        try {
            const result = await apiFetch("/api/public/contact", {
                method: "POST",
                body: payload,
                csrf: true,
            });
            form.reset();
            updateCounter();
            clearFieldErrors(form);
            showFormStatus(
                status,
                result.message || "Gracias por escribirnos. Revisaremos tu mensaje pronto.",
                "success"
            );
            showToast("Mensaje enviado. Gracias por escribirnos.", "success");
        } catch (error) {
            const details = error.details || {};
            Object.entries(details).forEach(([field, message]) => {
                const target = FIELD_ALIASES[field] || field;
                setFieldError(form, target, message);
            });
            if (error.code === "rate_limited") {
                showFormStatus(
                    status,
                    error.message ||
                        "Has enviado varios mensajes en poco tiempo. Espera unos minutos.",
                    "warning"
                );
            } else if (Object.keys(details).length === 0) {
                showFormStatus(
                    status,
                    error.message || "No fue posible enviar el mensaje.",
                    "error"
                );
            } else {
                showFormStatus(status, "Revisa los campos marcados.", "error");
            }
            showToast(error.message || "No fue posible enviar el mensaje.", "error");
        } finally {
            setButtonLoading(submit, false, "Enviar mensaje");
        }
    });
}
