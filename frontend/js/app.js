/* ===================================================================
   EASML — SPA calco de la GUI Tkinter (app/adaptadores/tk/main.py)
   Orquesta catálogo, progreso, vistas, combate, quiz, modales y foco.
   Sin frameworks: JavaScript nativo (ES modules) + CSS nativo.
   =================================================================== */

import * as T from './modules/theme.js';
import { ApiBackend } from './modules/api.js';
import { Catalogo, tipoAmenaza } from './modules/catalogo.js';
import { ProgresoCampania } from './modules/progreso.js';
import { ModuleClient } from './modules/client.js';
import { Combate } from './modules/combate.js';
import { ReproductorSonido } from './modules/sonido.js';
import { FocusManager } from './modules/focus.js';
import { instalarSonidoUI } from './modules/sonido_ui.js';
import { h, botonFoco } from './modules/ui.js';
import * as V from './modules/views.js';
import { FondoCanvas } from './modules/fondo.js';
import { abrirDesafio } from './modules/desafio.js';
import { abrirModalSalir, abrirModalOpciones } from './modules/modales.js';
import { abrirSwagger } from './modules/swagger.js';
import { CyberScroll } from './components/scrollbar.js';

const MAX_LINEAS_CONSOLA = 300;

class LaboratorioApp {
    constructor() {
        this.appRoot = document.getElementById('app');
        this.vista = 'portada';
        this.moduloIdx = null;
        this.mapaMundo = null;
        this.combate = null;
        this.ejecutando = false;
        this.modal = null;
        this.swaggerCerrar = null;

        this.catalogo = new Catalogo([]);
        this.prog = new ProgresoCampania();
        this.rutas = {};
        this.mundos = new Map();
        this.campana = [];
        this.idxPorSlug = new Map();

        this.fondo = null;
        this.portadaEl = null;
        this.portadaBotones = [];
        this.labEl = null;

        this._escalaCambiada = false;
        this._focoPrevio = null;
        this._bitacoraRegistrada = 0;
        this.animCombate = null;
        this.menuAbierto = false;
        this.sidebarEl = null;
        this.sidebarFondo = null;

        this.sonido = new ReproductorSonido();
        this.focus = new FocusManager({
            animacionesActivas: () => Boolean(this.prog.anim),
            onEscape: () => this._teclaEscape(),
            tocarSonido: (nombre) => this._tocarSonido(nombre),
        });
        this.sonidoUI = instalarSonidoUI({
            tocarSonido: (nombre) => this._tocarSonido(nombre),
        });

        // Esc en las vistas del laboratorio abre/cierra el menú rápido.
        document.addEventListener('keydown', (e) => this._teclaGlobal(e));
    }

    _teclaGlobal(e) {
        if (e.defaultPrevented) return;
        if (this.modal || this.swaggerCerrar) return;
        if (!this.labEl || this.labEl.classList.contains('oculto')) return;
        const tag = (document.activeElement && document.activeElement.tagName || '').toLowerCase();
        const escribiendo = tag === 'input' || tag === 'textarea' || tag === 'select';
        if (
            !escribiendo && !this.menuAbierto && !e.repeat
            && !e.ctrlKey && !e.metaKey && !e.altKey
            && this.vista === 'combate' && this.combate && !this.ejecutando && !this.combate.terminado
        ) {
            const acciones = {
                1: () => this.atacar(),
                2: () => this.analizar(),
                3: () => this.parchar(),
                4: () => this.capturar(),
            };
            if (acciones[e.key]) {
                e.preventDefault();
                acciones[e.key]();
                return;
            }
        }
        if (e.key !== 'Escape') return;
        if (this.vista === 'portada') return;
        e.preventDefault();
        this.alternarMenu();
    }

    // ── Arranque ──────────────────────────────────────────────────────
    async iniciar() {
        try {
            const [cat, prog, rutas] = await Promise.all([
                ApiBackend.getCatalogo(),
                ApiBackend.getProgreso(),
                ApiBackend.getRutas().catch(() => ({})),
            ]);
            const modulos = Array.isArray(cat) ? cat : (cat.modulos || []);
            this.catalogo = new Catalogo(modulos);
            this.prog = new ProgresoCampania(prog);
            this.rutas = rutas || {};
        } catch (err) {
            this._mostrarErrorArranque(err);
            return;
        }

        this.mundos = this.catalogo.modulosPorMundo();
        this.campana = this.catalogo.ordenCampana();
        this.idxPorSlug = new Map(
            this.catalogo.modulos.map((m, i) => [m.slug, i]),
        );

        T.fijarEscala(this.prog.ui_scale);
        this._construirLab();
        this.mostrarPortada();
        if (this.prog.pantalla_completa) {
            this._aplicarPantallaCompleta(true);
        }
    }

