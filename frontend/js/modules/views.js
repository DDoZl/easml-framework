/* ===================================================================
   Vistas de contenido — espejo de app/adaptadores/tk/views.py
   Cada builder vacía el padre y construye el DOM de la vista.
   =================================================================== */

import * as T from './theme.js';
import { h, etiqueta, tarjeta, titulo, boton, limpiar } from './ui.js';
import { extraerSecciones, llenarTexto } from './markdown.js';
import { tipoAmenaza } from './catalogo.js';
import { CyberScroll } from '../components/scrollbar.js';

const WRAP900 = { maxWidth: 'calc(900px * var(--escala))' };

function pctMundo(prog, slugs) {
    return prog.porcentajeMundo(slugs);
}

function marcaJefe(prog, slug) {
    const mj = prog.minijefe[slug] || {};
    if (mj.ok) {
        if (prog.sombra.includes(slug)) return { marca: '[SOMBRA]', color: T.MORADO };
        return { marca: '[OK]', color: T.VERDE };
    }
    return { marca: '[···]', color: T.TEXTO };
}

// ── Vistas del laboratorio ────────────────────────────────────────────────

export function vistaTutorial(parent) {
    limpiar(parent);
    const pasos = [
        ['[1] Elige un módulo — MENÚ → mapa de su mundo → IR.', T.AMARILLO],
        ['[2] LUCHAR — combate por turnos contra el bicho: ATACAR con la '
            + 'defensa real, ANALIZAR para ver su debilidad, PARCHEAR para '
            + 'restaurar la arena y CAPTURAR cuando esté debilitado.', T.ROJO],
        ['[3] MINIJUEGOS — desafíos de preguntas por módulo; aprobarlos '
            + 'cuenta como jefe vencido en la campaña.', T.NARANJA],
        ['[4] JEFES Y PANTEÓN — repite jefes vencidos y, al completar un '
            + 'mundo, desata la avalancha del Panteón.', T.VERDE],
    ];
    parent.appendChild(titulo('CÓMO JUGAR'));
    parent.appendChild(tarjeta(etiqueta(
        'Bienvenido! Este laboratorio te permite enfrentar 14 tipos '
        + 'de amenazas de forma segura en un entorno aislado. '
        + 'La simulación y la defensa corren dentro del combate.',
        { bg: T.BG_CARD, wrap: true, style: WRAP900 },
    )));
    parent.appendChild(etiqueta('FLUJO DE JUEGO', {
        bold: true,
        style: { margin: 'calc(10px * var(--escala)) 0 calc(4px * var(--escala)) 0' },
    }));
    for (const [paso, color] of pasos) {
        parent.appendChild(tarjeta(etiqueta(paso, {
            fg: color, bold: true, bg: T.BG_CARD, wrap: true, style: WRAP900,
        })));
    }
    parent.appendChild(etiqueta(
        'La GUÍA de cada módulo (botón GUÍA) explica la amenaza '
        + 'con su README completo a pantalla entera.',
        { fg: T.TEXTO_DIM, wrap: true, style: { ...WRAP900, marginTop: 'calc(8px * var(--escala))' } },
    ));
    parent.appendChild(etiqueta(
        'Los módulos están ordenados por control CIS (2 → 15) para '
        + 'facilitar el aprendizaje progresivo de los estándares.',
        { fg: T.TEXTO_DIM, wrap: true, style: { ...WRAP900, marginTop: 'calc(8px * var(--escala))' } },
    ));
}

