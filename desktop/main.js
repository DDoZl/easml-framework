'use strict';

/*
 * EASML Desktop — contenedor Electron.
 *
 * Lanza el sidecar Python (`scripts/desktop_sidecar.py`), espera la línea
 * `EASML_READY <url>` por stdout y abre una ventana aislada apuntando a esa
 * URL local. Al salir, termina el sidecar. Los datos viven en userData.
 */

const { app, BrowserWindow, dialog, shell } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');

const RAIZ_REPO = path.resolve(__dirname, '..');
const TIMEOUT_ARRANQUE_MS = 30000;

let sidecar = null;
let ventana = null;
let urlApp = null;
let cerrando = false;
let falloNotificado = false;

function resolverPython() {
    if (process.env.EASML_PYTHON) return process.env.EASML_PYTHON;
    return process.platform === 'win32' ? 'python' : 'python3';
}

function resolverSidecar() {
    if (process.env.EASML_SIDECAR) return process.env.EASML_SIDECAR;
    return path.join(RAIZ_REPO, 'scripts', 'desktop_sidecar.py');
}

function resolverHome() {
    if (process.env.EASML_HOME) return process.env.EASML_HOME;
    return path.join(app.getPath('userData'), 'laboratorio');
}

function fallar(error) {
    if (falloNotificado || cerrando) return;
    falloNotificado = true;
    cerrando = true;
    const mensaje = error && error.message ? error.message : String(error);
    console.error('[desktop] error fatal:', mensaje);
    dialog.showErrorBox('EASML no pudo iniciar', mensaje);
    if (sidecar && sidecar.exitCode === null && !sidecar.killed) {
        sidecar.kill();
    }
    app.quit();
}

function crearVentana(url) {
    ventana = new BrowserWindow({
        width: 1200,
        height: 720,
        minWidth: 900,
        minHeight: 600,
        center: true,
        backgroundColor: '#0D0F14',
        title: 'EASML — Laboratorio Educativo de Malware',
        webPreferences: {
            contextIsolation: true,
            nodeIntegration: false,
            sandbox: true,
            webSecurity: true,
            spellcheck: false,
        },
    });
    ventana.removeMenu();

    ventana.webContents.setWindowOpenHandler(({ url: destino }) => {
        if (/^https?:\/\//i.test(destino)) {
            shell.openExternal(destino);
        }
        return { action: 'deny' };
    });

    ventana.webContents.on('will-navigate', (evento, destino) => {
        let origenPermitido;
        let origenDestino;
        try {
            origenPermitido = new URL(url).origin;
            origenDestino = new URL(destino).origin;
        } catch (_error) {
            evento.preventDefault();
            return;
        }
        if (origenDestino === origenPermitido) return;
        evento.preventDefault();
        try {
            const protocolo = new URL(destino).protocol;
            if (protocolo === 'http:' || protocolo === 'https:') {
                shell.openExternal(destino);
            }
        } catch (_error) { /* ignorar */ }
    });

    ventana.on('closed', () => {
        ventana = null;
    });

    ventana.loadURL(url).catch((error) => {
        fallar(new Error(`No se pudo cargar ${url}: ${error.message}`));
    });
}

function lanzarSidecar(home) {
    const comando = resolverPython();
    const script = resolverSidecar();
    const env = { ...process.env, PYTHONUNBUFFERED: '1' };
    delete env.ELECTRON_RUN_AS_NODE;

    console.log(`[desktop] sidecar: ${comando} ${script}`);
    console.log(`[desktop] home: ${home}`);

    return spawn(
        comando,
        [script, '--home', home, '--port', '0', '--vigilar-padre'],
        {
            cwd: RAIZ_REPO,
            env,
            stdio: ['pipe', 'pipe', 'pipe'],
            windowsHide: true,
        },
    );
}

function seguirSidecar(hijo) {
    let listo = false;
    const timeout = setTimeout(() => {
        if (!listo) {
            fallar(new Error(
                `El sidecar no anunció EASML_READY en ${TIMEOUT_ARRANQUE_MS / 1000}s`,
            ));
        }
    }, TIMEOUT_ARRANQUE_MS);

    const lineas = readline.createInterface({ input: hijo.stdout });
    lineas.on('line', (linea) => {
        const limpia = linea.trim();
        if (!listo) {
            const match = /^EASML_READY\s+(\S+)$/.exec(limpia);
            if (match) {
                listo = true;
                clearTimeout(timeout);
                urlApp = match[1];
                crearVentana(urlApp);
                return;
            }
        }
        if (limpia) console.log(`[sidecar] ${limpia}`);
    });

    hijo.stderr.on('data', (trozo) => {
        const texto = trozo.toString().trimEnd();
        if (texto) console.error(`[sidecar:err] ${texto}`);
    });

    hijo.on('error', (error) => {
        clearTimeout(timeout);
        fallar(new Error(`No se pudo lanzar Python (${resolverPython()}): ${error.message}`));
    });

    hijo.on('exit', (codigo, senal) => {
        clearTimeout(timeout);
        sidecar = null;
        if (cerrando) return;
        if (!listo) {
            fallar(new Error(`El sidecar terminó antes de estar listo (código ${codigo})`));
            return;
        }
        console.log(`[desktop] sidecar terminó (código=${codigo}, señal=${senal})`);
        app.quit();
    });
}

function iniciar() {
    const home = resolverHome();
    try {
        fs.mkdirSync(home, { recursive: true });
    } catch (error) {
        fallar(new Error(`No se pudo crear el directorio de datos ${home}: ${error.message}`));
        return;
    }
    sidecar = lanzarSidecar(home);
    seguirSidecar(sidecar);
}

if (!app.requestSingleInstanceLock()) {
    app.quit();
} else {
    app.on('second-instance', () => {
        if (!ventana) return;
        if (ventana.isMinimized()) ventana.restore();
        ventana.focus();
    });

    app.whenReady().then(iniciar);

    app.on('activate', () => {
        if (BrowserWindow.getAllWindows().length === 0 && urlApp) {
            crearVentana(urlApp);
        }
    });

    app.on('window-all-closed', () => {
        if (process.platform !== 'darwin') app.quit();
    });

    app.on('before-quit', () => {
        cerrando = true;
        if (sidecar && sidecar.exitCode === null && !sidecar.killed) {
            sidecar.kill();
        }
    });

    for (const senal of ['SIGINT', 'SIGTERM']) {
        process.on(senal, () => app.quit());
    }
}
