# Protocolo `lab-script-v1` (simulaciones y defensas)

Contrato neutral entre el laboratorio y cada script de `modulos/<slug>/`.
Lo cumplen los scripts Python actuales y cualquier implementación futura
(otro lenguaje) sin cambiar a los consumidores.

## Invocación

```text
<runtime> <script> [--help] [--clean]
```

- Sin argumentos: ejecuta la simulación (o la defensa, según el script).
- `--help` / `-h`: imprime descripción y fases; sale `0`. No toca la arena.
- `--clean`: elimina solo los artefactos propios; sale `0`.

## Entorno

| Variable | Efecto |
|---|---|
| `EASML_HOME` | Raíz escribible alternativa (arena + `lab_data/`). Si no está, se deriva del repo/ejecutable. |
| `EASML_RITMO` | `0` desactiva esperas entre fases (tests). Defecto `1`. |

El comportamiento no debe depender del `cwd` del llamante.

## Salida y códigos

- stdout UTF-8, una fase o línea por línea (`\n`); puede incluir ANSI
  (el consumidor limpia con `strip_ansi`).
- stderr solo para errores.
- `0` éxito · `1` rechazo de dominio (p. ej. arena no lista) · `2` uso incorrecto.

## Confinamiento

- Escritura únicamente dentro de `directorio_pruebas/` y `lab_data/logs/`.
- `--clean` nunca borra `lab_data/progreso.json` ni artefactos de otros módulos.
- Sin red externa y sin payloads reales: todo es simulación local.

## Eventos del ejecutor

La capa de aplicación envuelve la salida del proceso en eventos
`contracts/v1/eventos.schema.json` (`linea` | `fin` | `error`), serializables
a NDJSON para cualquier UI futura.
