/* ===================================================================
   CyberScrollbar — espejo web de app/adaptadores/tk/scrollbar.py
   Riel oscuro con borde sutil y thumb proporcional arrastrable que
   cambia de color en hover/arrastre y se oculta si todo cabe.
   La rueda se enlaza por widget (viewport/riel), nunca de forma global.
   =================================================================== */

const ANCHO = 14;
const THUMB_MIN = 28;

function clamp(v, min = 0, max = 1) {
    return Math.min(max, Math.max(min, v));
}

export class CyberScroll {
    constructor({ className = '' } = {}) {
        this.el = document.createElement('div');
        this.el.className = `cyber-scroll ${className}`.trim();

        this.viewport = document.createElement('div');
        this.viewport.className = 'cyber-viewport';

        this.rail = document.createElement('div');
        this.rail.className = 'cyber-rail';

        this.thumb = document.createElement('div');
        this.thumb.className = 'cyber-thumb oculto-thumb';
        this.rail.appendChild(this.thumb);

        this.el.append(this.viewport, this.rail);

        this._arrastrando = false;
        this._dragOffset = 0;

        this.viewport.addEventListener('scroll', () => this._sync(), { passive: true });

        this.rail.addEventListener('pointerdown', (e) => this._alPress(e));
        this.rail.addEventListener('pointermove', (e) => this._alMotion(e));
        this.rail.addEventListener('pointerup', (e) => this._alRelease(e));
        this.rail.addEventListener('pointercancel', (e) => this._alRelease(e));
        this.rail.addEventListener('wheel', (e) => this._alWheel(e), { passive: false });

        if (typeof ResizeObserver !== 'undefined') {
            this._ro = new ResizeObserver(() => this._sync());
            this._ro.observe(this.el);
            this._ro.observe(this.viewport);
        }
        if (typeof MutationObserver !== 'undefined') {
            this._mo = new MutationObserver(() => this._sync());
            this._mo.observe(this.viewport, {
                childList: true,
                subtree: true,
                characterData: true,
            });
        }
    }

    /** Añade contenido al viewport. */
    append(child) {
        this.viewport.appendChild(child);
        this.update();
    }

    replaceChildren(...children) {
        this.viewport.replaceChildren(...children);
        this.update();
    }

    clear() {
        this.viewport.replaceChildren();
        this.update();
    }

    update() {
        this._sync();
    }

    scrollToTop() {
        this.viewport.scrollTop = 0;
        this._sync();
    }

    scrollToBottom() {
        this.viewport.scrollTop = this.viewport.scrollHeight;
        this._sync();
    }

    _metricas() {
        const scrollHeight = Math.max(1, this.viewport.scrollHeight);
        const clientHeight = Math.max(1, this.viewport.clientHeight);
        const visible = clamp(clientHeight / scrollHeight);
        const railHeight = Math.max(4, this.rail.clientHeight || 0);
        const track = Math.max(1, railHeight - 2);
        return { scrollHeight, clientHeight, visible, track };
    }

    _geometria() {
        const { visible, track } = this._metricas();
        const largo = visible >= 0.999
            ? track
            : Math.max(Math.min(THUMB_MIN, track), visible * track);
        const maxTop = Math.max(0, track - largo);
        const scrollMax = Math.max(1e-9, this.viewport.scrollHeight - this.viewport.clientHeight);
        const topRel = clamp((this.viewport.scrollTop / scrollMax) * maxTop, 0, maxTop);
        return { top: 1 + topRel, largo, maxTop, visible, track };
    }

    _sync() {
        const { visible } = this._metricas();
        if (this.rail.clientHeight < 3) return;
        if (visible >= 0.999) {
            this.thumb.classList.add('oculto-thumb');
            return;
        }
        this.thumb.classList.remove('oculto-thumb');
        const { top, largo } = this._geometria();
        this.thumb.style.top = `${top}px`;
        this.thumb.style.height = `${largo}px`;
    }

    _moverATop(topRel) {
        const { maxTop } = this._geometria();
        if (maxTop <= 0) return;
        const scrollMax = Math.max(0, this.viewport.scrollHeight - this.viewport.clientHeight);
        const fraccion = clamp(topRel / maxTop);
        this.viewport.scrollTop = fraccion * scrollMax;
        this._sync();
    }

    _alPress(e) {
        if (this._metricas().visible >= 0.999) return;
        e.preventDefault();
        const rect = this.rail.getBoundingClientRect();
        const y = e.clientY - rect.top;
        const { top, largo, maxTop } = this._geometria();
        this._arrastrando = true;
        this.thumb.classList.add('arrastrando');
        if (y >= top && y <= top + largo) {
            this._dragOffset = y - top;
        } else {
            this._moverATop(clamp(y - 1 - largo / 2, 0, maxTop));
            const g = this._geometria();
            this._dragOffset = y - g.top;
        }
        try {
            this.rail.setPointerCapture(e.pointerId);
        } catch (_err) { /* sin captura */ }
    }

    _alMotion(e) {
        if (!this._arrastrando) return;
        const rect = this.rail.getBoundingClientRect();
        const y = e.clientY - rect.top;
        const { maxTop } = this._geometria();
        this._moverATop(clamp(y - this._dragOffset - 1, 0, maxTop));
    }

    _alRelease(e) {
        this._arrastrando = false;
        this.thumb.classList.remove('arrastrando');
        try {
            if (e && e.pointerId !== undefined) this.rail.releasePointerCapture(e.pointerId);
        } catch (_err) { /* ya liberado */ }
    }

    _alWheel(e) {
        if (this._metricas().visible >= 0.999) return;
        e.preventDefault();
        const delta = e.deltaY;
        if (!delta) return;
        const scrollMax = Math.max(0, this.viewport.scrollHeight - this.viewport.clientHeight);
        const dir = delta > 0 ? 1 : -1;
        this.viewport.scrollTop = clamp(
            this.viewport.scrollTop + dir * 0.1 * scrollMax,
            0,
            scrollMax,
        );
        this._sync();
    }
}

export { ANCHO as SCROLL_ANCHO };
