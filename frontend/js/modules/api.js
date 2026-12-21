/* ===================================================================
   API del backend (puerto 3000): catálogo, progreso, guías, quiz y rutas.
   Espejo de los datos que en Tk sirve app.aplicacion.servicios.
   =================================================================== */

const TIMEOUT_MS = 12000;

async function pedir(ruta, opciones = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    try {
        const res = await fetch(ruta, {
            ...opciones,
            signal: controller.signal,
            headers: {
                Accept: 'application/json',
                ...(opciones.body ? { 'Content-Type': 'application/json' } : {}),
                ...(opciones.headers || {}),
            },
        });
        const body = await res.json().catch(() => ({}));
        if (!res.ok) {
            throw new Error(body.detail || `HTTP ${res.status}`);
        }
        return body;
    } catch (err) {
        if (err.name === 'AbortError') {
            throw new Error(`timeout tras ${TIMEOUT_MS}ms en ${ruta}`);
        }
        throw err;
    } finally {
        clearTimeout(timer);
    }
}

export const ApiBackend = {
    getCatalogo() {
        return pedir('/api/catalogo');
    },
    getProgreso() {
        return pedir('/api/progreso');
    },
    guardarProgreso(data) {
        return pedir('/api/progreso', { method: 'POST', body: JSON.stringify(data) });
    },
    resetProgreso() {
        return pedir('/api/progreso/reset', { method: 'POST' });
    },
    resetArena() {
        return pedir('/api/arena/reset', { method: 'POST' });
    },
    getGuia(slug) {
        return pedir(`/api/modulo/${encodeURIComponent(slug)}/guia`);
    },
    getQuiz(slug) {
        return pedir(`/api/quiz/${encodeURIComponent(slug)}`);
    },
    getRutas() {
        return pedir('/api/rutas');
    },
};
