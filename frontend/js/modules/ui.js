/* ===================================================================
   Helpers DOM — equivalentes a los builders de app/adaptadores/tk/views.py
   =================================================================== */

import * as T from './theme.js';

/**
 * Crea un elemento DOM. `props` admite class, text, style (objeto),
 * dataset, on (mapa de eventos) y atributos/Propiedades del nodo.
 */
export function h(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
        if (v === undefined || v === null || v === false) continue;
        if (k === 'class') node.className = v;
        else if (k === 'text') node.textContent = v;
        else if (k === 'style' && typeof v === 'object') {
            for (const [sk, sv] of Object.entries(v)) {
                if (sv === undefined || sv === null) continue;
                if (sk.startsWith('--')) node.style.setProperty(sk, sv);
                else node.style[sk] = sv;
            }
        } else if (k === 'dataset') Object.assign(node.dataset, v);
        else if (k === 'on' && typeof v === 'object') {
            for (const [ev, fn] of Object.entries(v)) node.addEventListener(ev, fn);
        } else if (k in node && typeof v !== 'object' && k !== 'list') {
            try { node[k] = v; } catch (_err) { node.setAttribute(k, v); }
        } else {
            node.setAttribute(k, v === true ? '' : v);
        }
    }
    for (const child of children.flat()) {
        if (child === undefined || child === null || child === false) continue;
        if (typeof child === 'string' || typeof child === 'number') {
            node.appendChild(document.createTextNode(String(child)));
        } else {
            node.appendChild(child);
        }
    }
    return node;
}

/** views.etiqueta: label con fuente/color/negrita/wraplength. */
export function etiqueta(texto, {
    fg, bg, size = 12, bold = false, wrap = false, className = '', style = {},
} = {}) {
    const clases = ['e-label', `fs-${size}`];
    if (bold) clases.push('bold');
    if (wrap) clases.push('e-wrap');
    if (className) clases.push(className);
    const st = { ...style };
    if (fg) st.color = fg;
    if (bg) st.background = bg;
    return h('div', { class: clases.join(' '), text: texto, style: st });
}

/** views.tarjeta: tarjeta BG_CARD con borde. */
export function tarjeta(...children) {
    return h('div', { class: 'e-card' }, ...children);
}

/** views.titulo: título de vista (20 bold TEXTO). */
export function titulo(texto) {
    return h('div', { class: 'e-title', text: texto });
}

/** views.boton: botón plano fg/bg (hover BG_HOVER/TEXTO vía CSS). */
export function boton(texto, onClick, {
    fg = T.TEXTO, bg = T.BG_PANEL, className = '', disabled = false, title,
} = {}) {
    const b = h('button', {
        type: 'button',
        class: `e-btn ${className}`.trim(),
        text: texto,
        title,
        disabled,
        style: { color: fg, background: bg },
    });
    if (onClick) {
        b.addEventListener('click', (ev) => onClick(ev));
    }
    return b;
}

/** Crea un botón con foco propio (portada / modales): sin clase .e-btn. */
export function botonFoco({ texto, principal = false, danger = false, className = '', onClick, title }) {
    const clases = ['e-foco', className].filter(Boolean).join(' ');
    const b = h('button', {
        type: 'button',
        class: clases,
        text: texto,
        title,
        dataset: {
            principal: principal ? '1' : '0',
            danger: danger ? '1' : '0',
        },
    });
    if (principal) b.dataset.principal = '1';
    return { el: b, principal, danger, onClick: onClick || (() => {}) };
}

/** Fila flexible con etiqueta a la izquierda y botón(es) a la derecha. */
export function filaEntre(izquierda, ...derecha) {
    return h('div', { class: 'e-row-between' }, izquierda, ...derecha);
}

/** Sustituye el contenido de un nodo. */
export function limpiar(nodo) {
    nodo.replaceChildren();
}