    _mostrarErrorArranque(err) {
        const panel = h('div', {
            style: {
                position: 'fixed', inset: '0', display: 'flex',
                alignItems: 'center', justifyContent: 'center',
            },
        },
        h('div', { class: 'panel-modal' },
            h('div', { class: 'modal-titulo opciones', text: 'EASML' }),
            h('div', {
                class: 'modal-subtitulo',
                text: 'No se pudo cargar el laboratorio desde el backend (:3000).',
            }),
            h('div', {
                class: 'swagger-error',
                text: `[ERROR] ${err && err.message ? err.message : err}. `
                    + 'Arranca python scripts/dev_servers.py y recarga.',
            }),
        ));
        this.appRoot.replaceChildren(panel);
    }

    _aplicarPantallaCompleta(activar) {
        try {
            if (activar) {
                if (!document.fullscreenElement && document.documentElement.requestFullscreen) {
                    document.documentElement.requestFullscreen().catch(() => {});
                }
            } else if (document.fullscreenElement && document.exitFullscreen) {
                document.exitFullscreen().catch(() => {});
            }
        } catch (_err) { /* sin fullscreen disponible */ }
    }

    // ── Construcción del laboratorio (tk/main.py::_construir) ────────
    _construirLab() {
        const sidebar = h('aside', { class: 'sidebar' });
        const btnSide = (texto, color, handler, extra = '') => h('button', {
            type: 'button',
            class: `sidebar-btn ${extra}`.trim(),
            text: texto,
            style: { color },
            on: {
                click: () => {
                    this.cerrarMenu();
                    handler();
                },
            },
        });
        this.lblJefeActivo = h('div', { class: 'sidebar-jefe' });
        sidebar.append(
            btnSide('MENÚ', T.CYAN, () => this.mostrarMenu(), 'primero'),
            btnSide('JUGAR', T.VERDE, () => this.irSiguiente()),
            h('div', { class: 'sidebar-sep' }),
            this.lblJefeActivo,
            btnSide('JEFES', T.ROJO, () => this.mostrarJefes()),
            btnSide('OPCIONES', T.AMARILLO, () => this.abrirModal('opciones', true)),
            btnSide('CÓMO JUGAR', T.MORADO, () => this.mostrarTutorial()),
            h('div', { class: 'sidebar-sep sep2' }),
            btnSide('REGRESAR', T.TEXTO_DIM, () => this.mostrarPortada(), 'ultimo'),
        );
        this.sidebarEl = sidebar;
        this.sidebarFondo = h('div', {
            class: 'sidebar-fondo',
            on: { click: () => this.cerrarMenu() },
        });

        // Header (con botón de menú rápido; Esc también lo abre/cierra)
        this.btnMenu = h('button', {
            type: 'button',
            class: 'btn-menu',
            text: 'MENÚ [ESC]',
            title: 'Abrir/cerrar menú rápido (Esc)',
            on: { click: () => this.alternarMenu() },
        });
        this.headerIcono = h('img', { class: 'header-icono', alt: '' });
        this.headerNombre = h('div', { class: 'header-nombre' });
        this.headerCis = h('div', { class: 'header-cis' });
        const header = h('header', { class: 'header' },
            this.btnMenu, this.headerIcono, this.headerNombre, this.headerCis,
        );
        this.headerIcono.style.display = 'none';

        // Contenido con CyberScrollbar
        this.scrollContenido = new CyberScroll({ className: 'contenido-scroll' });
        this.contenido = h('div', { class: 'contenido' });
        this.scrollContenido.append(this.contenido);
        const contenidoWrap = h('div', { class: 'contenido-wrap' },
            this.scrollContenido.el,
        );

        // Acciones: LUCHAR (rojo) y GUÍA (morado)
        this.btnLuchar = h('button', {
            type: 'button',
            class: 'btn-accion',
            text: 'LUCHAR',
            style: { color: T.ROJO, background: T.BG_PANEL, borderColor: T.BORDE },
            on: { click: () => this.accLuchar() },
        });
        this.btnGuia = h('button', {
            type: 'button',
            class: 'btn-accion',
            text: 'GUÍA',
            style: { color: T.MORADO, background: T.BG_PANEL, borderColor: T.BORDE },
            on: { click: () => this.accGuia() },
        });
        const acciones = h('div', { class: 'acciones-wrap' },
            this.btnLuchar, this.btnGuia,
        );

        const derecha = h('div', { class: 'derecha' },
            header, contenidoWrap, acciones,
        );
        this.labEl = h('div', { class: 'lab oculto' }, this.sidebarFondo, sidebar, derecha);
        this.appRoot.appendChild(this.labEl);
        this.refrescarJefeActivo();
    }

