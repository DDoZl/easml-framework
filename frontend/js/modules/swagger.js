/* ===================================================================
   Swagger UI — overlay Tk-styled para la API local simulada de cada
   módulo (OpenAPI 3.0). El bundle vive vendorizado en
   frontend/vendor/swagger-ui/ (sin red externa) y se carga lazy la
   primera vez que se abre el overlay.
   =================================================================== */

import { h } from './ui.js';

const SWAGGER_JS_URL = '/vendor/swagger-ui/swagger-ui-bundle.js';

let swaggerLoading = null;

function asegurarBundle() {
    if (window.SwaggerUIBundle) return Promise.resolve(window.SwaggerUIBundle);
    if (swaggerLoading) return swaggerLoading;
    swaggerLoading = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = SWAGGER_JS_URL;
        script.async = true;
        script.onload = () => {
            if (window.SwaggerUIBundle) {
                resolve(window.SwaggerUIBundle);
            } else {
                swaggerLoading = null;
                reject(new Error('SwaggerUIBundle no disponible tras cargar el script'));
            }
        };
        script.onerror = () => {
            swaggerLoading = null;
            reject(new Error('No se pudo cargar Swagger UI vendorizado'));
        };
        document.head.appendChild(script);
    });
    return swaggerLoading;
}

/**
 * Abre el overlay de Swagger UI para un módulo.
 * @param {object} modulo - entrada del catálogo (slug, alias, port, ...)
 * @param {import('./client.js').ModuleClient} client
 * @param {() => void} [onCerrar]
 * @returns {() => void} función para cerrar el overlay
 */
export function abrirSwagger(modulo, client, onCerrar = null) {
    const host = h('div', { class: 'swagger-ui swagger-ui-wrap-host', style: { padding: '0' } });
    const cerrar = () => {
        document.removeEventListener('keydown', onKey, true);
        root.remove();
        if (onCerrar) onCerrar();
    };
    const onKey = (e) => {
        if (e.key === 'Escape') {
            e.preventDefault();
            e.stopPropagation();
            cerrar();
        }
    };
    const linkDocs = h('a', {
        class: 'swagger-link',
        href: `http://localhost:${modulo.port}/docs`,
        target: '_blank',
        rel: 'noopener',
        text: '/docs',
        title: 'Swagger UI del módulo (documento HTML)',
    });
    const linkSpec = h('a', {
        class: 'swagger-link',
        href: `http://localhost:${modulo.port}/openapi.json`,
        target: '_blank',
        rel: 'noopener',
        text: '/openapi.json',
        title: 'Especificación OpenAPI 3.0',
    });
    const btnCerrar = h('button', {
        type: 'button',
        class: 'swagger-cerrar',
        text: 'CERRAR',
        on: { click: cerrar },
    });
    const header = h('div', { class: 'swagger-header' },
        h('div', {
            class: 'swagger-titulo',
            text: `SWAGGER UI · ${modulo.alias} · localhost:${modulo.port}`,
        }),
        linkSpec,
        linkDocs,
        btnCerrar,
    );
    const hostWrap = h('div', { class: 'swagger-host' });
    const root = h('div', {
        id: 'swagger-root',
        class: 'swagger-root',
        role: 'dialog',
        'aria-modal': 'true',
    }, header, hostWrap);
    document.body.appendChild(root);
    document.addEventListener('keydown', onKey, true);
    hostWrap.appendChild(host);

    (async () => {
        try {
            const [spec, SwaggerUIBundle] = await Promise.all([
                client.getOpenApiSpec(),
                asegurarBundle(),
            ]);
            if (!root.isConnected) return;
            SwaggerUIBundle({
                spec,
                domNode: host,
                deepLinking: false,
                layout: 'BaseLayout',
                presets: [SwaggerUIBundle.presets.apis],
            });
        } catch (error) {
            if (!root.isConnected) return;
            hostWrap.replaceChildren(h('div', {
                class: 'swagger-error',
                text: `No se pudo cargar la especificación OpenAPI de ${modulo.slug}: ${error.message}`,
            }));
        }
    })();

    return cerrar;
}
