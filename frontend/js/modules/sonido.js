/* ===================================================================
   Sonido de UI — espejo de app/adaptadores/sonido.py
   Assets públicos en assets/sonidos/*.wav; nunca tumba la GUI si falla.
   Monocanal: cada efecto corta el anterior y un cooldown corto evita
   ráfagas repetidas del mismo sonido (puntero + teclado sin solaparse).
   =================================================================== */

const ARCHIVOS = {
    ui: 'assets/sonidos/ui.wav',
    confirmar: 'assets/sonidos/confirmar.wav',
    navegar: 'assets/sonidos/navegar.wav',
    error: 'assets/sonidos/error.wav',
    toggle: 'assets/sonidos/toggle.wav',
};

const COOLDOWN_MS = 35;

function ahoraMs() {
    if (typeof performance !== 'undefined' && typeof performance.now === 'function') {
        return performance.now();
    }
    return Date.now();
}

export class ReproductorSonido {
    constructor() {
        this._cache = new Map();
        this._iniciado = false;
        this._actual = null;
        this._ultimo = { nombre: null, ts: 0 };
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
            const audio = this._cache.get(nombre);
            if (!audio) return false;

            const ahora = ahoraMs();
            if (this._ultimo.nombre === nombre && ahora - this._ultimo.ts < COOLDOWN_MS) {
                return false;
            }
            this._ultimo = { nombre, ts: ahora };

            // Canal único: corta el sonido anterior antes de sonar este.
            if (this._actual && this._actual !== audio) {
                try {
                    this._actual.pause();
                    this._actual.currentTime = 0;
                } catch (_err) { /* audio aún no listo */ }
            }
            try {
                audio.pause();
                audio.currentTime = 0;
            } catch (_err) { /* audio aún no listo */ }
            audio.volume = 0.7;
            this._actual = audio;
            const p = audio.play();
            if (p && typeof p.catch === 'function') p.catch(() => {});
            return true;
        } catch (_err) {
            return false;
        }
    }

    detener() {
        if (this._actual) {
            try {
                this._actual.pause();
                this._actual.currentTime = 0;
            } catch (_err) { /* sin audio activo */ }
            this._actual = null;
        }
    }

    cerrar() {
        this.detener();
        this._cache.clear();
        this._iniciado = false;
        this._ultimo = { nombre: null, ts: 0 };
    }
}
