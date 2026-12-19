# Política de seguridad

## Versiones soportadas

| Versión | Soporte |
|---|---|
| `1.0.1B` (fase B, actual) | ✅ |
| `main` (desarrollo) | ✅ |
| Fase A (`v5.x` y anteriores) | ❌, sin soporte |

Solo se corrige la versión vigente y el desarrollo en `main`. Las correcciones
se publican como nuevo tag de la fase B.

## Reportar una vulnerabilidad

**No abras un issue público.** Usa el reporte privado de GitHub:
[Create a security advisory](https://github.com/DDoZl/easml-framework/security/advisories/new)
(pestaña **Security** del repositorio).

Incluye, si es posible:

- Versión/tag y sistema operativo donde lo reprodujiste.
- Pasos exactos para reproducir (incluye el módulo y los comandos usados).
- Impacto: qué archivo, ruta o proceso salió del confinamiento esperado.
- Logs relevantes de `lab_data/logs/` (sin datos personales).

Intentaremos acusar recibo y confirmar el alcance en un plazo razonable, y
coordinaremos la divulgación contigo antes de publicar el aviso y el fix.
No divulgues el hallazgo públicamente hasta que exista corrección.

La investigación de buena fe dentro de este alcance es bienvenida: no
perseguiremos acciones legales contra quien reporte de buena fe.

## Alcance

EASML es un **laboratorio educativo de malware simulado**: los scripts
producen efectos destructivos *ficticios y confinados* dentro de
`directorio_pruebas/` y `lab_data/` por diseño. Eso no es una vulnerabilidad.

Sí son vulnerabilidades (ejemplos, no exhaustivo):

- Escritura, borrado o ejecución **fuera** de `directorio_pruebas/` y
  `lab_data/` (path traversal, symlinks, rutas manipuladas vía entorno).
- Persistencia, red externa o payloads reales escapados de la simulación.
- Omisión de las guardas de confinamiento en `cleanup`/`--clean` o en el
  ejecutor de scripts (subprocess/`runpy`).
- Fuga de credenciales o secretos en el binario empaquetado o el repo.
- Vulnerabilidades conocidas en dependencias del build (PyInstaller/Tk).

Nota: la CI de seguridad (Bandit) excluye a propósito los 14 scripts de
simulación de `modulos/`: son malware simulado con fines educativos, no
código productivo. Los patrones típicos de esos scripts, confinados a la
arena, quedan fuera de alcance; su interacción con el *runner* y las rutas
sí puede reportarse.
