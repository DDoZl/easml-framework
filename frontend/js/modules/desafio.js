/* ===================================================================
   Diálogo de desafío (quiz) — espejo web de app/adaptadores/tk/desafio.py
   Modal sobre ControladorQuiz; los desafíos y dificultades llegan del
   backend (/api/quiz/<slug>). Presentación pura: sin reglas de negocio.
   =================================================================== */

import * as T from './theme.js';
import { h } from './ui.js';
import { ControladorQuiz, CONFIG_DIFICULTADES } from './quiz.js';

const DEMORA_AVANCE_MS = 2000;

/**
 * Abre el diálogo de desafío (modal) y devuelve una función para cerrarlo.
 *
 * @param {object} opts
 * @param {string} opts.slug
 * @param {Array} opts.desafios
 * @param {object} [opts.dificultades]
 * @param {string|null} [opts.dificultadFija]
 * @param {(slug: string, datos: object) => void} [opts.onFinalizar]
 * @param {() => void} [opts.onCerrar]
 */
export function abrirDesafio({
    slug,
    desafios = [],
    dificultades = CONFIG_DIFICULTADES,
    dificultadFija = null,
    onFinalizar = null,
    onCerrar = null,
}) {
    const difs = dificultades && Object.keys(dificultades).length
        ? dificultades
        : CONFIG_DIFICULTADES;
    const ctrl = new ControladorQuiz(slug, desafios, difs);
    const dificultad = { valor: dificultadFija || 'facil' };
    let timer = null;
    let cerrado = false;
    let finalizado = false;

    const root = h('div', { class: 'quiz-root' });
    const ventana = h('div', {
        class: 'quiz-ventana',
        role: 'dialog',
        'aria-modal': 'true',
        'aria-label': `Desafío — ${slug}`,
    });

    const info = h('div', { class: 'quiz-info' });
    const area = h('div', { class: 'quiz-area' });
    const resultado = h('div', { class: 'quiz-resultado' });
    const barra = h('div', { class: 'quiz-barra' });
    const barraFill = h('div', { class: 'quiz-barra-fill' });
    barra.appendChild(barraFill);
    const cerrarWrap = h('div', { class: 'quiz-cerrar-wrap' });

    function cerrar() {
        if (cerrado) return;
        cerrado = true;
        if (timer) {
            clearTimeout(timer);
            timer = null;
        }
        document.removeEventListener('keydown', onKey, true);
        root.remove();
        if (onCerrar) onCerrar();
    }

    const btnX = h('button', {
        type: 'button',
        class: 'quiz-x',
        text: '✕',
        title: 'Cerrar',
        'aria-label': 'Cerrar desafío',
        on: { click: cerrar },
    });
    const cabecera = h('div', { class: 'quiz-head' },
        h('div', { class: 'quiz-titulo', text: `DESAFÍO: ${slug}` }),
        btnX,
    );
    ventana.append(cabecera, info, area, resultado, barra, cerrarWrap);
    root.appendChild(ventana);

    // Escape cierra el diálogo (como el título de la ventana Toplevel).
    const onKey = (e) => {
        if (e.key === 'Escape') {
            e.preventDefault();
            e.stopPropagation();
            cerrar();
        }
    };
    document.addEventListener('keydown', onKey, true);
    // Bloquea la rueda sobre el overlay (el área del quiz tiene su scroll).
    root.addEventListener('wheel', (e) => {
        if (!area.contains(e.target)) e.preventDefault();
    }, { passive: false });

    function refrescarBarra() {
        const pct = ctrl.desafios.length
            ? (ctrl.indice / ctrl.desafios.length) * 100
            : 0;
        barraFill.style.width = `${pct}%`;
        barraFill.classList.remove('aprobado');
    }

    function agregarBotonCerrar() {
        cerrarWrap.replaceChildren(h('button', {
            type: 'button',
            class: 'quiz-cerrar',
            text: 'Cerrar',
            on: { click: cerrar },
        }));
    }

    // ── Selector de dificultad ────────────────────────────────────────
    function mostrarSelector() {
        area.replaceChildren();
        resultado.textContent = 'Selecciona la dificultad:';
        resultado.style.color = T.TEXTO;
        for (const [clave, cfg] of Object.entries(difs)) {
            const radio = h('input', {
                type: 'radio',
                name: `quiz-dif-${slug}`,
                value: clave,
                class: 'quiz-radio',
                checked: clave === dificultad.valor,
                on: {
                    change: () => {
                        if (radio.checked) dificultad.valor = clave;
                    },
                },
            });
            const fila = h('label', { class: 'quiz-fila-dificultad' },
                radio,
                h('span', {
                    class: 'quiz-radio-label',
                    text: `${cfg.nombre}  —  ${cfg.descripcion}`,
                }),
            );
            area.appendChild(fila);
        }
        area.appendChild(h('div', { style: { display: 'flex', justifyContent: 'center' } },
            h('button', {
                type: 'button',
                class: 'quiz-comenzar',
                text: 'Comenzar',
                on: { click: iniciar },
            }),
        ));
        refrescarBarra();
    }

    function iniciar() {
        ctrl.iniciar(dificultad.valor);
        mostrarPregunta();
    }

    // ── Pregunta ──────────────────────────────────────────────────────
    let pistaWrap = null;

    function pintarPista() {
        if (!pistaWrap) return;
        pistaWrap.replaceChildren();
        const restantes = ctrl.pistasRestantes();
        if (restantes <= 0) {
            pistaWrap.appendChild(h('div', {
                class: 'quiz-pista-agotada',
                text: '[PISTA] Agotada',
            }));
        } else {
            pistaWrap.appendChild(h('button', {
                type: 'button',
                class: 'quiz-pista',
                text: `[PISTA] Pedir pista (${restantes} restantes)`,
                on: { click: pedirPista },
            }));
        }
    }

    function mostrarPregunta() {
        const d = ctrl.preguntaActual();
        if (!d) {
            mostrarFinal();
            return;
        }
        const cfg = ctrl.motor.obtenerConfig();
        info.textContent = `Dificultad: ${cfg.nombre}  |  Pregunta ${ctrl.indice + 1}/${ctrl.desafios.length}`;
        resultado.textContent = '';
        resultado.style.color = T.VERDE;
        area.replaceChildren();

        const card = h('div', { class: 'quiz-card-pregunta' },
            h('div', { class: 'quiz-pregunta', text: d.pregunta }),
        );
        area.appendChild(card);

        d.opciones.forEach((opcion, idx) => {
            area.appendChild(h('button', {
                type: 'button',
                class: 'quiz-opcion',
                text: `${idx + 1}. ${opcion}`,
                on: { click: () => responder(idx) },
            }));
        });

        pistaWrap = h('div', { class: 'quiz-pista-wrap' });
        area.appendChild(pistaWrap);
        pintarPista();
        refrescarBarra();
    }

    function responder(idx) {
        if (cerrado) return;
        const res = ctrl.responder(idx);
        if (!res) return;
        const [correcto, mensaje] = res;
        if (correcto) {
            resultado.textContent = `[OK] Correcto!  ${mensaje}`;
            resultado.style.color = T.VERDE;
        } else {
            resultado.textContent = `[--] ${mensaje}`;
            resultado.style.color = T.ROJO;
        }
        for (const b of area.querySelectorAll('button')) b.disabled = true;
        if (timer) clearTimeout(timer);
        timer = setTimeout(() => {
            timer = null;
            avanzar();
        }, DEMORA_AVANCE_MS);
    }

    function avanzar() {
        if (cerrado) return;
        if (ctrl.avanzar()) {
            mostrarPregunta();
        } else {
            mostrarFinal();
        }
    }

    function pedirPista() {
        if (cerrado) return;
        const pista = ctrl.pedirPista();
        if (pista === null || pista === undefined) return;
        resultado.textContent = `[PISTA] ${pista}`;
        resultado.style.color = T.AMARILLO;
        pintarPista();
    }

    // ── Resultado final ───────────────────────────────────────────────
    function mostrarFinal() {
        if (finalizado) return;
        finalizado = true;
        const datos = ctrl.finalizar();
        if (onFinalizar) onFinalizar(slug, datos);

        const estado = datos.aprobado ? '[OK] APROBADO' : '[--] NO APROBADO';
        const colorEstado = datos.aprobado ? T.VERDE : T.ROJO;
        info.textContent = '';
        resultado.textContent = '';
        area.replaceChildren();

        const card = h('div', { class: 'quiz-card-resultado' },
            h('div', { class: 'quiz-resultado-titulo', text: 'RESULTADO' }),
        );
        const filas = [
            ['Correctas', `${datos.correctas}/${datos.total}`, T.TEXTO, false],
            ['Puntos', String(datos.puntos), T.TEXTO, false],
            ['Tiempo', `${datos.tiempo.toFixed(1)}s`, T.TEXTO, false],
            ['Estado', estado, colorEstado, true],
        ];
        for (const [lbl, val, col, bold] of filas) {
            const valor = h('span', {
                class: 'quiz-resultado-valor',
                text: val,
                style: { color: col, fontWeight: bold ? '700' : '400' },
            });
            card.appendChild(h('div', { class: 'quiz-resultado-fila' },
                h('span', { class: 'quiz-resultado-clave', text: lbl }),
                valor,
            ));
        }
        area.appendChild(card);
        agregarBotonCerrar();
        barraFill.style.width = '100%';
        barraFill.classList.toggle('aprobado', Boolean(datos.aprobado));
    }

    // ── Arranque ──────────────────────────────────────────────────────
    if (!ctrl.desafios.length) {
        area.appendChild(h('div', {
            class: 'quiz-vacio',
            text: 'Este módulo no tiene desafíos disponibles.',
        }));
        agregarBotonCerrar();
    } else if (dificultadFija !== null && dificultadFija !== undefined) {
        dificultad.valor = dificultadFija;
        iniciar();
    } else {
        mostrarSelector();
    }

    document.body.appendChild(root);
    return cerrar;
}
