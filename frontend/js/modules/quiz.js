/* ===================================================================
   Quiz de módulos — espejo de app/dominio/quiz.py
   Motor de puntuación + controlador, sin UI ni disco.
   Los desafíos y dificultades llegan del backend (/api/quiz/<slug>).
   =================================================================== */

export const CONFIG_DIFICULTADES = {
    facil: {
        nombre: 'Fácil',
        descripcion: 'Muestra pistas, permite reintentos, sin penalización',
        max_pistas: 999,
        max_intentos: 999,
        penalizacion_fallo: 0,
        puntos_respuesta: 100,
        bonus_sin_pista: 0,
    },
    medio: {
        nombre: 'Medio',
        descripcion: '3 pistas, 2 reintentos, -25 puntos por fallo',
        max_pistas: 3,
        max_intentos: 2,
        penalizacion_fallo: 25,
        puntos_respuesta: 100,
        bonus_sin_pista: 50,
    },
    dificil: {
        nombre: 'Difícil',
        descripcion: 'Sin pistas, 1 intento, -50 puntos por fallo',
        max_pistas: 0,
        max_intentos: 1,
        penalizacion_fallo: 50,
        puntos_respuesta: 100,
        bonus_sin_pista: 100,
    },
};

export class MotorDesafios {
    constructor(dificultades = CONFIG_DIFICULTADES) {
        this.dificultad = 'facil';
        this.dificultades = dificultades || CONFIG_DIFICULTADES;
        this.puntuaciones = [];
        this.puntos_totales = 0;
        this.desafios_completados = 0;
    }

    obtenerConfig() {
        return this.dificultades[this.dificultad] || CONFIG_DIFICULTADES[this.dificultad];
    }

    calcularPuntuacion(pistasUsadas, intentosFallidos, totalPreguntas, correctas) {
        const config = this.obtenerConfig();
        const base = correctas * config.puntos_respuesta;
        const penalizacion = intentosFallidos * config.penalizacion_fallo;
        let bonus = 0;
        if (pistasUsadas === 0 && correctas === totalPreguntas) {
            bonus = config.bonus_sin_pista * correctas;
        }
        return Math.max(0, base - penalizacion + bonus);
    }

    evaluarRespuesta(desafio, respuesta, pistasUsadas) {
        const config = this.obtenerConfig();
        if (respuesta === desafio.respuesta_correcta) {
            return [true, desafio.explicacion];
        }
        if (pistasUsadas < config.max_pistas) {
            return [false, `❌ Incorrecto. Pista: ${desafio.pista}`];
        }
        return [
            false,
            `❌ Incorrecto. La respuesta correcta era: ${desafio.opciones[desafio.respuesta_correcta]}`,
        ];
    }

    guardarResultado(modulo, pistas, fallos, tiempo, puntos, aprobado) {
        this.puntuaciones.push({
            modulo,
            dificultad: this.dificultad,
            pistas_usadas: pistas,
            intentos_fallidos: fallos,
            tiempo_segundos: tiempo,
            puntos,
            aprobado,
        });
        this.puntos_totales += puntos;
        this.desafios_completados += 1;
    }

    resumenGeneral() {
        if (!this.puntuaciones.length) return 'No hay resultados aún.';
        const config = this.obtenerConfig();
        const total = this.puntuaciones.length;
        const aprobados = this.puntuaciones.filter((p) => p.aprobado).length;
        const puntosMax = total * config.puntos_respuesta;
        const lineas = [
            `📊 RESUMEN — Dificultad: ${config.nombre}`,
            `   Desafíos completados: ${total}`,
            `   Aprobados: ${aprobados}/${total} (${total ? Math.floor((aprobados * 100) / total) : 0}%)`,
            `   Puntos totales: ${this.puntos_totales}/${puntosMax}`,
            '',
        ];
        for (const p of this.puntuaciones) {
            const estado = p.aprobado ? '✅' : '❌';
            lineas.push(`   ${estado} ${p.modulo} — ${p.puntos} pts — ${p.tiempo_segundos.toFixed(1)}s`);
        }
        return lineas.join('\n');
    }
}

export class ControladorQuiz {
    constructor(moduloKey, desafios = [], dificultades = CONFIG_DIFICULTADES) {
        this.moduloKey = moduloKey;
        this.motor = new MotorDesafios(dificultades);
        this.desafios = desafios || [];
        this.indice = 0;
        this.correctas = 0;
        this.pistas = 0;
        this.pistasTotal = 0;
        this.fallos = 0;
        this.tiempoInicio = 0;
        this.respondiendo = false;
    }

    iniciar(dificultad) {
        this.motor.dificultad = dificultad;
        this.indice = 0;
        this.correctas = 0;
        this.pistas = 0;
        this.pistasTotal = 0;
        this.fallos = 0;
        this.tiempoInicio = performance.now();
        this.respondiendo = true;
    }

    preguntaActual() {
        if (this.indice >= this.desafios.length) return null;
        return this.desafios[this.indice];
    }

    pistasRestantes() {
        return this.motor.obtenerConfig().max_pistas - this.pistas;
    }

    /** Retorna [correcto, mensaje] o null si no se puede responder. */
    responder(idx) {
        if (!this.respondiendo) return null;
        const d = this.preguntaActual();
        if (!d) return null;
        const [correcto, mensaje] = this.motor.evaluarRespuesta(d, idx, this.pistas);
        if (correcto) this.correctas += 1;
        else this.fallos += 1;
        this.respondiendo = false;
        return [correcto, mensaje];
    }

    pedirPista() {
        const d = this.preguntaActual();
        if (!d || this.pistas >= this.motor.obtenerConfig().max_pistas) return null;
        this.pistas += 1;
        this.pistasTotal += 1;
        return d.pista;
    }

    /** Avanza a la siguiente pregunta. Retorna false si terminó. */
    avanzar() {
        this.indice += 1;
        this.pistas = 0;
        this.respondiendo = true;
        return this.indice < this.desafios.length;
    }

    finalizar() {
        const tiempo = (performance.now() - this.tiempoInicio) / 1000;
        const puntos = this.motor.calcularPuntuacion(
            this.pistas, this.fallos, this.desafios.length, this.correctas,
        );
        const aprobado = this.correctas >= this.desafios.length * 0.6;
        this.motor.guardarResultado(
            this.moduloKey, this.pistas, this.fallos, tiempo, puntos, aprobado,
        );
        return {
            correctas: this.correctas,
            total: this.desafios.length,
            puntos,
            tiempo,
            aprobado,
            pistas_total: this.pistasTotal,
            fallos: this.fallos,
            resumen: this.motor.resumenGeneral(),
        };
    }
}
