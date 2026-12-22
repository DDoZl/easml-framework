'use strict';

/*
 * Extrae el binario de Electron con Python zipfile en lugar del addon nativo
 * de @electron-internal/extract-zip, que usa instrucciones AVX y muere con
 * SIGILL en CPUs sin AVX (p. ej. Celeron N4100).
 *
 * Se ejecuta en `npm install` (postinstall). Si el binario ya está extraído
 * para la versión instalada, no hace nada.
 */

const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const DIR_ELECTRON = path.dirname(require.resolve('electron/package.json'));
const { downloadArtifact } = require(
    require.resolve('@electron/get', { paths: [DIR_ELECTRON] }),
);
const VERSION = JSON.parse(
    fs.readFileSync(path.join(DIR_ELECTRON, 'package.json'), 'utf8'),
).version;
const DIR_DIST = path.join(DIR_ELECTRON, 'dist');

function plataformaPath() {
    const plataforma = process.env.npm_config_platform || process.platform;
    switch (plataforma) {
        case 'darwin':
        case 'mas':
            return 'Electron.app/Contents/MacOS/Electron';
        case 'win32':
            return 'electron.exe';
        default:
            return 'electron';
    }
}

function python() {
    if (process.env.EASML_PYTHON) return process.env.EASML_PYTHON;
    return process.platform === 'win32' ? 'python' : 'python3';
}

function yaInstalado(rutaBinario) {
    try {
        const version = fs.readFileSync(path.join(DIR_DIST, 'version'), 'utf8').trim();
        if (version.replace(/^v/, '') !== VERSION) return false;
        const pathTxt = fs.readFileSync(path.join(DIR_ELECTRON, 'path.txt'), 'utf8').trim();
        if (pathTxt !== rutaBinario) return false;
        return fs.existsSync(path.join(DIR_DIST, rutaBinario));
    } catch (_error) {
        return false;
    }
}

async function main() {
    const rutaBinario = plataformaPath();
    if (yaInstalado(rutaBinario)) return;

    const plataforma = process.env.npm_config_platform || process.platform;
    const arco = process.env.npm_config_arch || process.arch;
    console.log(`[electron] descargando ${VERSION} (${plataforma}-${arco})…`);
    const zip = await downloadArtifact({
        version: VERSION,
        artifactName: 'electron',
        platform: plataforma,
        arch: arco,
    });

    fs.rmSync(DIR_DIST, { recursive: true, force: true });
    fs.mkdirSync(DIR_DIST, { recursive: true });
    const extract = spawnSync(
        python(),
        [
            '-c',
            'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])',
            zip,
            DIR_DIST,
        ],
        { stdio: 'inherit' },
    );
    if (extract.error) throw extract.error;
    if (extract.status !== 0) {
        throw new Error(`zipfile falló al extraer ${zip} (código ${extract.status})`);
    }

    const rutaSalida = path.join(DIR_DIST, rutaBinario);
    if (process.platform !== 'win32') {
        fs.chmodSync(rutaSalida, 0o755);
    }
    fs.writeFileSync(path.join(DIR_ELECTRON, 'path.txt'), rutaBinario);
    console.log(`[electron] listo en ${rutaSalida}`);
}

main().catch((error) => {
    console.error('[electron] no se pudo preparar el binario:', error.message);
    process.exit(1);
});
