/**
 * Recuperación local de la contraseña con código de un solo uso.
 */

import { apiFetch } from "../core/api.js";
import {
    clearFieldErrors,
    setFieldError,
    showFormStatus,
    setButtonLoading,
} from "../core/dom.js";
import { showToast } from "../core/toast.js";

const form = document.getElementById("recover-form");
const status = document.getElementById("recover-status");
const submit = document.getElementById("recover-submit");

if (form) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearFieldErrors(form);
        showFormStatus(status, "");

        const email = form.email.value.trim();
        const code = form.recovery_code.value.trim();
        const password = form.new_password.value;
        const confirm = form.new_password_confirm.value;
        let valid = true;

        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            setFieldError(form, "email", "Ingresa un correo electrónico válido.");
            valid = false;
        }
        if (!code) {
            setFieldError(form, "recovery_code", "Ingresa el código de recuperación.");
            valid = false;
        }
        if (password.length < 8) {
            setFieldError(form, "new_password", "La contraseña debe tener al menos 8 caracteres.");
            valid = false;
        }
        if (password !== confirm) {
            setFieldError(
                form,
                "new_password_confirm",
                "Las contraseñas deben coincidir."
            );
            valid = false;
        }
        if (!valid) {
            return;
        }

        setButtonLoading(submit, true);
        try {
            await apiFetch("/api/admin/recover", {
                method: "POST",
                body: {
                    email,
                    recovery_code: code,
                    new_password: password,
                    new_password_confirm: confirm,
                },
                csrf: true,
            });
            showFormStatus(
                status,
                "Contraseña actualizada. Redirigiendo al inicio de sesión…",
                "success"
            );
            showToast("Contraseña actualizada correctamente.", "success");
            window.setTimeout(() => {
                window.location.assign("/admin/iniciar-sesion");
            }, 1400);
        } catch (error) {
            Object.entries(error.details || {}).forEach(([field, message]) => {
                setFieldError(form, field, message);
            });
            if (error.code === "invalid_recovery") {
                setFieldError(
                    form,
                    "recovery_code",
                    "El correo o el código de recuperación no son válidos."
                );
            }
            showFormStatus(
                status,
                error.message || "No fue posible restablecer la contraseña.",
                "error"
            );
            showToast(
                error.message || "No fue posible restablecer la contraseña.",
                "error"
            );
        } finally {
            setButtonLoading(submit, false, "Restablecer contraseña");
        }
    });
}
