/* ===================================================================
   Progreso de campaña — espejo de app/dominio/progreso.py (schema v1)
   Se mantienen los nombres snake_case del contrato JSON.
   =================================================================== */

export function progresoPorDefecto() {
    return {
        version: 1,
        escenas: {},
        minijefe: {},
        megajefe: {},
        sombra: [],
        panteon: {},
        dlc: false,
        anim: true,
        sonido: true,
        ui_scale: 1.0,
        pantalla_completa: false,
        penalizacion: 0,
    };
}

export class ProgresoCampania {
    constructor(data = null) {
        Object.assign(this, progresoPorDefecto());
        this.desdeDict(data);
    }

    desdeDict(data) {
        if (!data || typeof data !== 'object') return this;
        const campos = [
            'escenas', 'minijefe', 'megajefe', 'sombra', 'panteon',
            'dlc', 'anim', 'sonido', 'ui_scale', 'pantalla_completa',
            'penalizacion', 'version',
        ];
        for (const campo of campos) {
            if (campo in data) {
                this[campo] = data[campo];
            }
        }
        // Normaliza tipos mínimos del contrato v1.
        if (!this.escenas || typeof this.escenas !== 'object') this.escenas = {};
        if (!this.minijefe || typeof this.minijefe !== 'object') this.minijefe = {};
        if (!this.megajefe || typeof this.megajefe !== 'object') this.megajefe = {};
        if (!Array.isArray(this.sombra)) this.sombra = [];
        if (!this.panteon || typeof this.panteon !== 'object') this.panteon = {};
        const esc = Number(this.ui_scale);
        this.ui_scale = Number.isFinite(esc) ? esc : 1.0;
        return this;
    }

    aDict() {
        return {
            version: this.version,
            escenas: this.escenas,
            minijefe: this.minijefe,
            megajefe: this.megajefe,
            sombra: this.sombra,
            panteon: this.panteon,
            dlc: this.dlc,
            anim: this.anim,
            sonido: this.sonido,
            ui_scale: this.ui_scale,
            pantalla_completa: this.pantalla_completa,
            penalizacion: this.penalizacion,
        };
    }

    marcarEscena(slug, escena) {
        const hechas = new Set(this.escenas[slug] || []);
        hechas.add(escena);
        this.escenas[slug] = Array.from(hechas).sort();
    }

    /**
     * Registra el minijefe (quiz). Retorna true si el 100% es nuevo.
     * Mismo orden de argumentos que el dominio Python.
     */
    registrarMinijefe(slug, aprobado, pistas, fallos, correctas, total) {
        const cien = Boolean(
            aprobado && pistas === 0 && fallos === 0 && total > 0 && correctas === total,
        );
        const anterior = this.minijefe[slug] || {};
        this.minijefe[slug] = {
            ok: Boolean(anterior.ok || aprobado),
            cien: Boolean(anterior.cien || cien),
        };
        if (cien && !this.sombra.includes(slug)) {
            this.sombra.push(slug);
        }
        return cien && !anterior.cien;
    }

    registrarMegajefe(mundo) {
        this.megajefe[mundo] = true;
    }

    porcentajeMundo(slugsMundo) {
        if (!slugsMundo || !slugsMundo.length) return 0;
        const ok = slugsMundo.filter((s) => this.minijefe[s]?.ok).length;
        return Math.round((ok / slugsMundo.length) * 100);
    }

    siguienteCapitulo(campana) {
        for (const slug of campana) {
            if (!this.minijefe[slug]?.ok) return slug;
        }
        return campana[campana.length - 1];
    }
}