    // ── Menú rápido (drawer superpuesto; Esc o botón del header) ─────
    abrirMenu() {
        if (!this.sidebarEl || !this.labEl || this.labEl.classList.contains('oculto')) return;
        this.menuAbierto = true;
        this.sidebarEl.classList.add('abierto');
        this.sidebarFondo.classList.add('abierto');
    }

    cerrarMenu() {
        this.menuAbierto = false;
        if (this.sidebarEl) this.sidebarEl.classList.remove('abierto');
        if (this.sidebarFondo) this.sidebarFondo.classList.remove('abierto');
    }

    alternarMenu() {
        if (this.menuAbierto) this.cerrarMenu();
        else this.abrirMenu();
    }

    // ── Registro (sin consola visible: la bitácora vive en la vista de combate) ──
    log(linea) {
        const texto = String(linea);
        if (!this.logs) this.logs = [];
        this.logs.push(texto);
        while (this.logs.length > MAX_LINEAS_CONSOLA) this.logs.shift();
    }

    // ── Utilidades ────────────────────────────────────────────────────
    _tocarSonido(nombre = 'ui') {
        if (!this.prog || !this.prog.sonido) return;
        try {
            this.sonido.reproducir(nombre);
        } catch (_err) { /* nunca tumba la UI */ }
    }

    async _guardarProg() {
        try {
            await ApiBackend.guardarProgreso(this.prog.aDict());
        } catch (err) {
            this.log(`[ERROR] guardar progreso: ${err.message}`);
        }
    }

    _trabajo(fn, despues = null) {
        this.ejecutando = true;
        Promise.resolve()
            .then(fn)
            .catch((err) => {
                this.log(`[ERROR] ${err && err.message ? err.message : err}`);
            })
            .finally(() => {
                this.ejecutando = false;
                if (despues) despues();
            });
    }

    _pintarLuchar() {
        if (!this.btnLuchar) return;
        const slug = this.moduloIdx !== null ? this.catalogo.slugDe(this.moduloIdx) : null;
        const ganado = Boolean(slug && this.prog.minijefe[slug]?.ok);
        this.btnLuchar.textContent = ganado ? 'LUCHAR ✓' : 'LUCHAR';
        this.btnLuchar.style.background = T.ROJO;
        this.btnLuchar.style.color = T.TEXTO_SOBRE_NEON;
        this.btnLuchar.style.borderColor = ganado ? T.TEXTO : T.ROJO;
    }

    refrescarJefeActivo() {
        if (!this.lblJefeActivo) return;
        let activo = null;
        for (const [mundo, slugs] of this.mundos) {
            if (!slugs.every((s) => this.prog.minijefe[s]?.ok)) {
                activo = mundo;
                break;
            }
        }
        if (activo === null) {
            this.lblJefeActivo.textContent = 'PANTEÓN COMPLETO';
            this.lblJefeActivo.style.color = T.VERDE;
        } else {
            const slugs = this.mundos.get(activo) || [];
            const ok = slugs.filter((s) => this.prog.minijefe[s]?.ok).length;
            const pct = Math.round((ok / Math.max(1, slugs.length)) * 100);
            this.lblJefeActivo.textContent = `JEFE ACTIVO · ${activo.toUpperCase()} ${pct}%`;
            this.lblJefeActivo.style.color = T.ROJO;
        }
    }

    _header(nombre, cis = '', iconoCia = null) {
        this.headerNombre.textContent = nombre;
        this.headerCis.textContent = cis || '';
        if (iconoCia) {
            this.headerIcono.src = `/assets/${T.iconoCia(iconoCia)}`;
            this.headerIcono.style.display = 'block';
        } else {
            this.headerIcono.style.display = 'none';
            this.headerIcono.removeAttribute('src');
        }
    }

    _scrollContenidoTop() {
        if (this.scrollContenido && this.scrollContenido.viewport) {
            this.scrollContenido.viewport.classList.toggle('viewport-guia', this.vista === 'guia');
        }
        this.scrollContenido.scrollToTop();
        this.scrollContenido.update();
    }

