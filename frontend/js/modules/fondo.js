/* ===================================================================
   Fondo de la portada — espejo web de app/adaptadores/tk/fondo.py
   Viñeta radial + grilla técnica con cruces + HUD lateral apagado
   (brackets, telemetría, bloque hex, nodos de red), todo renderizado
   en un <canvas> y re-renderizado con debounce de 140 ms al cambiar
   de tamaño (equivalente a <Configure> en EasmlBgCanvas).
   =================================================================== */

import * as T from './theme.js';

const DEBOUNCE_MS = 140;
const PASO_GRILLA = 48;

function rgba(hex, alpha) {
    const r = parseInt(hex.slice(1, 3), 16);
    const g = parseInt(hex.slice(3, 5), 16);
    const b = parseInt(hex.slice(5, 7), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

/** PRNG determinista (semilla fija: el HUD no baila entre resizes). */
function rngSemilla(seed) {
    let a = seed >>> 0;
    return () => {
        a |= 0;
        a = (a + 0x6D2B79F5) | 0;
        let t = Math.imul(a ^ (a >>> 15), 1 | a);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}

function dibujarFondo(ctx, ancho, alto) {
    // 1) Viñeta radial: centro FONDO_CENTRO -> bordes FONDO_BORDE.
    const cx = ancho / 2;
    const cy = alto / 2;
    const radio = Math.max(cx, cy) * 1.05;
    const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, radio);
    grad.addColorStop(0, T.FONDO_CENTRO);
    grad.addColorStop(1, T.FONDO_BORDE);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, ancho, alto);

    // 2) Capa HUD: grilla, marcos, brackets, telemetría y nodos.
    ctx.save();

    // Grilla técnica + cruces en las intersecciones.
    ctx.lineWidth = 1;
    for (let x = PASO_GRILLA; x < ancho; x += PASO_GRILLA) {
        ctx.strokeStyle = rgba(T.CYAN, 14 / 255);
        ctx.beginPath();
        ctx.moveTo(x + 0.5, 0);
        ctx.lineTo(x + 0.5, alto);
        ctx.stroke();
        for (let y = PASO_GRILLA; y < alto; y += PASO_GRILLA) {
            ctx.strokeStyle = rgba(T.CYAN, 26 / 255);
            ctx.beginPath();
            ctx.moveTo(x - 5 + 0.5, y + 0.5);
            ctx.lineTo(x + 5 + 0.5, y + 0.5);
            ctx.moveTo(x + 0.5, y - 5 + 0.5);
            ctx.lineTo(x + 0.5, y + 5 + 0.5);
            ctx.stroke();
        }
    }
    ctx.strokeStyle = rgba(T.CYAN, 14 / 255);
    for (let y = PASO_GRILLA; y < alto; y += PASO_GRILLA) {
        ctx.beginPath();
        ctx.moveTo(0, y + 0.5);
        ctx.lineTo(ancho, y + 0.5);
        ctx.stroke();
    }

    // Marco exterior morado + borde interior cian tenue.
    ctx.strokeStyle = rgba(T.MORADO, 190 / 255);
    ctx.lineWidth = 2;
    ctx.strokeRect(10, 10, ancho - 20, alto - 20);
    ctx.strokeStyle = rgba(T.CYAN, 70 / 255);
    ctx.lineWidth = 1;
    ctx.strokeRect(16.5, 16.5, ancho - 33, alto - 33);

    // Brackets de esquina interiores.
    const m = 28;
    const brazo = 26;
    ctx.strokeStyle = rgba(T.MORADO, 170 / 255);
    ctx.lineWidth = 2;
    const esquinas = [
        [m, m, 1, 1],
        [ancho - m, m, -1, 1],
        [m, alto - m, 1, -1],
        [ancho - m, alto - m, -1, -1],
    ];
    for (const [x, y, sx, sy] of esquinas) {
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + brazo * sx, y);
        ctx.moveTo(x, y);
        ctx.lineTo(x, y + brazo * sy);
        ctx.stroke();
    }

    // Telemetría apagada (abajo a la izquierda).
    ctx.textBaseline = 'alphabetic';
    ctx.font = '12px "JetBrains Mono", "Cascadia Mono", Consolas, "Courier New", monospace';
    ctx.fillStyle = rgba(T.TEXTO_DIM, 190 / 255);
    ctx.fillText('SANDBOX // ISOLATED', 28, alto - 96);
    ctx.fillStyle = rgba(T.CYAN, 140 / 255);
    ctx.fillText('0x7FFF', 28, alto - 76);
    ctx.fillStyle = rgba(T.TEXTO_DIM, 160 / 255);
    ctx.fillText('ENV_DIR: /directorio_pruebas/', 28, alto - 56);

    // Bloque hex (arriba a la izquierda), semilla fija.
    ctx.font = '10px "JetBrains Mono", "Cascadia Mono", Consolas, "Courier New", monospace';
    const rng = rngSemilla(1337);
    const nLineas = ancho >= 1100 ? 7 : 4;
    for (let i = 0; i < nLineas; i += 1) {
        const bytes = [];
        for (let b = 0; b < 8; b += 1) {
            bytes.push(Math.floor(rng() * 256).toString(16).toUpperCase().padStart(2, '0'));
        }
        const cabecera = Math.floor(rng() * 0x10000).toString(16).toUpperCase().padStart(4, '0');
        ctx.fillStyle = rgba(T.CYAN, 95 / 255);
        ctx.fillText(`0x${cabecera}  ${bytes.join(' ')}`, 28, 34 + i * 16);
    }

    // Red de nodos a la derecha: safe area (no se dibuja en ventanas angostas).
    if (ancho >= 1100) {
        const nodos = [
            [0.80, 0.20], [0.89, 0.28], [0.83, 0.40], [0.93, 0.47],
            [0.81, 0.57], [0.91, 0.66], [0.85, 0.79],
        ];
        const pts = nodos.map(([fx, fy]) => [Math.round(fx * ancho), Math.round(fy * alto)]);
        const enlaces = [[0, 1], [0, 2], [1, 3], [2, 3], [2, 4], [3, 4], [3, 5], [4, 6], [5, 6], [1, 2]];
        ctx.lineWidth = 1;
        for (const [a, b] of enlaces) {
            ctx.strokeStyle = rgba((a + b) % 2 ? T.CYAN : T.MORADO, 110 / 255);
            ctx.beginPath();
            ctx.moveTo(pts[a][0], pts[a][1]);
            ctx.lineTo(pts[b][0], pts[b][1]);
            ctx.stroke();
        }
        for (let i = 0; i < pts.length; i += 1) {
            const [x, y] = pts[i];
            const color = i % 2 ? T.MORADO : T.CYAN;
            ctx.beginPath();
            ctx.arc(x, y, 7, 0, Math.PI * 2);
            ctx.fillStyle = rgba(color, 150 / 255);
            ctx.fill();
            ctx.lineWidth = 1;
            ctx.strokeStyle = rgba(color, 200 / 255);
            ctx.stroke();
        }
    }
    ctx.restore();

    // 3) Fade central: alfa radial (218 -> 26) con tinte PANEL_ELEVADO.
    const gradFade = ctx.createRadialGradient(cx, cy, 0, cx, cy, radio);
    gradFade.addColorStop(0, rgba(T.PANEL_ELEVADO, 218 / 255));
    gradFade.addColorStop(1, rgba(T.PANEL_ELEVADO, 26 / 255));
    ctx.fillStyle = gradFade;
    ctx.fillRect(0, 0, ancho, alto);
}