export function vistaModulo(parent, { modulo, onAbrirSwagger }) {
    limpiar(parent);
    const m = modulo;
    parent.appendChild(titulo('INFORMACIÓN DEL MÓDULO'));

    const card = tarjeta(
        etiqueta('PILAR CIA', { fg: T.TEXTO_DIM, size: 11, bg: T.BG_CARD }),
        etiqueta(m.cia, {
            fg: T.COLOR_CIA[m.cia] || T.TEXTO,
            size: 16,
            bold: true,
            bg: T.BG_CARD,
        }),
    );
    parent.appendChild(card);

    const estiloSeccion = {
        margin: 'calc(10px * var(--escala)) 0 calc(4px * var(--escala)) 0',
    };

    // Defensa simulada (metadatos del catálogo; ya no se muestran archivos
    // locales de la etapa Tk: el módulo vive como API local en su puerto).
    parent.appendChild(etiqueta('DEFENSA SIMULADA', { bold: true, style: estiloSeccion }));
    parent.appendChild(tarjeta(
        etiqueta('DEFENSA', { fg: T.TEXTO_DIM, size: 11, bg: T.BG_CARD }),
        etiqueta(m.defensa_nombre || m.defensa, {
            fg: T.VERDE,
            size: 14,
            bold: true,
            bg: T.BG_CARD,
        }),
        etiqueta(`Control CIS: ${m.cis}`, {
            fg: T.TEXTO_DIM,
            size: 11,
            bg: T.BG_CARD,
        }),
    ));

    // Acceso a la API local simulada del módulo y su Swagger UI (OpenAPI 3.0).
    parent.appendChild(etiqueta('API LOCAL SIMULADA', { bold: true, style: estiloSeccion }));
    const apiCard = h('div', { class: 'e-card e-row-between' },
        etiqueta(
            `http://localhost:${m.port} · /api/v1 · OpenAPI 3.0`,
            { fg: T.TEXTO_DIM, size: 11, className: 'e-crece pre' },
        ),
        boton('OPENAPI', () => window.open(
            `http://localhost:${m.port}/openapi.json`, '_blank', 'noopener',
        ), { fg: T.TEXTO_DIM, bg: T.BG_PANEL }),
        boton('SWAGGER UI', onAbrirSwagger, { fg: T.ACCENT, bg: T.BG_PANEL }),
    );
    parent.appendChild(apiCard);

}

export function vistaGuia(parent, { markdown, url, slug, titulo, onVolver }) {
    limpiar(parent);
    const markdownTexto = markdown || '';

    const barra = h('div', { class: 'guia-barra' });
    if (onVolver) barra.appendChild(boton('VOLVER', onVolver, { fg: T.ACCENT }));
    if (url) {
        let visible = String(url);
        try {
            const u = new URL(url);
            visible = `${u.host}${u.pathname}${u.search}`;
        } catch (_err) { /* se muestra la URL tal cual */ }
        barra.appendChild(h('a', {
            class: 'guia-referencia',
            href: url,
            target: '_blank',
            rel: 'noopener noreferrer',
            title: url,
        },
        h('span', { class: 'guia-referencia-tag', text: 'REFERENCIA' }),
        h('span', { class: 'guia-referencia-url', text: visible }),
        h('span', { class: 'guia-referencia-flecha', text: '↗', 'aria-hidden': 'true' }),
        ));
    }
    if (barra.childElementCount) parent.appendChild(barra);

    if (!markdownTexto.trim()) {
        parent.appendChild(h('div', {
            style: {
                padding: 'calc(10px * var(--escala))',
                color: T.TEXTO_DIM,
                fontSize: 'calc(12px * var(--escala))',
                textAlign: 'left',
            },
        }, 'Este módulo no tiene guía disponible.'));
        return;
    }

    const secciones = extraerSecciones(markdownTexto, { titulo });
    const frame = h('div', { class: 'guia-wrap' });

    // Listbox de secciones + CyberScrollbar.
    const listaCol = h('div', { class: 'guia-lista-col' });
    const scrollLista = new CyberScroll({ className: 'guia-lista-scroll' });
    const lista = h('div', { class: 'guia-lista', role: 'listbox' });
    const itemsLista = [];
    secciones.forEach(([tituloSec], i) => {
        const item = h('div', {
            class: 'guia-item',
            text: tituloSec,
            title: tituloSec,
            role: 'option',
            tabIndex: 0,
            dataset: { indice: String(i) },
        });
        itemsLista.push(item);
        lista.appendChild(item);
    });
    scrollLista.append(lista);
    listaCol.appendChild(scrollLista.el);
    frame.appendChild(listaCol);

    // Texto de la sección seleccionada + CyberScrollbar.
    const scrollTexto = new CyberScroll({ className: 'guia-texto-scroll' });
    const texto = h('div', { class: 'guia-texto' });
    scrollTexto.append(texto);
    frame.appendChild(scrollTexto.el);

    let seleccionada = 0;
    const seleccionar = (idx) => {
        const i = Math.min(Math.max(0, idx), secciones.length - 1);
        seleccionada = i;
        itemsLista.forEach((it, j) => it.classList.toggle('seleccionado', j === i));
        llenarTexto(texto, secciones[i][1], { slug });
        scrollTexto.scrollToTop();
        scrollTexto.update();
    };
    itemsLista.forEach((item, i) => {
        item.addEventListener('click', () => seleccionar(i));
        item.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowDown') {
                e.preventDefault();
                const n = Math.min(secciones.length - 1, seleccionada + 1);
                seleccionar(n);
                itemsLista[n].focus();
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                const n = Math.max(0, seleccionada - 1);
                seleccionar(n);
                itemsLista[n].focus();
            } else if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                seleccionar(i);
            }
        });
    });

    parent.appendChild(frame);
    seleccionar(0);
}

