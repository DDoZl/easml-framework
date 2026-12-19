# Manual de la interfaz (Tkinter)

La GUI (`app/adaptadores/tk/`, lanzada con `python -m app`) es Tkinter
estándar: los scripts corren en hilos y sus eventos vuelven a la UI por una
cola, así la ventana nunca se congela mientras una simulación trabaja.

```bash
python -m app            # ventana desktop
python -m app --help     # ayuda sin abrir ventana
python -m app --clean    # limpia la arena por CLI
```

## Anatomía de la pantalla

- **Portada:** título y accesos directos a jugar / cómo jugar.
- **Sidebar:** los 14 módulos con icono, agrupados por historia CIA, más
  Panel, Jugar, Jefes, Ajustes y Tutorial. Los DLC aparecen bloqueados salvo
  activación en Ajustes.
- **Header:** alias del módulo, icono del pilar CIA, era y salón.
- **Contenido:** modo historia, mapa de capítulos, ficha del módulo, guía
  (índice de secciones + texto del README), jefes/panteón, ajustes y combate.
- **Botonera:** `Setup` (amarillo), `Simular` (rojo), `Defensa` (azul),
  `Luchar` (cyan), `Clean` (verde), `Guía` (morado), `Juego` (naranja).
- **Consola:** salida en tiempo real, fondo oscuro y texto verde; errores y
  timeouts en rojo, con autoscroll.

## Flujo de trabajo

| Botón | Acción |
|---|---|
| Setup | Genera los archivos de prueba (`lab_setup.py`) |
| Simular | Ejecuta el script de simulación del módulo seleccionado |
| Defensa | Ejecuta el script de mitigación y restaura archivos |
| Luchar | Combate por turnos (ATACAR/ANALIZAR/PARCHEAR/CAPTURAR) |
| Clean | Vacía la consola y restaura la vista (la arena se limpia en Ajustes) |
| Guía | Muestra/oculta el README del módulo por secciones |
| Juego | Diálogo modal de desafíos (dificultad, pistas, puntaje ≥ 60%) |

Cada script de módulo además soporta `--help` y `--clean` por CLI. Ver
[gobernanza](gobernanza.md) para el marco teórico CIA/CIS.
