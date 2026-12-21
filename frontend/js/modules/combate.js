/* ===================================================================
   Combate por turnos — espejo de app/dominio/combate.py
   La "arena" simulada vive en la API local del módulo (localhost:800X):
   cada ataque ejecuta la defensa real (/defense), cada turno enemigo
   ejecuta la amenaza (/simulate) y parchar restaura (/setup).
   =================================================================== */

export const DEBILIDADES = {
    trojan: 'Ingenuidad: disfrazado, pero firma conocida. ATACAR rinde +5.',
    keylogger: 'Ruido: deja keylog.log. ANALIZAR siempre lo encuentra.',
    steganography: 'Peso: la imagen crece al ocultar. Compara tamaños.',
    backdoor: 'Persistencia: busca .reg/.bat y config C2.',
    dns_tunneling: 'Volumen: miles de consultas raras en el log.',
    fileless: 'Huellas: scripts fileless_sim_*.py residuales.',
    rootkit: 'Lista oculta: process_list.txt no cuadra.',
    supply_chain: 'Hash distinto: verifica dependencias (SCA).',
    ransomware: 'Extensión .locked + nota de rescate. Aísla y restaura.',
    wiper: 'Sin rescate: la única defensa es copia previa (Setup).',
    worm: 'Nodos shareA/B/C: corta la red, limpia uno por lado.',
    cryptominer: 'CPU al 100%: config minero + stats delatan.',
    logic_bomb: 'Condición oculta: marker json + trigger.',
    botnet: 'Manada: muchos nodos, un C2. Filtra el centro.',
};

export const BONUS_DEBILIDAD = new Set(['trojan', 'worm', 'ransomware']);

export class Combate {
    /**
     * @param {string} slug
     * @param {import('./client.js').ModuleClient} client
     * @param {string} [debilidad]
     * @param {() => number} [rng]
     */
    constructor(slug, client, debilidad = '', rng = Math.random) {
        this.slug = slug;
        this.client = client;
        this.debilidad = debilidad || DEBILIDADES[slug] || 'Observa la arena y deduce.';
        this.rng = rng;
        this.enemigoHp = 100;
        this.turno = 0;
        this.analizado = false;
        this.terminado = null; // null | 'victoria' | 'derrota' | 'captura' | 'huida'
        this.bitacora = [];
        this.sanos = 0;
        this.total = 0;
        this.artefactos = 0;
        this._sincronizado = false;
    }

    _estado() {
        // (sanos, total_heroe, artefactos): los artefactos caen al héroe.
        return {
            sanos: this.sanos,
            total: this.total + this.artefactos,
            artefactos: this.artefactos,
        };
    }

    get heroeHp() {
        const { sanos, total } = this._estado();
        return total ? Math.round((sanos / total) * 100) : 0;
    }

    _registrar(linea) {
        this.bitacora.push(linea);
    }

    _sincronizarEstado(res) {
        if (!res) return;
        if (typeof res.sanos === 'number') this.sanos = res.sanos;
        if (typeof res.total === 'number') this.total = res.total;
        if (typeof res.artefactos === 'number') this.artefactos = res.artefactos;
        this._sincronizado = true;
    }

    async _sincronizar() {
        const st = await this.client.getStatus();
        this._sincronizarEstado(st);
        return st;
    }

    /** La amenaza emerge en la arena: setup + simulate inicial. */
    async emerger() {
        this._sincronizarEstado(await this.client.setup());
        this._sincronizarEstado(await this.client.simulate());
    }

    telemetria() {
        const { sanos, total, artefactos } = this._estado();
        const ruido = Math.min(100, this.turno * 15 + Math.floor(Math.max(0, 100 - this.enemigoHp) / 4));
        return {
            archivos: total - sanos,
            total,
            artefactos,
            persistencia: this.enemigoHp > 20 && this.turno >= 1,
            ruido,
            turno: this.turno,
        };
    }

    /** Ejecuta la defensa real (/defense). Daño 25 si restaura, 5 si no. */
    async atacar() {
        if (!this._sincronizado) {
            try {
                await this._sincronizar();
            } catch (_err) {
                // Sin estado previo: la defensa igual se intenta abajo.
            }
        }
        const antes = this._estado();
        let ok = false;
        try {
            const res = await this.client.defense({ clean: false });
            ok = true;
            this._sincronizarEstado(res);
        } catch (_err) {
            ok = false;
        }
        const despues = this._estado();
        const mejora = (despues.sanos - antes.sanos) + (antes.artefactos - despues.artefactos);
        let dano = ok && mejora > 0 ? 25 : 5;
        if (BONUS_DEBILIDAD.has(this.slug) && this.analizado) dano += 5;
        this.enemigoHp = Math.max(0, this.enemigoHp - dano);
        const restauracion = mejora > 0 ? `restauró ${mejora} archivos` : 'sin restauración';
        this._registrar(`[ATACAR] Defensa ${restauracion}: -${dano} HP.`);
        this._chequearFin();
        return dano;
    }

    /** Escanea la arena y revela la debilidad. */
    analizar() {
        const { sanos, total } = this._estado();
        let bonus = '';
        if (!this.analizado) {
            this.analizado = true;
            bonus = ' (próximo ATACAR +5 si explotas su debilidad)';
        }
        const pista = this.debilidad || DEBILIDADES[this.slug] || 'Observa la arena y deduce.';
        const texto = `[ANALIZAR] Integridad ${sanos}/${total}. Debilidad: ${pista}${bonus}`;
        this._registrar(texto);
        this._chequearFin();
        return texto;
    }

    /** Re-despliega samples sanos (/setup). Cura héroe, -10 al enemigo. */
    async parchar() {
        try {
            this._sincronizarEstado(await this.client.setup());
        } catch (_err) {
            // Si la API no responde, la arena queda como estaba.
        }
        this.enemigoHp = Math.max(0, this.enemigoHp - 10);
        this._registrar('[PARCHEAR] Arena restaurada desde samples: -10 HP rival.');
        this._chequearFin();
        return this.heroeHp;
    }

    /** Solo con rival <20% HP y héroe >=50%. Éxito 70%. */
    capturar() {
        if (this.enemigoHp >= 20 || this.heroeHp < 50) {
            this._registrar('[CAPTURAR] Falló: debilítalo bajo 20% y mantén tu integridad sobre 50%.');
            return false;
        }
        const exito = this.rng() < 0.70;
        if (exito) {
            this.terminado = 'captura';
            this._registrar('[CAPTURAR] Purificado: el bicho se une como SOMBRA.');
        } else {
            this._registrar('[CAPTURAR] Se resistió... sigue debilitándolo.');
            this._chequearFin();
        }
        return exito;
    }

    /** El bicho contraataca con su script simulado (/simulate). */
    async turnoEnemigo() {
        if (this.terminado) return;
        this.turno += 1;
        try {
            this._sincronizarEstado(await this.client.simulate());
        } catch (_err) {
            // Sin respuesta de la API: el turno avanza igual.
        }
        this._registrar(`[TURNO ${this.turno}] El bicho ataca la arena...`);
        if (this.heroeHp <= 0) {
            this.terminado = 'derrota';
            this._registrar('[DERROTA] Arena totalmente corrupta. Resetea y reintenta.');
        }
    }

    _chequearFin() {
        if (this.terminado) return;
        if (this.enemigoHp <= 0) {
            this.terminado = 'victoria';
            this._registrar('[VICTORIA] Bicho neutralizado. Reclama tu minijefe en JUEGO.');
        }
    }
}