    // ── Portada ───────────────────────────────────────────────────────
    mostrarPortada() {
        this.cerrarMenu();
        this.vista = 'portada';
        this.moduloIdx = null;
        this.labEl.classList.add('oculto');
        if (this.fondo) {
            this.fondo.destruir();
            this.fondo = null;
        }
        if (this.portadaEl) {
            this.portadaEl.remove();
            this.portadaEl = null;
        }

        const siguiente = this.prog.siguienteCapitulo(this.campana);
        const m = this.catalogo.porSlug(siguiente);
        const items = [];
        const mk = (texto, principal, fn) => {
            const item = botonFoco({
                texto,
                principal,
                className: 'portada-btn',
                onClick: fn,
            });
            items.push(item);
            return item.el;
        };

        const panel = h('div', { class: 'portada-panel' },
            h('div', { class: 'portada-titulo', text: 'EASML' }),
            h('div', {
                class: 'portada-subtitulo',
                text: 'LABORATORIO-JUEGO EDUCATIVO DE CIBERSEGURIDAD',
            }),
            h('div', {
                class: 'portada-aviso',
                text: '100% simulado: nada sale de directorio_pruebas/',
            }),
            h('div', { class: 'portada-botones' },
                mk(`JUGAR: ${m.alias}`, true, () => {
                    this.entrar();
                    const slug = this.prog.siguienteCapitulo(this.campana);
                    this.mostrarModulo(this.idxPorSlug.get(slug));
                }),
                mk('CÓMO JUGAR', false, () => {
                    this.entrar();
                    this.mostrarTutorial();
                }),
                mk('OPCIONES', false, () => this.abrirModal('opciones')),
                mk('SALIR', false, () => this.abrirModal('salir')),
            ),
        );

        const canvas = h('canvas', { class: 'portada-canvas' });
        const root = h('div', { class: 'portada' },
            canvas,
            h('div', { class: 'portada-centro' }, panel),
            h('div', { class: 'portada-pie', text: 'v1.0.1B' }),
        );
        this.appRoot.appendChild(root);
        this.portadaEl = root;
        this.fondo = new FondoCanvas(canvas);
        this.fondo.redibujar();

        this.portadaBotones = items;
        for (const item of items) this.focus.registrar(item);
        this.focus.usar(items, 0);
    }

    entrar() {
        this.cerrarMenu();
        if (this.portadaEl) {
            if (this.fondo) {
                this.fondo.destruir();
                this.fondo = null;
            }
            this.portadaEl.remove();
            this.portadaEl = null;
        }
        this.labEl.classList.remove('oculto');
        this.focus.desactivar();
    }

