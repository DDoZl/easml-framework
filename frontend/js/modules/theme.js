/* ===================================================================
   Tema red_neon — espejo de app/adaptadores/tk/theme.py
   Constantes hex estables y helpers de escala global de UI.
   =================================================================== */

export const BG = '#0D0F14';
export const BG_CARD = '#232839';
export const BG_PANEL = '#1A1D27';
export const BG_HOVER = '#2B3245';
export const BG_CONSOLA = '#0A0C10';
export const FONDO_CENTRO = '#110C1D';
export const FONDO_BORDE = '#06050B';
export const PANEL_ELEVADO = '#120D1D';
export const BORDE_CIAN = '#1B6B7A';
export const SCROLL_RIEL = '#0D1020';
export const SCROLL_BORDE = '#1E293B';
export const SCROLL_THUMB = '#2B3558';
export const SCROLL_HOVER = '#22D3EE';
export const SCROLL_ARRASTRE = '#A855F7';
export const TEXTO = '#E6EDF3';
export const TEXTO_DIM = '#8B949E';
export const TEXTO_CONSOLA = '#9ECE6A';
export const ACCENT = '#00E5FF';
export const BORDE = '#3A4156';

export const ROJO = '#FF2A6D';
export const AZUL = '#00E5FF';
export const VERDE = '#9ECE6A';
export const AMARILLO = '#FFB454';
export const CYAN = '#00E5FF';
export const MORADO = '#BB9AF7';
export const NARANJA = '#FF9E64';

export const TEXTO_SOBRE_NEON = '#0D0F14';

export const FUENTE = 'JetBrains Mono';

export const ESCALA_MIN = 0.85;
export const ESCALA_MAX = 1.35;

export const COLOR_CIA = {
    Confidencialidad: CYAN,
    Integridad: MORADO,
    Disponibilidad: NARANJA,
};

let _escalaUI = 1.0;

/** Fija el factor global de escala de UI (clamp 0.85–1.35) y lo aplica al CSS. */
export function fijarEscala(valor) {
    let v = Number(valor);
    if (!Number.isFinite(v)) v = 1.0;
    v = Math.round(v * 100) / 100;
    _escalaUI = Math.min(ESCALA_MAX, Math.max(ESCALA_MIN, v));
    document.documentElement.style.setProperty('--escala', String(_escalaUI));
    return _escalaUI;
}

export function escalaUI() {
    return _escalaUI;
}

/** Escala un padding/margen en píxeles según el factor global. */
export function escalar(px) {
    return Math.max(1, Math.round(px * _escalaUI));
}

/** Tamaño de fuente escalado (píxeles). */
export function fuente(size, bold = false) {
    const s = Math.max(1, Math.round(size * _escalaUI));
    return { size: s, bold };
}

export function iconoModulo(nombre) {
    return `modulos/${nombre}.png`;
}

export function iconoCia(cia) {
    return `cia_${String(cia).toLowerCase()}.png`;
}

/** Mezcla dos colores hex (equivalente a _mezclar de main.py). */
export function mezclar(hex1, hex2, t) {
    const c1 = [1, 3, 5].map((i) => parseInt(hex1.slice(i, i + 2), 16));
    const c2 = [1, 3, 5].map((i) => parseInt(hex2.slice(i, i + 2), 16));
    const out = c1.map((a, i) => Math.round(a + (c2[i] - a) * t));
    return `#${out.map((v) => v.toString(16).padStart(2, '0')).join('')}`;
}