// ── Vistas de juego / campaña ─────────────────────────────────────────────

export function vistaMenu(parent, { catalogo, prog, siguiente, onJugar, onMapa, onMinijuegos }) {
    limpiar(parent);
    parent.appendChild(titulo('MENÚ'));
    parent.appendChild(tarjeta(etiqueta(
        'Todo lo que rompas vive en directorio_pruebas/ y se '
        + 'restaura solo. Juega sin miedo.',
        { bg: T.BG_CARD, wrap: true, style: WRAP900 },
    )));

    const m = catalogo.porSlug(siguiente);
    const fila = h('div', { class: 'e-card e-row-between' },
        etiqueta(`CONTINUAR: ${m.alias} (${siguiente})`, {
            bold: true, bg: T.BG_CARD, className: 'e-crece',
        }),
        boton('JUGAR', onJugar, { fg: T.TEXTO_SOBRE_NEON, bg: T.ACCENT }),
    );
    parent.appendChild(fila);

    const filaMini = h('div', { class: 'e-card e-row-between' },
        etiqueta('MINIJUEGOS — desafíos por módulo', {
            bold: true, bg: T.BG_CARD, className: 'e-crece',
        }),
        boton('MINIJUEGOS', onMinijuegos, { fg: T.NARANJA, bg: T.BG_CARD }),
    );
    parent.appendChild(filaMini);

    const filaMundos = h('div', { class: 'e-mundos' });
    for (const [mundo, slugs] of catalogo.modulosPorMundo()) {
        const card = tarjeta(
            etiqueta(mundo.toUpperCase(), { fg: T.TEXTO_DIM, size: 11, bg: T.BG_CARD }),
            h('div', { class: 'e-pct', text: `${pctMundo(prog, slugs)}%` }),
            boton('MAPA', () => { if (onMapa) onMapa(mundo); }, { fg: T.ACCENT }),
        );
        filaMundos.appendChild(card);
    }
    parent.appendChild(filaMundos);
}

export function vistaMapa(parent, { catalogo, prog, mundo, onCapitulo }) {
    limpiar(parent);
    parent.appendChild(titulo(`HISTORIA: ${mundo.toUpperCase()}`));
    const slugs = catalogo.modulosPorMundo().get(mundo) || [];
    for (const slug of slugs) {
        const m = catalogo.porSlug(slug);
        const { marca, color } = marcaJefe(prog, slug);
        const fila = h('div', { class: 'e-card e-row-between' },
            etiqueta(`${marca}  ${m.alias}  (${slug})`, {
                fg: color, bold: true, bg: T.BG_CARD, className: 'e-crece pre',
            }),
            etiqueta(m.salon, {
                fg: T.TEXTO_DIM, size: 11, bg: T.BG_CARD, className: 'nowrap',
            }),
            boton('IR', () => { if (onCapitulo) onCapitulo(slug); }, { fg: T.ACCENT }),
        );
        parent.appendChild(fila);
    }
}

export function vistaMinijuegos(parent, { catalogo, prog, onJugar }) {
    limpiar(parent);
    parent.appendChild(titulo('MINIJUEGOS'));
    parent.appendChild(tarjeta(etiqueta(
        'Desafíos cortos por módulo. Aprueba el desafío para '
        + 'marcar el jefe como vencido.',
        { bg: T.BG_CARD, wrap: true, style: WRAP900 },
    )));
    for (const [mundo, slugs] of catalogo.modulosPorMundo()) {
        const card = tarjeta(etiqueta(mundo.toUpperCase(), {
            fg: T.TEXTO_DIM, size: 11, bg: T.BG_CARD,
        }));
        for (const slug of slugs) {
            const m = catalogo.porSlug(slug);
            const { marca, color } = marcaJefe(prog, slug);
            const fila = h('div', { class: 'e-fila-slug' },
                etiqueta(`${marca}  ${m.alias}  (${slug})`, {
                    fg: color, bold: true, bg: T.BG_CARD, className: 'e-crece pre',
                }),
                boton('JUGAR', () => { if (onJugar) onJugar(slug); }, {
                    fg: T.NARANJA, bg: T.BG_CARD,
                }),
            );
            card.appendChild(fila);
        }
        parent.appendChild(card);
    }
}

