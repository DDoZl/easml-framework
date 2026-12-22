# Laboratorio de Malware Educativo

Repositorio académico para el estudio de amenazas de seguridad informática.
14 módulos independientes en Python, cada uno con simulación, defensa y
documentación, más un laboratorio-juego con GUI **Tkinter** (solo stdlib).

> **Solo para uso educativo en entorno controlado.** Nada sale de
> `directorio_pruebas/`; sin payloads reales ni red externa.

## Arquitectura del Laboratorio

![Arquitectura del laboratorio](img/arquitectura.svg)

- `app/` — paquete de la aplicación: `dominio/` (reglas puras), `aplicacion/`
  (casos de uso y puertos) y `adaptadores/` (disco, procesos y GUI Tk).
- `data/catalogo.json` + `contracts/v1/` — fuente de verdad neutral entre
  lenguajes (catálogo, progreso, eventos y protocolo `lab-script-v1`).
  Python es la incubadora de funcionalidades nuevas; TS/Rust/etc. se suman
  por los mismos puertos cuando el caso lo amerita.
- `core/` — `lab_setup.py` (único generador de la arena) y `base_module.py`.
- `modulos/` — 14 amenazas sin prefijo numérico; cada una es un script
  autónomo (simulación + defensa), ejecutado como proceso separado.
- `modulos/common/` — utilidades compartidas (`paths`, `salida`, `archivos`,
  `runtime`, `generators`); `utils.py` es fachada compatible.

## Requisitos e inicio rápido

- **Python 3.10+** con Tkinter (stdlib; en Linux, el paquete del sistema que
  lo provee: `python -c "import tkinter"`). Sin dependencias de runtime.

```bash
python core/lab_setup.py     # 1. genera la arena de pruebas (12 archivos)
python -m app                # 2. abre la GUI Tkinter
python core/lab_setup.py --clean   # 3. al finalizar (no borra tu progreso)
```

## Módulos y Matriz de Gobernanza (CIA vs. CIS)

Fuente de verdad: `data/catalogo.json`. Cada módulo incluye el script de
simulación, el de remediación (nombre propio por módulo) y su README teórico.

| # | Módulo | Scripts | Pilar CIA | Control CIS |
|---|---|---|---|---|
| **10** | [fileless](modulos/fileless/) | fileless.py + `inspeccion_de_memoria_volatile.py` | **Integridad** | **CIS 2 — Inventario de Activos** |
| **03** | [keylogger](modulos/keylogger/) | keylogger.py + `cazador_de_amenazas.py` | **Confidencialidad** | **CIS 3 — Proteccion de Datos** |
| **09** | [steganography](modulos/steganography/) | steganography.py + `analisis_esteganografico.py` | **Confidencialidad** | **CIS 3 — Proteccion de Datos** |
| **06** | [backdoor](modulos/backdoor/) | backdoor.py + `auditoria_de_persistencia.py` | **Confidencialidad** | **CIS 4 — Seguridad de Dispositivos** |
| **05** | [trojan](modulos/trojan/) | trojan.py + `inspeccion_de_contenido.py` | **Integridad** | **CIS 7 — Proteccion Email/Web** |
| **11** | [logic_bomb](modulos/logic_bomb/) | logic_bomb.py + `analisis_de_desencadenadores.py` | **Disponibilidad** | **CIS 7 — Proteccion Email/Web** |
| **07** | [rootkit](modulos/rootkit/) | rootkit.py + `monitoreo_del_kernel_ganchos.py` | **Integridad** | **CIS 8 — Auditoria de Cuentas** |
| **12** | [cryptominer](modulos/cryptominer/) | cryptominer.py + `monitoreo_de_recursos_cpu.py` | **Disponibilidad** | **CIS 8 — Auditoria de Cuentas** |
| **02** | [wiper](modulos/wiper/) | wiper.py + `auditoria_de_integridad.py` | **Disponibilidad** | **CIS 10 — Copias de Seguridad** |
| **01** | [ransomware](modulos/ransomware/) | ransomware.py + `respuesta_a_incidentes.py` | **Disponibilidad** | **CIS 11 — Recuperacion de Datos** |
| **04** | [worm](modulos/worm/) | worm.py + `monitoreo_de_red.py` | **Disponibilidad** | **CIS 13 — Monitoreo y Defensa de Red** |
| **08** | [botnet](modulos/botnet/) | botnet.py + `mitigacion_ddos_filtros.py` | **Disponibilidad** | **CIS 13 — Monitoreo y Defensa de Red** |
| **14** | [dns_tunneling](modulos/dns_tunneling/) | dns_tunneling.py + `deteccion_de_anomalias_dns.py` | **Confidencialidad** | **CIS 13 — Monitoreo y Defensa de Red** |
| **13** | [supply_chain](modulos/supply_chain/) | supply_chain.py + `verificacion_de_dependencias_sca.py` | **Integridad** | **CIS 15 — Seguridad de Servidores** |

## Flujo de ejecución

![Flujo de ejecución](img/flujo-ejecucion.svg)

Cada script cumple el protocolo `lab-script-v1` (`contracts/v1/protocolo-scripts.md`):
`--help`, `--clean`, salida por líneas y confinamiento al laboratorio.

## Principios de diseño

![Principios de diseño](img/principios-diseno.svg)

## Uso en aula

1. Clonar el repositorio y preparar la arena (`python core/lab_setup.py`).
2. Abrir la GUI (`python -m app`) y completar el tutorial/modo historia.
3. Por módulo: Simular → observar la consola → Defensa → Guía teórica.
4. Al finalizar: `python core/lab_setup.py --clean`.

La documentación extendida vive en [GitHub Wiki](https://github.com/DDoZl/easml-framework/wiki) y los requisitos
funcionales/trazabilidad en [`docs/REQUISITOS.md`](docs/REQUISITOS.md).

## App de escritorio (Electron)

MVP en [`desktop/`](desktop/README.md): Electron abre la SPA en una ventana
aislada y un sidecar Python (`scripts/desktop_sidecar.py`) sirve backend y
APIs locales en un solo proceso. Requiere Python 3.10+ y Node/npm.

```bash
cd desktop
npm install
npm start
```

Los datos (`lab_data/easml.db`, `directorio_pruebas/`) se guardan en el
directorio de datos de usuario de Electron. Pendiente: empaquetado con
PyInstaller + `electron-builder` para Windows/Linux/macOS.

## Descargas sin instalar Python

Binarios por release en
[GitHub Releases](https://github.com/DDoZl/easml-framework/releases)
(`EASML-windows.zip`, `easml-linux.tar.gz`, `easml-macos.zip`).
Ver [la página Descargas de la wiki](https://github.com/DDoZl/easml-framework/wiki/Descargas).

## Imagen Docker para devs

Build y tests reproducibles sin depender del host (baseline x86-64, apto
para CPUs sin AVX como el Celeron N4100):

```bash
docker build -t easml-dev .
docker run --rm easml-dev xvfb-run -a python -m unittest discover tests
docker run --rm -v "$PWD/dist:/app/dist" easml-dev python scripts/build.py
docker run --rm -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix easml-dev  # GUI X11/XWayland
```

## Licencia

MIT — Uso exclusivamente educativo y académico.