export class FondoCanvas {
    constructor(canvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this._job = null;
        this._tam = [0, 0];
        this._alRedimensionar = () => this._programar();
        window.addEventListener('resize', this._alRedimensionar);
        this._programar();
    }

    /** Repinta de inmediato (sin esperar el debounce). */
    redibujar() {
        if (this._job) {
            clearTimeout(this._job);
            this._job = null;
        }
        this._redibujar();
    }

    _programar() {
        if (this._job) clearTimeout(this._job);
        this._job = setTimeout(() => {
            this._job = null;
            this._redibujar();
        }, DEBOUNCE_MS);
    }

    _redibujar() {
        const ancho = Math.max(2, Math.floor(this.canvas.clientWidth || window.innerWidth));
        const alto = Math.max(2, Math.floor(this.canvas.clientHeight || window.innerHeight));
        if (ancho === this._tam[0] && alto === this._tam[1] && this._pintado) return;
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const w = Math.round(ancho * dpr);
        const h = Math.round(alto * dpr);
        if (this.canvas.width !== w || this.canvas.height !== h) {
            this.canvas.width = w;
            this.canvas.height = h;
        }
        this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        dibujarFondo(this.ctx, ancho, alto);
        this._tam = [ancho, alto];
        this._pintado = true;
    }

    destruir() {
        if (this._job) clearTimeout(this._job);
        window.removeEventListener('resize', this._alRedimensionar);
        this._job = null;
    }
}
