/* ===================================================================
   Modales Tk — espejo web de tk/views.py:
     · vista_modal_salir     (confirmación de salida)
     · vista_modal_opciones  (modal único paginado Preferencias | Lab)
   Devuelven el overlay y los items de foco (ver focus.js / ui.botonFoco).
   =================================================================== */

import { h, botonFoco } from './ui.js';

function montar(root) {
    document.body.appendChild(root);
    return root;
}

/** Confirmación de salida. Devuelve { el, botones: [CANCELAR, SALIR] }. */
export function abrirModalSalir({ onConfirmar, onCancelar } = {}) {
    const root = h('div', { class: 'modal-root' });
    const panel = h('div', { class: 'panel-modal', role: 'dialog', 'aria-modal': 'true' });

    panel.appendChild(h('div', { class: 'modal-titulo salir', text: '¿SALIR DE EASML?' }));
    panel.appendChild(h('div', {
        class: 'modal-subtitulo',
        text: 'El progreso se guarda automáticamente.',
    }));

    const cancelar = botonFoco({
        texto: 'CANCELAR',
        className: 'modal-btn',
        onClick: onCancelar || (() => {}),
    });
    const salir = botonFoco({
        texto: 'SALIR',
        danger: true,
        className: 'modal-btn',
        onClick: onConfirmar || (() => {}),
    });
    panel.appendChild(h('div', { class: 'modal-salir-fila' }, cancelar.el, salir.el));
    root.appendChild(panel);
    montar(root);

    return {
        el: root,
        botones: [cancelar, salir],
        botonesIniciales: [cancelar, salir],
        paginas: null,
        inicial: 0,
    };
}

/**
 * Modal único de ajustes, paginado si tiene administración del lab.
 * Página 0 = Preferencias; página 1 = Laboratorio (solo con `conAdmin`).
 *
 * @returns {{el: HTMLElement, botones: Array, botonesIniciales: Array,
 *            paginas: Array<Array>, inicial: number}}
 */