    // ── Navegación (tk/main.py) ───────────────────────────────────────
    mostrarMenu() {
        this.cerrarMenu();
        this.vista = 'menu';
        this.moduloIdx = null;
        this._header('MENÚ');
        const siguiente = this.prog.siguienteCapitulo(this.campana);
        V.vistaMenu(this.contenido, {
            catalogo: this.catalogo,
            prog: this.prog,
            siguiente,
            onJugar: () => {
                const slug = this.prog.siguienteCapitulo(this.campana);
                this.mostrarModulo(this.idxPorSlug.get(slug));
            },
            onMapa: (mundo) => this.mostrarMapa(mundo),
            onMinijuegos: () => this.mostrarMinijuegos(),
        });
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    mostrarMapa(mundo) {
        this.cerrarMenu();
        this.vista = 'mapa';
        this.mapaMundo = mundo;
        this.moduloIdx = null;
        this._header(`MAPA: ${String(mundo).toUpperCase()}`);
        V.vistaMapa(this.contenido, {
            catalogo: this.catalogo,
            prog: this.prog,
            mundo,
            onCapitulo: (slug) => this.mostrarModulo(this.idxPorSlug.get(slug)),
        });
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    mostrarMinijuegos() {
        this.cerrarMenu();
        this.vista = 'minijuegos';
        this.moduloIdx = null;
        this._header('MINIJUEGOS');
        V.vistaMinijuegos(this.contenido, {
            catalogo: this.catalogo,
            prog: this.prog,
            onJugar: (slug) => this.abrirMinijuego(slug),
        });
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    async abrirMinijuego(slug) {
        const m = this.catalogo.porSlug(slug);
        if (!m || !m.quiz) {
            this.log(`[MINIJUEGOS] ${slug} no tiene desafíos disponibles.`);
            return;
        }
        try {
            const data = await ApiBackend.getQuiz(slug);
            if (!data.desafios || !data.desafios.length) {
                this.log(`[MINIJUEGOS] ${slug} no tiene desafíos disponibles.`);
                return;
            }
            abrirDesafio({
                slug,
                desafios: data.desafios,
                dificultades: data.dificultades,
                onFinalizar: (s, d) => this.alCerrarQuiz(s, d),
            });
        } catch (err) {
            this.log(`[ERROR] quiz ${slug}: ${err.message}`);
        }
    }

    mostrarJefes() {
        this.cerrarMenu();
        this.vista = 'jefes';
        this.moduloIdx = null;
        this._header('JEFES Y PANTEÓN');
        V.vistaJefes(this.contenido, {
            catalogo: this.catalogo,
            prog: this.prog,
            onRejugar: (slug) => this.mostrarModulo(this.idxPorSlug.get(slug)),
            onPanteon: (mundo) => this.iniciarPanteon(mundo),
        });
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    mostrarTutorial() {
        this.cerrarMenu();
        this.vista = 'tutorial';
        this.moduloIdx = null;
        this._header('CÓMO JUGAR');
        V.vistaTutorial(this.contenido);
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    async mostrarGuia() {
        if (this.moduloIdx === null) return;
        this.cerrarMenu();
        const slug = this.catalogo.slugDe(this.moduloIdx);
        const m = this.catalogo.porSlug(slug);
        let md = '';
        try {
            const data = await ApiBackend.getGuia(slug);
            md = data.markdown || '';
        } catch (err) {
            this.log(`[ERROR] guía ${slug}: ${err.message}`);
        }
        this.vista = 'guia';
        this._header(
            m.alias,
            `${tipoAmenaza(slug)} · ${m.cis}`,
            m.cia,
        );
        V.vistaGuia(this.contenido, {
            markdown: md,
            url: m.url,
            slug,
            titulo: `${m.alias} (${tipoAmenaza(slug)})`,
            onVolver: () => this.mostrarModulo(this.moduloIdx),
        });
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    mostrarModulo(idx) {
        if (idx === undefined || idx === null) return;
        this.cerrarMenu();
        this.vista = 'modulo';
        this.moduloIdx = idx;
        const slug = this.catalogo.slugDe(idx);
        const m = this.catalogo.porSlug(slug);
        if (!m) return;
        this._header(
            m.alias,
            `${tipoAmenaza(slug)} · ${m.cis}`,
            m.cia,
        );
        V.vistaModulo(this.contenido, {
            modulo: m,
            onAbrirSwagger: () => this.abrirSwaggerModulo(),
        });
        this._pintarLuchar();
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    mostrarActual() {
        if (this.vista === 'tutorial') {
            this.mostrarTutorial();
        } else if (this.vista === 'guia' && this.moduloIdx !== null) {
            this.mostrarGuia();
        } else if (this.vista === 'modulo' && this.moduloIdx !== null) {
            this.mostrarModulo(this.moduloIdx);
        } else if (this.vista === 'mapa' && this.mapaMundo !== null) {
            this.mostrarMapa(this.mapaMundo);
        } else if (this.vista === 'minijuegos') {
            this.mostrarMinijuegos();
        } else if (this.vista === 'jefes') {
            this.mostrarJefes();
        } else if (this.vista === 'combate' && this.combate !== null) {
            this.mostrarCombate();
        } else if (this.vista === 'portada') {
            this.mostrarPortada();
        } else {
            this.mostrarMenu();
        }
    }

    irSiguiente() {
        const slug = this.prog.siguienteCapitulo(this.campana);
        this.mostrarModulo(this.idxPorSlug.get(slug));
    }

    // ── Acciones LUCHAR / GUÍA ────────────────────────────────────────
    accGuia() {
        if (this.moduloIdx === null) return;
        if (this.vista === 'guia') {
            this.mostrarModulo(this.moduloIdx);
        } else {
            this.mostrarGuia();
        }
    }

    accLuchar() {
        if (this.moduloIdx === null || this.ejecutando) return;
        const slug = this.catalogo.slugDe(this.moduloIdx);
        const m = this.catalogo.porSlug(slug);
        const client = new ModuleClient(slug, m.port);
        const c = new Combate(slug, client, undefined, Math.random);
        this.combate = c;
        this._bitacoraRegistrada = 0;
        this.animCombate = { accion: 'entrada' };
        c.bitacora.push(`[${m.alias}] ${m.salon}. El bicho emerge en la arena...`);
        this._trabajo(async () => {
            try {
                await c.emerger();
            } catch (err) {
                c._registrar(`[ERROR] API local ${slug} (:${m.port}): ${err.message}`);
            }
            this._logBitacoraNueva();
        }, () => this.mostrarCombate());
    }

    /** Vuelca a la bitácora del combate/registro solo las líneas nuevas (sin duplicar). */
    _logBitacoraNueva() {
        const c = this.combate;
        if (!c) return;
        const desde = this._bitacoraRegistrada || 0;
        for (const linea of c.bitacora.slice(desde)) this.log(linea);
        this._bitacoraRegistrada = c.bitacora.length;
    }

    // ── Combate ───────────────────────────────────────────────────────
    mostrarCombate() {
        const c = this.combate;
        if (!c) return;
        this.cerrarMenu();
        this.vista = 'combate';
        const m = this.catalogo.porSlug(c.slug);
        const anim = this.animCombate;
        this.animCombate = null;
        this._header(
            m.alias,
            `${tipoAmenaza(c.slug)} · ${m.cis}`,
            m.cia,
        );
        V.vistaCombate(this.contenido, {
            modulo: m,
            slug: c.slug,
            heroeHp: c.heroeHp,
            enemigoHp: c.enemigoHp,
            bitacora: c.bitacora.slice(),
            terminado: c.terminado,
            telemetria: c.telemetria(),
            analizado: c.analizado,
            anim,
            ocupado: this.ejecutando,
            animar: Boolean(this.prog.anim),
            onAtacar: () => this.atacar(),
            onAnalizar: () => this.analizar(),
            onParchar: () => this.parchar(),
            onCapturar: () => this.capturar(),
            onVolver: () => {
                if (this.moduloIdx !== null) this.mostrarModulo(this.moduloIdx);
                else this.mostrarMenu();
            },
            onReintentar: () => this.accLuchar(),
        });
        this._pintarLuchar();
        this._scrollContenidoTop();
        this.focus.desactivar();
    }

    _renderCombate() {
        if (this.vista === 'combate' && this.combate) this.mostrarCombate();
    }

    _pausaCombate() {
        const ms = this.prog.anim ? 700 : 140;
        return new Promise((resolve) => { setTimeout(resolve, ms); });
    }

    async _turnoEnemigoAnimado() {
        const c = this.combate;
        if (!c || c.terminado) return;
        const antes = c.heroeHp;
        await c.turnoEnemigo();
        const dano = Math.max(0, antes - c.heroeHp);
        this.animCombate = { accion: 'enemigo', dano };
        this._logBitacoraNueva();
        this._renderCombate();
        await this._pausaCombate();
    }

    _finAccionCombate() {
        this._logBitacoraNueva();
        if (this.vista === 'combate' && this.combate) {
            this.animCombate = null;
            this.mostrarCombate();
        }
    }

    atacar() {
        const c = this.combate;
        if (!c || this.ejecutando || c.terminado) return;
        this._trabajo(async () => {
            const antes = c.enemigoHp;
            await c.atacar();
            const dano = Math.max(0, antes - c.enemigoHp);
            this.animCombate = { accion: 'atacar', dano };
            this._logBitacoraNueva();
            this._renderCombate();
            await this._pausaCombate();
            if (c.terminado === null) await this._turnoEnemigoAnimado();
        }, () => this._finAccionCombate());
    }

    analizar() {
        const c = this.combate;
        if (!c || this.ejecutando || c.terminado) return;
        this._trabajo(async () => {
            const yaAnalizado = c.analizado;
            c.analizar();
            this.animCombate = { accion: 'analizar', nuevo: !yaAnalizado };
            this._logBitacoraNueva();
            this._renderCombate();
            await this._pausaCombate();
            if (c.terminado === null) await this._turnoEnemigoAnimado();
        }, () => this._finAccionCombate());
    }

    parchar() {
        const c = this.combate;
        if (!c || this.ejecutando || c.terminado) return;
        this._trabajo(async () => {
            const antesHeroe = c.heroeHp;
            const antesEnemigo = c.enemigoHp;
            await c.parchar();
            const curacion = Math.max(0, c.heroeHp - antesHeroe);
            const dano = Math.max(0, antesEnemigo - c.enemigoHp);
            this.animCombate = { accion: 'parchar', curacion, dano };
            this._logBitacoraNueva();
            this._renderCombate();
            await this._pausaCombate();
            if (c.terminado === null) await this._turnoEnemigoAnimado();
        }, () => this._finAccionCombate());
    }

    capturar() {
        const c = this.combate;
        if (!c || this.ejecutando || c.terminado) return;
        this._trabajo(async () => {
            const exito = c.capturar();
            this.animCombate = { accion: 'capturar', exito };
            this._logBitacoraNueva();
            if (exito) {
                const m = this.catalogo.porSlug(c.slug);
                this.prog.registrarMinijefe(c.slug, true, 0, 0, 1, 1);
                if (!this.prog.sombra.includes(c.slug)) this.prog.sombra.push(c.slug);
                await this._guardarProg();
                this.log(`[SOMBRA] ${m.alias} purificado en combate.`);
            }
            this._renderCombate();
            await this._pausaCombate();
        }, () => this._finAccionCombate());
    }

    // ── Quiz: cierre, sombras, megajefes y panteón ───────────────────
    async alCerrarQuiz(slug, datos) {
        const m = this.catalogo.porSlug(slug);
        const nuevoCien = this.prog.registrarMinijefe(
            slug, datos.aprobado, datos.pistas_total, datos.fallos,
            datos.correctas, datos.total,
        );
        await this._guardarProg();
        if (nuevoCien) {
            this.log(`[SOMBRA] ${m.alias} se une a tu equipo. Puedes rejugarlo desde JEFES.`);
        }
        for (const [mundo, slugs] of this.mundos) {
            const completo = slugs.every((s) => this.prog.minijefe[s]?.ok);
            if (completo && !this.prog.megajefe[mundo]) {
                this.prog.registrarMegajefe(mundo);
                await this._guardarProg();
                this.log(`[MEGAJEFE] Historia ${mundo} superada. Panteón desbloqueado en JEFES.`);
            }
        }
        this.refrescarJefeActivo();
        this.mostrarActual();
    }

    iniciarPanteon(mundo) {
        const slugs = this.mundos.get(mundo) || [];
        const cola = slugs.filter((s) => this.catalogo.porSlug(s)?.quiz);
        if (!cola.length) return;
        this.log(`[PANTEÓN] Avalancha ${mundo}: ${cola.length} jefes en difícil, sin piedad.`);

        const siguiente = async (i) => {
            if (i >= cola.length) {
                this.prog.panteon[mundo] = true;
                await this._guardarProg();
                this.log(`[PANTEÓN] ${mundo} superado. Leyenda de la red.`);
                this.mostrarActual();
                return;
            }
            const slug = cola[i];
            try {
                const data = await ApiBackend.getQuiz(slug);
                abrirDesafio({
                    slug,
                    desafios: data.desafios || [],
                    dificultades: data.dificultades,
                    dificultadFija: 'dificil',
                    onFinalizar: (s, d) => {
                        const p = this.alCerrarQuiz(s, d);
                        if (d.aprobado) {
                            Promise.resolve(p).then(() => {
                                setTimeout(() => { siguiente(i + 1); }, 400);
                            });
                        } else {
                            const alias = this.catalogo.porSlug(s).alias;
                            this.log(`[PANTEÓN] Caíste ante ${alias}. Reintenta desde JEFES.`);
                        }
                    },
                });
            } catch (err) {
                this.log(`[ERROR] panteón ${slug}: ${err.message}`);
            }
        };
        siguiente(0);
    }

    // ── Swagger overlay ───────────────────────────────────────────────
    abrirSwaggerModulo() {
        if (this.moduloIdx === null || this.swaggerCerrar) return;
        const slug = this.catalogo.slugDe(this.moduloIdx);
        const m = this.catalogo.porSlug(slug);
        const client = new ModuleClient(slug, m.port);
        this.swaggerCerrar = abrirSwagger(m, client, () => {
            this.swaggerCerrar = null;
        });
    }

    // ── Modales (tk/main.py::_abrir_modal / _cerrar_modal) ────────────
    _teclaEscape() {
        if (this.modal) {
            this.cerrarModal();
        } else if (this.vista === 'portada') {
            this.abrirModal('salir');
        }
    }

    abrirModal(tipo, conAdmin = false) {
        if (this.modal) return;
        this._focoPrevio = {
            items: this.focus.items.slice(),
            active: this.focus.active,
        };
        if (this.vista === 'portada' && this.portadaEl) {
            this.portadaEl.classList.add('modal-abierto');
        }

        let res;
        if (tipo === 'salir') {
            res = abrirModalSalir({
                onConfirmar: () => this.confirmarSalida(),
                onCancelar: () => this.cerrarModal(),
            });
        } else {
            res = abrirModalOpciones({
                prog: this.prog,
                conAdmin,
                rutas: this.rutas,
                onSonido: () => this.toggleSonido(),
                onEscala: (delta) => this.cambiarEscala(delta),
                onCompleta: () => this.toggleCompleta(),
                onAnim: () => this.toggleAnim(),
                onCerrar: () => this.cerrarModal(),
                onResetArena: () => this.resetArenaTrabajo(),
                onResetProgreso: () => this.modalResetProgreso(),
                onCambiarPagina: (idx, botonesPagina) => {
                    if (!this.modal) return;
                    this.modal.botones = botonesPagina;
                    const conTabs = Boolean(this.modal.paginas && this.modal.paginas.length > 1);
                    this.focus.usar(botonesPagina, conTabs ? 2 : 0);
                },
            });
        }

        this.modal = { tipo, conAdmin, ...res };
        const todos = [];
        const vistos = new Set();
        const listas = res.paginas ? res.paginas.flat() : res.botones;
        for (const b of listas) {
            if (!vistos.has(b)) {
                vistos.add(b);
                todos.push(b);
            }
        }
        for (const item of todos) this.focus.registrar(item);

        // SALIR: foco en CANCELAR. OPCIONES: primer control tras las pestañas.
        this.focus.usar(res.botones, conAdmin ? 2 : 0);
    }

    cerrarModal() {
        if (!this.modal) return;
        const modal = this.modal;
        this.modal = null;
        modal.el.remove();
        if (this.portadaEl) this.portadaEl.classList.remove('modal-abierto');

        if (this._escalaCambiada) {
            this._escalaCambiada = false;
            if (this.vista === 'portada') {
                this.mostrarPortada();
            } else {
                this.mostrarActual();
            }
            return;
        }
        if (this.vista === 'portada' && this.portadaEl) {
            const prev = this._focoPrevio;
            if (prev && prev.items.length) {
                this.focus.usar(prev.items, prev.active);
            } else if (this.portadaBotones.length) {
                this.focus.usar(this.portadaBotones, 0);
            }
        } else {
            this.focus.desactivar();
        }
        this._focoPrevio = null;
    }

    confirmarSalida() {
        if (this.modal) {
            const modal = this.modal;
            this.modal = null;
            modal.el.remove();
        }
        this.focus.desactivar();
        const salir = h('div', { class: 'exit-root' },
            h('div', { class: 'exit-panel' },
                h('div', { class: 'exit-titulo', text: 'EASML — SESIÓN FINALIZADA' }),
                h('div', {
                    class: 'exit-texto',
                    text: 'El progreso se guarda automáticamente. Puedes cerrar esta pestaña.',
                }),
                h('button', {
                    type: 'button',
                    class: 'quiz-cerrar',
                    text: 'VOLVER A LA PORTADA',
                    on: { click: () => { salir.remove(); this.mostrarPortada(); } },
                }),
            ),
        );
        document.body.appendChild(salir);
    }

    // ── Ajustes (tk/main.py::_toggle_* / _cambiar_escala) ────────────
    toggleSonido() {
        const activar = !this.prog.sonido;
        this.prog.sonido = activar;
        this._guardarProg();
        if (activar) this._tocarSonido('toggle');
        return activar;
    }

    toggleAnim() {
        this.prog.anim = !this.prog.anim;
        this._guardarProg();
        return this.prog.anim;
    }

    toggleCompleta() {
        this.prog.pantalla_completa = !this.prog.pantalla_completa;
        this._aplicarPantallaCompleta(this.prog.pantalla_completa);
        this._guardarProg();
        return this.prog.pantalla_completa;
    }

    cambiarEscala(delta) {
        this.prog.ui_scale = T.fijarEscala(this.prog.ui_scale + delta);
        this._guardarProg();
        this._escalaCambiada = true;
        return this.prog.ui_scale;
    }

    resetArenaTrabajo() {
        this._trabajo(async () => {
            const res = await ApiBackend.resetArena();
            for (const linea of res.lineas || []) this.log(linea);
        });
    }

    async modalResetProgreso() {
        try {
            const data = await ApiBackend.resetProgreso();
            this.prog = new ProgresoCampania(data);
        } catch (err) {
            this.log(`[ERROR] reset progreso: ${err.message}`);
            return;
        }
        T.fijarEscala(this.prog.ui_scale);
        this._aplicarPantallaCompleta(Boolean(this.prog.pantalla_completa));
        this.cerrarModal();
        this.mostrarActual();
    }
}

const app = new LaboratorioApp();
window.__easml = app;
app.iniciar();
