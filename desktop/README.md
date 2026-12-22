# EASML Desktop (Electron)

Contenedor de escritorio para la SPA de EASML. Electron solo abre la ventana;
el backend y las APIs simuladas corren en un **sidecar Python**
(`scripts/desktop_sidecar.py`).

## Requisitos

- Python 3.10+ en el `PATH` (`python3` en Linux/macOS, `python` en Windows).
- Node.js + npm para desarrollo.
- `npm install` descarga Electron y extrae el zip con `python3 -m zipfile`
  (`preparar-electron.js`): el extractor nativo de Electron usa AVX y muere
  con SIGILL en CPUs sin AVX como el Celeron N4100.

## Uso

```bash
cd desktop
npm install
npm start
```

Variables opcionales: `EASML_PYTHON` (intérprete), `EASML_HOME` (datos) y
`EASML_SIDECAR` (ruta al script Python).

## Cómo funciona

1. Electron crea un directorio de datos en `app.getPath('userData')/laboratorio`
   y lanza el sidecar con `--home <ruta> --port 0`.
2. El sidecar levanta el backend en un puerto libre y las APIs de módulos en
   `localhost:8001…8014`; imprime `EASML_READY http://127.0.0.1:<puerto>`.
3. Electron abre una `BrowserWindow` aislada (`contextIsolation`, `sandbox`,
   sin `nodeIntegration`) apuntando a esa URL.
4. Al cerrar la app, el proceso Python se termina; `lab_data/easml.db` y
   `directorio_pruebas/` quedan en el directorio de datos del usuario.

## Estado

MVP funcional para desarrollo en Linux. Pendientes: congelar el sidecar con
PyInstaller y generar instaladores Windows/Linux/macOS con `electron-builder`.
