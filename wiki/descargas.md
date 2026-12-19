# Descargas

Usa el laboratorio **sin clonar ni instalar Python**: cada release publica
binarios listos en [GitHub Releases](https://github.com/DDoZl/easml-framework/releases).

| Sistema | Archivo | Formato |
|---|---|---|
| Windows 10/11 (64-bit) | `EASML-windows.zip` | Descomprimir y ejecutar `EASML/EASML.exe` |
| Linux (64-bit) | `easml-linux.tar.gz` | Descomprimir y ejecutar `./EASML/EASML` |
| macOS (Apple Silicon) | `easml-macos.zip` | Descomprimir y abrir `EASML/EASML` |

```bash
# Linux / macOS
tar -xzf easml-linux.tar.gz   # o: unzip easml-macos.zip
./EASML/EASML
```

El laboratorio portable guarda `directorio_pruebas/` y `lab_data/` **junto al
ejecutable** (no ensucia el sistema). Todo es reversible desde la app
(`--clean` nunca borra tu progreso de campaña).

> Nota: Windows SmartScreen y Gatekeeper pueden advertir por ser un binario
> sin firmar. Es el build automático del propio repositorio (workflow
> `release.yml`, PyInstaller); el código es 100% auditable aquí mismo.
