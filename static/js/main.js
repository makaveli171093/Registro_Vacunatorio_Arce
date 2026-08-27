/**
 * JavaScript principal para Sistema de Registro de Vacunación.
 * Contiene inicializaciones mínimas para interactividad sin sobrecarga.
 */

document.addEventListener('DOMContentLoaded', function () {
    // Configuración global para solicitudes HTMX con CSRF token
    document.body.addEventListener('htmx:configRequest', function (evt) {
        const csrfToken = getCookie('csrftoken');
        if (csrfToken) {
            evt.detail.headers['X-CSRFToken'] = csrfToken;
        }
    });

    // Auto-dismiss para alertas informativas después de 5 segundos
    const alertElements = document.querySelectorAll('.alert-auto-dismiss');
    alertElements.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });
});

/**
 * Función auxiliar para obtener el token CSRF desde las cookies de Django.
 */
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
