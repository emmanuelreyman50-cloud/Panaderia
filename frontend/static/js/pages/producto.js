/**
 * Página de producto: compartir enlace.
 */

const button = document.getElementById("share-product");
const status = document.getElementById("share-status");

if (button) {
    button.addEventListener("click", async () => {
        const url = window.location.href;
        const title = document.title;

        try {
            if (navigator.share) {
                await navigator.share({ title, url });
                status.textContent = "Enlace compartido.";
                return;
            }
            await navigator.clipboard.writeText(url);
            status.textContent = "Enlace copiado al portapapeles.";
        } catch (error) {
            if (error && error.name === "AbortError") {
                return;
            }
            status.textContent = `Copia este enlace: ${url}`;
        }
    });
}
