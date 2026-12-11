/**
 * Configuración inicial del administrador.
 */

import { apiFetch } from "../core/api.js";
import {
    clearFieldErrors,
    setFieldError,
    showFormStatus,
    setButtonLoading,
} from "../core/dom.js";
import { showToast } from "../core/toast.js";

const form = document.getElementById("setup-form");
const status = document.getElementById("setup-status");
const submit = document.getElementById("setup-submit");
const dialog = document.getElementById("recovery-dialog");
const codeHost = document.getElementById("recovery-code");
const copyButton = document.getElementById("copy-recovery-code");

let storedCode = "";

if (form) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearFieldErrors(form);
        showFormStatus(status, "");

        const email = form.email.value.trim();
        const password = form.password.value;
        const confirm = form.password_confirm.value;
        let valid = true;

        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            setFieldError(form, "email", "Ingresa un correo electrónico válido.");
            valid = false;
        }
        if (password.length < 8) {
            setFieldError(form, "password", "La contraseña debe tener al menos 8 caracteres.");
            valid = false;
        }
        if (password !== confirm) {
            setFieldError(form, "password_confirm", "Las contraseñas deben coincidir.");
            valid = false;
        }
        if (!valid) {
            return;
        }

        setButtonLoading(submit, true);
        try {
            const data = await apiFetch("/api/admin/setup", {
                method: "POST",
                body: { email, password, password_confirm: confirm },
                csrf: true,
            });
            storedCode = data.recovery_code || "";
            if (codeHost) {
                codeHost.textContent = storedCode;
            }
            if (dialog && typeof dialog.showModal === "function") {
                dialog.showModal();
            } else {
                window.alert(`Código de recuperación: ${storedCode}`);
                window.location.assign("/admin/iniciar-sesion");
            }
        } catch (error) {
            Object.entries(error.details || {}).forEach(([field, message]) => {
                setFieldError(form, field, message);
            });
            if (error.code === "already_initialized") {
                showFormStatus(
                    status,
                    "La cuenta de administrador ya fue configurada. Inicia sesión.",
                    "warning"
                );
            } else {
                showFormStatus(
                    status,
                    error.message || "No fue posible crear el administrador.",
                    "error"
                );
            }
            showToast(error.message || "No fue posible crear el administrador.", "error");
        } finally {
            setButtonLoading(submit, false, "Crear administrador");
        }
    });
}

if (dialog) {
    dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
    });
}

if (copyButton) {
    copyButton.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(storedCode);
            copyButton.textContent = "¡Código copiado!";
            showToast("Código copiado al portapapeles.", "success");
        } catch {
            showToast("No fue posible copiar. Selecciona el código manualmente.", "warning");
        }
    });
}
