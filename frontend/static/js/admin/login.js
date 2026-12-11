/**
 * Inicio de sesión del administrador.
 */

import { apiFetch } from "../core/api.js";
import {
    clearFieldErrors,
    setFieldError,
    showFormStatus,
    setButtonLoading,
} from "../core/dom.js";
import { showToast } from "../core/toast.js";

const form = document.getElementById("login-form");
const status = document.getElementById("login-status");
const submit = document.getElementById("login-submit");

if (form) {
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearFieldErrors(form);
        showFormStatus(status, "");

        const email = form.email.value.trim();
        const password = form.password.value;
        let valid = true;

        if (!email) {
            setFieldError(form, "email", "Ingresa tu correo electrónico.");
            valid = false;
        }
        if (!password) {
            setFieldError(form, "password", "Ingresa tu contraseña.");
            valid = false;
        }
        if (!valid) {
            return;
        }

        setButtonLoading(submit, true);
        try {
            await apiFetch("/api/admin/login", {
                method: "POST",
                body: { email, password },
                csrf: true,
            });
            window.location.assign("/admin/panel");
        } catch (error) {
            if (error.code === "setup_required") {
                window.location.assign("/admin/configuracion-inicial");
                return;
            }
            if (error.code === "invalid_credentials") {
                showFormStatus(status, "Correo o contraseña incorrectos.", "error");
            } else {
                showFormStatus(
                    status,
                    error.message || "No fue posible iniciar sesión.",
                    "error"
                );
            }
            showToast(error.message || "No fue posible iniciar sesión.", "error");
        } finally {
            setButtonLoading(submit, false, "Entrar al panel");
        }
    });
}
