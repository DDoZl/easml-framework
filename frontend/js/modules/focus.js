/* ===================================================================
   Foco de menús — espejo del sistema de foco de tk/main.py
   `activeIndex` único compartido entre hover y teclado:
   ↑↓ / W S / Tab mueven, Enter/Space activan, Escape retrocede.
   La pintura de estados vive en CSS (.e-foco / foco-activo).
   El hover no roba foco (solo cambia la selección y suena "navegar").
   =================================================================== */

export class FocusManager {
    /**
     * @param {object} opts
     * @param {() => boolean} opts.animacionesActivas
     * @param {() => void} opts.onEscape
     * @param {(nombre: string) => void} opts.tocarSonido
     */
    constructor({ animacionesActivas, onEscape, tocarSonido } = {}) {
        this.items = [];
        this.active = 0;
        this.habilitado = false;
        this.animacionesActivas = animacionesActivas || (() => true);
        this.onEscape = onEscape || (() => {});
        this.tocarSonido = tocarSonido || (() => {});

        document.addEventListener('keydown', (e) => this._onKey(e));
    }

    /**
     * Registra un item de foco a partir de botonFoco().
     * Los listeners de hover/click se enlazan una sola vez.
     */
    registrar(item) {
        const el = item.el;
        el.addEventListener('mouseenter', () => {
            if (!this.habilitado) return;
            const idx = this.items.indexOf(item);
            if (idx < 0 || idx === this.active) return;
            this._fijar(idx, false);
            this.tocarSonido('navegar');
        });
        el.addEventListener('click', () => {
            if (this.habilitado) {
                const idx = this.items.indexOf(item);
                if (idx >= 0) this._fijar(idx, false);
                this.tocarSonido('confirmar');
            }
            if (typeof item.onClick === 'function') item.onClick();
        });
        return item;
    }

    /** Habilita un grupo de items (portada o página de modal) con foco inicial. */
    usar(items, idx = 0) {
        this.items = items;
        this._aplicarTransiciones(items);
        this.habilitado = items.length > 0;
        if (this.habilitado) {
            this.active = -1;
            this._fijar(idx, true);
        }
    }

    desactivar() {
        this.habilitado = false;
        this.items = [];
    }

    _aplicarTransiciones(items) {
        const animar = Boolean(this.animacionesActivas());
        for (const item of items) {
            const secundario = !item.principal && !item.danger;
            item.el.classList.toggle('transicion', animar && secundario);
        }
    }

    /** Fija el foco en idx y pinta todos los botones (pintar_activa). */
    _fijar(idx, focus = true) {
        if (!this.items.length) return;
        const n = this.items.length;
        const nuevo = ((idx % n) + n) % n;
        this.active = nuevo;
        for (let i = 0; i < n; i += 1) {
            this.items[i].el.classList.toggle('foco-activo', i === nuevo);
        }
        if (focus) {
            const el = this.items[nuevo].el;
            try { el.focus({ preventScroll: true }); } catch (_err) { el.focus(); }
        }
    }

    /** Mueve el foco (teclado) y suena "navegar" si cambió. */
    mover(direccion, silenciar = false) {
        if (!this.habilitado || !this.items.length) return;
        const anterior = this.active;
        this._fijar(anterior + direccion, true);
        if (anterior !== this.active && !silenciar) this.tocarSonido('navegar');
    }

    /** Activa el botón con foco (Enter / Space). */
    aceptar() {
        if (!this.habilitado || !this.items.length) return;
        const item = this.items[this.active];
        if (!item) return;
        this.tocarSonido('confirmar');
        if (typeof item.onClick === 'function') item.onClick();
    }

    _onKey(e) {
        if (!this.habilitado || !this.items.length) return;
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        const tag = (document.activeElement && document.activeElement.tagName || '').toLowerCase();
        if (tag === 'input' || tag === 'textarea' || tag === 'select') return;

        const key = e.key;
        const repetido = Boolean(e.repeat);
        if (key === 'ArrowUp' || key === 'w' || key === 'W') {
            e.preventDefault();
            this.mover(-1, repetido);
        } else if (key === 'ArrowDown' || key === 's' || key === 'S') {
            e.preventDefault();
            this.mover(1, repetido);
        } else if (key === 'Tab') {
            e.preventDefault();
            this.mover(e.shiftKey ? -1 : 1, repetido);
        } else if (key === 'Enter' || key === ' ' || key === 'Spacebar') {
            e.preventDefault();
            if (!repetido) this.aceptar();
        } else if (key === 'Escape') {
            e.preventDefault();
            if (!repetido) this.onEscape();
        }
    }
}