export function vistaJefes(parent, { catalogo, prog, onRejugar, onPanteon }) {
    limpiar(parent);
    parent.appendChild(titulo('JEFES Y PANTEÓN'));
    const mundos = catalogo.modulosPorMundo();
    let hay = false;
    for (const [mundo, slugs] of mundos) {
        const sup = slugs.filter((s) => prog.minijefe[s]?.ok);
        if (!sup.length) continue;
        hay = true;
        const card = tarjeta(etiqueta(mundo.toUpperCase(), {
            bold: true, bg: T.BG_CARD,
        }));
        for (const slug of sup) {
            const m = catalogo.porSlug(slug);
            const estrella = prog.sombra.includes(slug) ? 'SOMBRA' : 'vencido';
            const fila = h('div', { class: 'e-fila-slug' },
                etiqueta(`${m.alias} — ${estrella}`, {
                    bg: T.BG_CARD, className: 'e-crece',
                }),
                boton('REJUGAR', () => { if (onRejugar) onRejugar(slug); }, {
                    fg: T.ACCENT,
                }),
            );
            card.appendChild(fila);
        }
        parent.appendChild(card);
    }
    for (const [mundo, slugs] of mundos) {
        const pct = pctMundo(prog, slugs);
        const listo = pct === 100;
        const fila = h('div', { class: 'e-card e-row-between' },
            etiqueta(
                `${listo ? 'PANTEÓN' : 'PANTEÓN ???'} — ${mundo} (${pct}%)`,
                { bold: true, bg: T.BG_CARD, className: 'e-crece' },
            ),
            boton('INICIAR', () => { if (onPanteon) onPanteon(mundo); }, {
                fg: T.TEXTO_SOBRE_NEON, bg: T.ROJO, disabled: !listo,
            }),
        );
        parent.appendChild(fila);
    }
    if (!hay) {
        parent.appendChild(tarjeta(etiqueta(
            'Aún no vences ningún jefe. Completa capítulos desde el mapa.',
            { bg: T.BG_CARD },
        )));
    }
}

// ── Combate estilo Pokémon: arena + sprites + comandos ──────────────────
const HEROE_SVG = `
<svg viewBox="0 0 128 128" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Defensor EASML">
  <defs>
    <linearGradient id="heroeFondo" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#12233B"/>
      <stop offset="1" stop-color="#080E1A"/>
    </linearGradient>
    <linearGradient id="heroeCasco" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#F4F8FF"/>
      <stop offset="1" stop-color="#BFCBE0"/>
    </linearGradient>
  </defs>
  <rect x="5" y="5" width="118" height="118" rx="27" fill="url(#heroeFondo)" stroke="#00E5FF" stroke-width="4"/>
  <rect x="12" y="12" width="104" height="104" rx="21" fill="none" stroke="#00E5FF" stroke-opacity=".18" stroke-width="1.5"/>
  <rect x="62" y="16" width="4" height="13" fill="#7C8BA5"/>
  <rect x="56" y="12" width="16" height="6" rx="3" fill="#9ECE6A"/>
  <rect x="27" y="42" width="9" height="22" rx="3" fill="#00E5FF"/>
  <rect x="92" y="42" width="9" height="22" rx="3" fill="#00E5FF"/>
  <rect x="36" y="29" width="56" height="39" rx="12" fill="url(#heroeCasco)"/>
  <rect x="43" y="34" width="42" height="6" rx="3" fill="#FFFFFF" opacity=".55"/>
  <rect x="41" y="43" width="46" height="18" rx="9" fill="#0A0E16"/>
  <rect x="48" y="47" width="10" height="8" rx="2.5" fill="#00E5FF"/>
  <rect x="70" y="47" width="10" height="8" rx="2.5" fill="#00E5FF"/>
  <rect x="24" y="76" width="14" height="22" rx="4" fill="#00E5FF"/>
  <rect x="90" y="76" width="14" height="22" rx="4" fill="#00E5FF"/>
  <rect x="43" y="70" width="42" height="32" rx="9" fill="#2B3A54"/>
  <path d="M64 74 L90 83 V96 C90 108 79 115 64 119 C49 115 38 108 38 96 V83 Z" fill="#0C1626" stroke="#9ECE6A" stroke-width="4" stroke-linejoin="round"/>
  <path d="M52 95 L61 104 L78 87" fill="none" stroke="#9ECE6A" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
</svg>`;

function crearHeroeSvg() {
    const wrap = document.createElement('div');
    wrap.className = 'heroe-svg';
    wrap.innerHTML = HEROE_SVG;
    return wrap;
}

function claseHp(valor) {
    if (valor <= 20) return 'hp-bajo';
    if (valor <= 50) return 'hp-medio';
    return '';
}

