/* ===================================================================
   Markdown de guías — render con marked (vendorizado en vendor/marked)
   + ajustes para imágenes locales del módulo (/api/modulo/<slug>/img/…).
   Sin red externa: la librería vive en el repo y se importa como ESM.
   =================================================================== */

import { marked } from '../../vendor/marked/marked.esm.js';

const ETIQUETAS_PELIGROSAS = [
    'script', 'iframe', 'object', 'embed', 'link', 'meta', 'style', 'form',
];

/**
 * Divide el documento por títulos `#`/`##`: [[titulo, markdown_seccion], ...]
 * `opciones.titulo` reemplaza el texto del primer H1 (p. ej. "ZEUS (Troyano)").
 */
export function extraerSecciones(markdownTexto, opciones = {}) {
    const tituloForzado = opciones && opciones.titulo
        ? String(opciones.titulo).trim()
        : '';
    const secciones = [['Introducción', []]];
    let enBloque = false;
    let primerH1 = true;
    for (const linea of String(markdownTexto || '').split(/\r?\n/)) {
        if (linea.trim().startsWith('```')) {
            enBloque = !enBloque;
        }
        if (!enBloque && (linea.startsWith('# ') || linea.startsWith('## '))) {
            let titulo = linea.replace(/^#+/, '').trim() || 'Sección';
            let cuerpo = linea;
            if (primerH1 && tituloForzado && linea.startsWith('# ')) {
                titulo = tituloForzado;
                cuerpo = `# ${tituloForzado}`;
            }
            if (linea.startsWith('# ')) primerH1 = false;
            secciones.push([titulo, [cuerpo]]);
        } else {
            secciones[secciones.length - 1][1].push(linea);
        }
    }
    const resultado = secciones
        .filter(([t, cuerpo]) => t !== 'Introducción' || cuerpo.some((c) => c.trim()))
        .map(([t, cuerpo]) => [t, cuerpo.join('\n')]);
    if (!resultado.length) return [['Guía', String(markdownTexto || '')]];
    return resultado;
}

function urlImagenLocal(src, opciones) {
    const limpio = String(src || '').trim();
    if (!limpio || /^(https?:)?\/\//i.test(limpio) || /^data:/i.test(limpio)) return null;
    if (!opciones || !opciones.slug) return null;
    const slug = encodeURIComponent(opciones.slug);
    const sinPrefijo = limpio.replace(/^\.?\//, '');
    const archivo = sinPrefijo.replace(/^img\//, '');
    if (!archivo || archivo.includes('..') || archivo.includes('\\')) return null;
    return `/api/modulo/${slug}/img/${encodeURIComponent(archivo)}`;
}

function marcadorImagen(alt, src, extra = '') {
    const div = document.createElement('div');
    div.className = 'md-image';
    const texto = `[Imagen: ${alt || 'diagrama'} — ${src}]`;
    div.textContent = extra ? `${texto} · ${extra}` : texto;
    return div;
}

function limpiarHtml(raiz) {
    for (const el of Array.from(raiz.querySelectorAll(ETIQUETAS_PELIGROSAS.join(',')))) {
        el.remove();
    }
    for (const el of Array.from(raiz.querySelectorAll('*'))) {
        for (const attr of Array.from(el.attributes)) {
            const nombre = attr.name.toLowerCase();
            const valor = String(attr.value || '').trim();
            if (nombre.startsWith('on')) {
                el.removeAttribute(attr.name);
            } else if ((nombre === 'href' || nombre === 'src')
                && /^\s*javascript:/i.test(valor)) {
                el.removeAttribute(attr.name);
            }
        }
    }
}

function arreglarImagenes(raiz, opciones) {
    for (const img of Array.from(raiz.querySelectorAll('img'))) {
        const alt = img.getAttribute('alt') || '';
        const original = img.getAttribute('src') || '';
        const url = urlImagenLocal(original, opciones);
        if (!url) {
            img.replaceWith(marcadorImagen(alt, original));
            continue;
        }
        img.className = 'md-img';
        img.src = url;
        img.alt = alt || 'Diagrama';
        img.loading = 'lazy';
        img.addEventListener('error', () => {
            img.replaceWith(marcadorImagen(alt, original, 'no disponible'));
        });
        const padre = img.parentElement;
        if (padre && padre.tagName === 'P' && padre.childNodes.length === 1) {
            const figure = document.createElement('figure');
            figure.className = 'md-figure';
            padre.replaceWith(figure);
            figure.appendChild(img);
            if (alt.trim()) {
                const cap = document.createElement('figcaption');
                cap.textContent = alt.trim();
                figure.appendChild(cap);
            }
        }
    }
}

function arreglarEnlaces(raiz) {
    for (const a of Array.from(raiz.querySelectorAll('a[href]'))) {
        const href = a.getAttribute('href') || '';
        a.classList.add('md-link');
        if (/^https?:\/\//i.test(href)) {
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
        }
    }
}

function envolverTablas(raiz) {
    for (const table of Array.from(raiz.querySelectorAll('table'))) {
        const wrap = document.createElement('div');
        wrap.className = 'md-table-wrap';
        table.classList.add('md-table');
        table.replaceWith(wrap);
        wrap.appendChild(table);
    }
}

/**
 * Renderiza TODO el markdown en un contenedor DOM usando marked.
 * @param {HTMLElement} contenedor
 * @param {string} markdownTexto
 * @param {{slug?: string}} [opciones] - slug del módulo para resolver imágenes locales
 */
export function llenarTexto(contenedor, markdownTexto, opciones = {}) {
    contenedor.replaceChildren();
    const raiz = document.createElement('div');
    raiz.className = 'md-doc';

    let html = '';
    try {
        html = marked.parse(String(markdownTexto || ''), {
            gfm: true,
            breaks: false,
            async: false,
        });
    } catch (_err) {
        const p = document.createElement('p');
        p.textContent = String(markdownTexto || '');
        raiz.appendChild(p);
    }

    if (html) {
        raiz.innerHTML = html;
        limpiarHtml(raiz);
        arreglarImagenes(raiz, opciones);
        arreglarEnlaces(raiz);
        envolverTablas(raiz);
    }
    contenedor.appendChild(raiz);
}
