/* ===================================================================
   Sonido de UI — espejo de app/adaptadores/sonido.py
   Assets públicos en assets/sonidos/*.wav; nunca tumba la GUI si falla.
   =================================================================== */

const ARCHIVOS = {
    ui: 'assets/sonidos/ui.wav',
    confirmar: 'assets/sonidos/confirmar.wav',
    navegar: 'assets/sonidos/navegar.wav',
    error: 'assets/sonidos/error.wav',
    toggle: 'assets/sonidos/toggle.wav',
};

export class ReproductorSonido {
    constructor() {
        this._cache = new Map();
        this._iniciado = false;
    }

    iniciar() {
        if (this._iniciado) return true;
        try {
            for (const [nombre, ruta] of Object.entries(ARCHIVOS)) {
                const audio = new Audio(`/${ruta}`);
                audio.preload = 'auto';
                this._cache.set(nombre, audio);
            }
            this._iniciado = true;
            return true;
        } catch (_err) {
            return false;
        }
    }

    /** Reproduce un efecto; los fallos de autoplay/dispositivo se ignoran. */
    reproducir(nombre) {
        try {
            if (!this._iniciado) this.iniciar();
            const base = this._cache.get(nombre);
            if (!base) return false;
            const clon = base.cloneNode(true);
            clon.volume = 0.7;
            const p = clon.play();
            if (p && typeof p.catch === 'function') p.catch(() => {});
            return true;
        } catch (_err) {
            return false;
        }
    }

    cerrar() {
        this._cache.clear();
        this._iniciado = false;
    }
}