function claseEtiqueta(tag) {
    const t = String(tag || '').toUpperCase();
    if (t === 'ANALIZAR') return 'tag-cian';
    if (t === 'PARCHEAR' || t === 'VICTORIA' || t === 'SOMBRA' || t === 'CAPTURAR') {
        return t === 'CAPTURAR' ? 'tag-morado' : 'tag-verde';
    }
    if (t.startsWith('TURNO')) return 'tag-naranja';
    return 'tag-rojo';
}

/** Escribe el texto con efecto máquina de escribir (cancelable con clic). */
function escribirMaquina(el, texto, activo) {
    const completo = String(texto || '');
    if (!activo || !completo) {
        el.textContent = completo;
        return;
    }
    const reduce = typeof window.matchMedia === 'function'
        && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) {
        el.textContent = completo;
        return;
    }
    let i = 0;
    el.textContent = '';
    const paso = Math.max(8, Math.min(22, Math.floor(650 / Math.max(1, completo.length))));
    const timer = setInterval(() => {
        if (!el.isConnected) {
            clearInterval(timer);
            return;
        }
        i += 1;
        el.textContent = completo.slice(0, i);
        if (i >= completo.length) clearInterval(timer);
    }, paso);
    const dialogo = el.closest('.arena-dialogo');
    if (dialogo) {
        dialogo.addEventListener('click', () => {
            if (i >= completo.length) return;
            clearInterval(timer);
            i = completo.length;
            el.textContent = completo;
        });
    }
}

const RESULTADOS = {
    victoria: {
        etiqueta: 'COMBATE GANADO',
        titulo: '¡VICTORIA!',
        reintentar: 'REVANCHA',
        volver: 'VOLVER AL MÓDULO',
    },
    captura: {
        etiqueta: 'SOMBRA PURIFICADA',
        titulo: 'CAPTURA EXITOSA',
        reintentar: 'REVANCHA',
        volver: 'VOLVER AL MÓDULO',
    },
    derrota: {
        etiqueta: 'ARENA CORRUPTA',
        titulo: 'DERROTA',
        reintentar: 'REINICIAR COMBATE',
        volver: 'VOLVER AL MÓDULO',
    },
};

