/* ===================================================================
   Client - Comunicación HTTP con la API local de cada módulo
   Cada módulo vive en su propio puerto de localhost.
   =================================================================== */

const REQUEST_TIMEOUT_MS = 8000;

/**
 * Cliente de API para un módulo concreto.
 * Los módulos exponen el contrato en /api/v1 (ver api_servers/*).
 */
export class ModuleClient {
    /**
     * @param {string} slug - Identificador del módulo
     * @param {number} port - Puerto local del servidor del módulo
     */
    constructor(slug, port) {
        this.slug = slug;
        this.port = port;
        this.origin = `http://localhost:${port}`;
        this.baseUrl = `${this.origin}/api/v1`;
    }

    /**
     * Realiza una petición JSON con timeout.
     * @param {string} path - Ruta relativa (ej: '/status')
     * @param {RequestInit} [options]
     */
    async _request(path, options = {}) {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

        try {
            const response = await fetch(`${this.baseUrl}${path}`, {
                ...options,
                signal: controller.signal,
                headers: {
                    Accept: 'application/json',
                    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
                    ...(options.headers || {})
                }
            });

            const body = await response.json().catch(() => ({}));

            if (!response.ok) {
                const detail = body.detail || body.message || `HTTP ${response.status}`;
                throw new Error(detail);
            }

            return body;
        } catch (error) {
            if (error.name === 'AbortError') {
                throw new Error(`timeout tras ${REQUEST_TIMEOUT_MS}ms (¿módulo en port ${this.port} activo?)`);
            }
            if (error instanceof TypeError) {
                throw new Error(`sin conexión con localhost:${this.port}`);
            }
            throw error;
        } finally {
            clearTimeout(timer);
        }
    }

    async getStatus() {
        return this._request('/status');
    }

    async setup() {
        return this._request('/setup', { method: 'POST', body: JSON.stringify({}) });
    }

    async simulate({ action = 'scan', target = 'internal' } = {}) {
        return this._request('/simulate', {
            method: 'POST',
            body: JSON.stringify({ action, target })
        });
    }

    async defense({ clean = false } = {}) {
        return this._request('/defense', {
            method: 'POST',
            body: JSON.stringify({ clean })
        });
    }

    async cleanup({ force = false } = {}) {
        return this._request('/cleanup', {
            method: 'POST',
            body: JSON.stringify({ force })
        });
    }

    /**
     * Obtiene la especificación OpenAPI del módulo para Swagger UI.
     */
    async getOpenApiSpec() {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
        try {
            const response = await fetch(`${this.origin}/openapi.json`, {
                signal: controller.signal
            });
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            return await response.json();
        } finally {
            clearTimeout(timer);
        }
    }
}