export function abrirModalOpciones({
    prog,
    conAdmin = false,
    rutas = null,
    onSonido = null,
    onEscala = null,
    onCompleta = null,
    onAnim = null,
    onCerrar = null,
    onResetArena = null,
    onResetProgreso = null,
    onCambiarPagina = null,
} = {}) {
    const root = h('div', { class: 'modal-root' });
    const panel = h('div', { class: 'panel-modal', role: 'dialog', 'aria-modal': 'true' });

    panel.appendChild(h('div', { class: 'modal-titulo opciones', text: 'OPCIONES' }));

    // Tabs de paginación (solo con admin) + indicador.
    const tabs = [];
    let indicador = null;
    if (conAdmin) {
        const tabPref = botonFoco({
            texto: 'PREFERENCIAS',
            className: 'modal-btn',
            onClick: () => mostrar(0),
        });
        const tabLab = botonFoco({
            texto: 'LABORATORIO',
            className: 'modal-btn',
            onClick: () => mostrar(1),
        });
        tabs.push(tabPref, tabLab);
        indicador = h('span', { class: 'modal-tabs-der', text: '1/2' });
        panel.appendChild(h('div', { class: 'modal-fila-tabs' },
            h('div', { class: 'modal-tabs-izq' }, tabPref.el, tabLab.el),
            indicador,
        ));
    }

    const contenedor = h('div', { style: { width: '100%' } });
    panel.appendChild(contenedor);

    const pagina1 = h('div', { class: 'modal-pagina' });
    const paginasFrames = [pagina1];

    function filaToggle(texto, activo, comando, padre) {
        const row = h('div', { class: 'modal-fila-toggle' },
            h('span', { class: 'modal-label', text: texto }),
        );
        const item = botonFoco({
            texto: activo ? 'ON' : 'OFF',
            className: 'modal-btn modal-toggle',
            onClick: () => {
                if (comando) {
                    const nuevo = comando();
                    item.el.textContent = nuevo ? 'ON' : 'OFF';
                }
            },
        });
        row.appendChild(item.el);
        padre.appendChild(row);
        return item;
    }

    const bSonido = filaToggle('SONIDO', Boolean(prog?.sonido), onSonido, pagina1);

    // ESCALA UI: [label] [ + ] [ − ] [ 100% ]
    const filaEsc = h('div', { class: 'modal-fila-toggle' },
        h('span', { class: 'modal-label', text: 'ESCALA UI' }),
    );
    const valorEscala = h('span', {
        class: 'modal-esc-valor',
        text: `${Math.round((prog?.ui_scale ?? 1) * 100)}%`,
    });
    const hacerEscala = (delta) => () => {
        if (onEscala) {
            const nuevo = onEscala(delta);
            valorEscala.textContent = `${Math.round(nuevo * 100)}%`;
        }
    };
    const bMas = botonFoco({
        texto: '+',
        className: 'modal-btn chico',
        onClick: hacerEscala(0.05),
    });
    const bMenos = botonFoco({
        texto: '−',
        className: 'modal-btn chico',
        onClick: hacerEscala(-0.05),
    });
    filaEsc.appendChild(h('div', { class: 'modal-esc-controles' },
        bMas.el, bMenos.el, valorEscala,
    ));
    pagina1.appendChild(filaEsc);

    const bCompleta = filaToggle('PANTALLA COMPLETA', Boolean(prog?.pantalla_completa), onCompleta, pagina1);
    const bAnim = filaToggle('ANIMACIONES', Boolean(prog?.anim), onAnim, pagina1);
    contenedor.appendChild(pagina1);

    let pagina2 = null;
    let bResetArena = null;
    let bResetProgreso = null;
    if (conAdmin) {
        pagina2 = h('div', { class: 'modal-pagina' });
        pagina2.appendChild(h('div', {
            class: 'modal-admin-nota',
            text: 'Administración del laboratorio',
        }));
        bResetArena = botonFoco({
            texto: 'RESET ARENA',
            className: 'modal-btn',
            onClick: onResetArena || (() => {}),
        });
        bResetProgreso = botonFoco({
            texto: 'RESET PROGRESO',
            danger: true,
            className: 'modal-btn',
            onClick: onResetProgreso || (() => {}),
        });
        pagina2.appendChild(h('div', { class: 'modal-fila-botones' },
            bResetArena.el, bResetProgreso.el,
        ));
        if (rutas && Object.keys(rutas).length) {
            pagina2.appendChild(h('div', { class: 'modal-rutas-titulo', text: 'RUTAS ACTIVAS' }));
            for (const clave of ['lab_dir', 'logs_dir', 'samples_dir']) {
                if (clave in rutas) {
                    pagina2.appendChild(h('div', {
                        class: 'modal-ruta',
                        text: `${clave}: ${rutas[clave]}`,
                    }));
                }
            }
        }
        paginasFrames.push(pagina2);
        contenedor.appendChild(pagina2);
    }

    const bCerrar = botonFoco({
        texto: 'CERRAR',
        principal: true,
        className: 'modal-btn cerrar',
        onClick: onCerrar || (() => {}),
    });
    panel.appendChild(bCerrar.el);

    const pagina1Botones = [...tabs, bSonido, bMenos, bMas, bCompleta, bAnim, bCerrar];
    const botonesPorPagina = [pagina1Botones];
    if (conAdmin) {
        botonesPorPagina.push([...tabs, bResetArena, bResetProgreso, bCerrar]);
    }

    let construyendo = true;
    function mostrar(idx) {
        for (const f of paginasFrames) f.classList.add('oculto');
        paginasFrames[idx].classList.remove('oculto');
        if (indicador) indicador.textContent = `${idx + 1}/${paginasFrames.length}`;
        if (!construyendo && onCambiarPagina) onCambiarPagina(idx, botonesPorPagina[idx]);
    }

    const inicial = conAdmin ? 1 : 0;
    mostrar(inicial);
    construyendo = false;

    root.appendChild(panel);
    montar(root);

    return {
        el: root,
        botones: botonesPorPagina[inicial],
        botonesIniciales: botonesPorPagina[inicial],
        paginas: botonesPorPagina,
        inicial,
    };
}