export function vistaCombate(parent, {
    modulo, slug, heroeHp, enemigoHp, bitacora, terminado, telemetria,
    analizado = false, anim = null, ocupado = false, animar = true,
    onAtacar, onAnalizar, onParchar, onCapturar, onVolver, onReintentar,
}) {
    limpiar(parent);
    const m = modulo;
    const a = anim || null;
    const accion = (a && a.accion) || '';
    const fin = terminado !== null && terminado !== undefined;
    const bloquear = fin || Boolean(ocupado);
    const rival = Math.max(0, Math.min(100, enemigoHp));
    const heroe = Math.max(0, Math.min(100, heroeHp));
    const conAnim = (cond, cls) => (animar && cond ? cls : '');

    const turno = String(telemetria?.turno ?? 0).padStart(2, '0');
    const lineas = (bitacora || []).slice();
    const ultima = lineas[lineas.length - 1] || 'El bicho emerge en la arena...';
    const mLog = /^\[([^\]]+)\]\s*(.*)$/.exec(ultima);
    const etiquetaLog = mLog ? mLog[1] : 'ARENA';
    const textoLog = mLog ? (mLog[2] || ultima) : ultima;

    // Partículas flotantes deterministas (sin Math.random para no parpadear).
    const particulas = h('div', { class: 'arena-particulas', 'aria-hidden': 'true' });
    for (let i = 0; i < 18; i += 1) {
        const x = (i * 37 + 11) % 100;
        const y = (i * 53 + 7) % 88;
        const dur = 5 + (i % 5) * 1.4;
        const size = 2 + (i % 3);
        particulas.appendChild(h('span', {
            class: `arena-particula ${i % 4 === 0 ? 'particula-verde' : ''}`.trim(),
            style: {
                left: `${x}%`,
                top: `${y}%`,
                width: `${size}px`,
                height: `${size}px`,
                '--dur': `${dur}s`,
                '--delay': `-${(i % 7) * 0.8}s`,
            },
        }));
    }

    // ── Escena de la arena ─────────────────────────────────────────────
    const clasesEscena = [
        'arena-escena',
        animar && a ? 'con-anim' : '',
        conAnim((accion === 'atacar' || accion === 'enemigo') && (a?.dano || 0) > 0, 'golpe-escena'),
        conAnim(accion === 'analizar', 'fx-analizar'),
        conAnim(accion === 'capturar', 'fx-capturar'),
        conAnim(accion === 'parchar', 'fx-parchar'),
        conAnim(fin && (terminado === 'victoria' || terminado === 'captura'), 'fx-victoria'),
        conAnim(fin && terminado === 'derrota', 'fx-derrota'),
    ].filter(Boolean).join(' ');

    // Fichas de estado (rival arriba-izquierda, héroe abajo-derecha).
    const fichaRival = h('div', { class: 'combate-ficha ficha-rival' },
        h('div', { class: 'ficha-cab' },
            h('span', { class: 'ficha-nombre', text: m.alias }),
            h('span', { class: 'ficha-tipo tipo-rival', text: tipoAmenaza(slug).toUpperCase() }),
        ),
        h('div', { class: 'ficha-sub', text: `Nv. ${m.num || '??'} · Código ${slug}` }),
        h('div', { class: 'hp-barra' },
            h('div', { class: `hp-relleno ${claseHp(rival)}`.trim(), style: { width: `${rival}%` } }),
        ),
        h('div', { class: 'hp-linea' },
            h('span', { class: 'hp-num', text: `PS ${enemigoHp} / 100` }),
            h('span', { class: 'ficha-chips' },
                analizado ? h('span', { class: 'ficha-chip chip-cian', text: 'ANALIZADO' }) : null,
                (rival < 20 && heroe >= 50)
                    ? h('span', { class: 'ficha-chip chip-morado', text: 'CAPTURABLE' })
                    : null,
            ),
        ),
    );

    const fichaHeroe = h('div', { class: 'combate-ficha ficha-heroe' },
        h('div', { class: 'ficha-cab' },
            h('span', { class: 'ficha-nombre', text: 'DEFENSOR EASML' }),
            h('span', { class: 'ficha-tipo tipo-heroe', text: 'FIREWALL' }),
        ),
        h('div', { class: 'ficha-sub', text: `Integridad de la arena · ${m.salon}` }),
        h('div', { class: 'hp-barra' },
            h('div', { class: `hp-relleno ${claseHp(heroe)}`.trim(), style: { width: `${heroe}%` } }),
        ),
        h('div', { class: 'hp-linea' },
            h('span', { class: 'hp-num', text: `PS ${heroeHp} / 100` }),
            h('span', { class: 'ficha-chips' },
                heroe <= 25
                    ? h('span', { class: 'ficha-chip chip-rojo', text: 'CRÍTICO' })
                    : (heroe >= 75 ? h('span', { class: 'ficha-chip chip-verde', text: 'ESTABLE' }) : null),
            ),
        ),
    );

    // HUD superior con telemetría del combate.
    const hud = h('div', { class: 'arena-hud' },
        h('span', { class: 'arena-chip chip-turno', text: `TURNO ${turno}` }),
        h('span', {
            class: 'arena-chip',
            title: 'Archivos comprometidos en la arena',
            text: `ARCHIVOS ${telemetria?.archivos ?? 0}/${telemetria?.total ?? 0}`,
        }),
        h('span', {
            class: 'arena-chip chip-ocultable',
            title: 'Artefactos del bicho',
            text: `ARTEFACTOS ${telemetria?.artefactos ?? 0}`,
        }),
        h('span', {
            class: 'arena-chip chip-ocultable',
            title: 'Ruido de red',
            text: `RUIDO ${telemetria?.ruido ?? 0}%`,
        }),
        h('span', {
            class: `arena-chip ${telemetria?.persistencia ? 'chip-peligro' : ''}`.trim(),
            text: `PERSISTENCIA ${telemetria?.persistencia ? 'ACTIVA' : 'NO'}`,
        }),
    );

    const escena = h('div', { class: clasesEscena },
        h('div', { class: 'arena-fondo', 'aria-hidden': 'true' },
            h('div', { class: 'arena-sol' }),
            h('div', { class: 'arena-edificios' }),
            h('div', { class: 'arena-suelo' }),
            h('div', { class: 'arena-foco foco-izq' }),
            h('div', { class: 'arena-foco foco-der' }),
            h('div', { class: 'arena-torre torre-izq' }),
            h('div', { class: 'arena-torre torre-der' }),
            particulas,
        ),
        h('div', { class: 'arena-scanlines', 'aria-hidden': 'true' }),
        h('div', { class: 'arena-plataforma plataforma-rival', 'aria-hidden': 'true' }),
        h('div', { class: 'arena-plataforma plataforma-heroe', 'aria-hidden': 'true' }),
        hud,
        fichaRival,
        fichaHeroe,
        h('div', {
            class: [
                'combate-sprite sprite-rival',
                conAnim(accion === 'entrada', 'anim-entrada'),
                conAnim((accion === 'atacar' || accion === 'parchar') && (a?.dano || 0) > 0, 'anim-golpe'),
                conAnim(accion === 'enemigo', 'anim-enemigo'),
                conAnim(accion === 'analizar', 'anim-scan'),
                conAnim(accion === 'capturar' && a?.exito, 'anim-capturado'),
                conAnim(accion === 'capturar' && a && !a.exito, 'anim-resistio'),
                (!fin && rival < 20) ? 'estado-critico' : '',
            ].filter(Boolean).join(' '),
        },
        h('div', { class: 'sprite-halo', 'aria-hidden': 'true' }),
        h('img', { src: `/assets/modulos/${slug}.png`, alt: `Amenaza ${m.alias}` }),
        ((accion === 'atacar' || accion === 'parchar') && (a?.dano || 0) > 0)
            ? h('div', { class: 'arena-pop pop-dano', text: `-${a.dano} PS` })
            : null,
        (accion === 'analizar' && animar)
            ? h('div', { class: 'arena-pop pop-scan', text: 'ESCANEANDO' })
            : null,
        ),
        h('div', {
            class: [
                'combate-sprite sprite-heroe',
                conAnim(accion === 'entrada', 'anim-entrada-heroe'),
                conAnim(accion === 'atacar', 'anim-ataca'),
                conAnim(accion === 'enemigo' && (a?.dano || 0) > 0, 'anim-golpe'),
                conAnim(accion === 'parchar', 'anim-cura'),
            ].filter(Boolean).join(' '),
        },
        h('div', { class: 'sprite-halo', 'aria-hidden': 'true' }),
        crearHeroeSvg(),
        (accion === 'enemigo' && (a?.dano || 0) > 0)
            ? h('div', { class: 'arena-pop pop-dano', text: `-${a.dano} PS` })
            : null,
        (accion === 'parchar' && (a?.curacion || 0) > 0)
            ? h('div', { class: 'arena-pop pop-cura', text: `+${a.curacion} PS` })
            : null,
        ),
        // Efectos de ataque / escaneo / captura.
        conAnim(accion === 'atacar', 'rayo jugador')
            ? h('div', { class: 'arena-rayo rayo-jugador', 'aria-hidden': 'true' })
            : null,
        conAnim(accion === 'enemigo', 'rayo rival')
            ? h('div', { class: 'arena-rayo rayo-rival', 'aria-hidden': 'true' })
            : null,
        conAnim(accion === 'analizar', 'escaneo')
            ? h('div', { class: 'arena-escaneo', 'aria-hidden': 'true' })
            : null,
        conAnim(accion === 'capturar', 'orbe')
            ? h('div', { class: 'arena-orbe', 'aria-hidden': 'true' })
            : null,
        conAnim(
            ['atacar', 'enemigo', 'parchar'].includes(accion),
            'destello',
        ) && (accion === 'atacar' || accion === 'enemigo' || accion === 'parchar')
            ? h('div', {
                class: `arena-destello destello-${accion}`,
                'aria-hidden': 'true',
            })
            : null,
    );

    // Overlay de resultado del combate.
    let resultado = null;
    if (fin) {
        const tipoRes = RESULTADOS[terminado] ? terminado : 'victoria';
        const cfg = RESULTADOS[tipoRes];
        const principal = tipoRes === 'derrota' ? 'reintentar' : 'volver';
        const icono = tipoRes === 'captura'
            ? h('img', {
                class: 'resultado-sprite',
                src: `/assets/modulos/${slug}_sombra.png`,
                alt: `${m.alias} purificado`,
            })
            : h('div', {
                class: `resultado-icono icono-${tipoRes}`,
                text: tipoRes === 'victoria' ? '✓' : '✕',
            });
        resultado = h('div', {
            class: `arena-resultado resultado-${tipoRes} ${animar && a ? 'con-demora' : ''}`.trim(),
        },
        h('div', { class: 'resultado-panel' },
            icono,
            h('div', { class: 'resultado-etiqueta', text: cfg.etiqueta }),
            h('div', { class: 'resultado-titulo', text: cfg.titulo }),
            h('div', { class: 'resultado-texto', text: textoLog }),
            h('div', { class: 'resultado-botones' },
                onReintentar
                    ? h('button', {
                        type: 'button',
                        class: `arena-btn ${principal === 'reintentar' ? 'arena-btn-primario' : ''}`.trim(),
                        text: cfg.reintentar,
                        on: { click: () => onReintentar() },
                    })
                    : null,
                onVolver
                    ? h('button', {
                        type: 'button',
                        class: `arena-btn ${principal === 'volver' ? 'arena-btn-primario' : ''}`.trim(),
                        text: cfg.volver,
                        on: { click: () => onVolver() },
                    })
                    : null,
            ),
        ));
        escena.appendChild(resultado);
    }

    // ── Caja de diálogo + movimientos ──────────────────────────────────
    const dialogoTexto = h('div', {
        class: 'dialogo-texto',
        role: 'status',
        'aria-live': 'polite',
    });
    const pistaBase = fin ? 'COMBATE FINALIZADO' : 'ELIGE UN MOVIMIENTO · TECLAS [1-4]';
    const pista = h('span', { class: 'dialogo-pista', text: pistaBase });
    const dialogo = h('div', { class: 'arena-dialogo', title: 'Clic para completar el texto' },
        h('div', { class: 'dialogo-cab' },
            h('span', {
                class: `dialogo-tag ${claseEtiqueta(etiquetaLog)}`,
                text: `[${etiquetaLog}]`,
            }),
            h('span', { class: 'dialogo-fuente', text: `ARENA · ${m.salon.toUpperCase()}` }),
            h('span', { class: 'dialogo-api', text: `API :${m.port} · /api/v1` }),
        ),
        dialogoTexto,
        h('div', { class: 'dialogo-pie' },
            pista,
            h('span', { class: 'dialogo-flecha', text: '▼', 'aria-hidden': 'true' }),
        ),
    );
    escribirMaquina(dialogoTexto, textoLog, Boolean(animar && a));

    const movimientos = [
        {
            clase: 'mov-atacar',
            tecla: '1',
            nombre: 'ATACAR',
            tipo: 'DAÑO',
            desc: '/defense · 25 PS',
            hint: 'POST /api/v1/defense · Restaura archivos y golpea al bicho '
                + '(25 PS; 5 si no restaura; +5 si ya lo analizaste).',
            disabled: bloquear,
            onClick: onAtacar,
        },
        {
            clase: 'mov-analizar',
            tecla: '2',
            nombre: 'ANALIZAR',
            tipo: 'SCAN',
            desc: 'Revela debilidad · +5',
            hint: 'Escanea la arena y revela la debilidad del bicho. '
                + 'Prepara tu próximo ATACAR con +5 PS.',
            disabled: bloquear,
            onClick: onAnalizar,
        },
        {
            clase: 'mov-parchar',
            tecla: '3',
            nombre: 'PARCHEAR',
            tipo: 'CURA',
            desc: '/setup · restaura · -10 PS',
            hint: 'POST /api/v1/setup · Re-despliega samples sanos: '
                + 'restaura tu integridad y golpea -10 PS al rival.',
            disabled: bloquear,
            onClick: onParchar,
        },
        {
            clase: 'mov-capturar',
            tecla: '4',
            nombre: 'CAPTURAR',
            tipo: 'SOMBRA',
            desc: enemyHp < 20 ? 'Rival <20% · 70% éxito' : 'Requiere rival <20%',
            hint: 'Requiere PS rival < 20% y tu integridad > 50%. '
                + '70% de éxito: lo purificas como SOMBRA.',
            disabled: bloquear || enemyHp >= 20,
            onClick: onCapturar,
        },
    ];

    const contenedorMovs = h('div', { class: 'arena-movimientos' });
    for (const mov of movimientos) {
        const btn = h('button', {
            type: 'button',
            class: `movimiento ${mov.clase}`,
            disabled: mov.disabled,
            title: mov.hint,
            on: {
                click: () => {
                    if (!mov.disabled && typeof mov.onClick === 'function') mov.onClick();
                },
            },
        },
        h('span', { class: 'mov-cab' },
            h('span', { class: 'mov-nombre', text: mov.nombre }),
            h('span', { class: 'mov-tipo', text: mov.tipo }),
        ),
        h('span', { class: 'mov-pie' },
            h('span', { class: 'mov-desc', text: mov.desc }),
            h('span', { class: 'mov-tecla', text: mov.tecla }),
        ),
        );
        if (!fin) {
            btn.addEventListener('mouseenter', () => { pista.textContent = mov.hint; });
            btn.addEventListener('mouseleave', () => { pista.textContent = pistaBase; });
            btn.addEventListener('focus', () => { pista.textContent = mov.hint; });
            btn.addEventListener('blur', () => { pista.textContent = pistaBase; });
        }
        contenedorMovs.appendChild(btn);
    }

    const arena = h('div', {
        class: `combate-arena${animar ? '' : ' sin-anim'}`,
    },
    escena,
    h('div', { class: 'arena-mando' },
        dialogo,
        contenedorMovs,
    ),
    );
    parent.appendChild(arena);
}
