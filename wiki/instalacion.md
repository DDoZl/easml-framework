# Instalación y despliegue

El laboratorio corre sin permisos de administrador: la GUI es **Tkinter**
(biblioteca estándar de Python, sin dependencias que instalar). Si no quieres
instalar nada, usa los [binarios portables](descargas.md).

## Requisitos previos

- **Python 3.10+** (la CI cubre 3.10–3.12).
- En Linux, el paquete del sistema que provee Tk (en Arch ya viene con
  `python`; veréstalo con `python -c "import tkinter"`).

## Configuración en 3 pasos

```bash
git clone https://github.com/DDoZl/easml-framework.git
cd easml-framework
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt   # sin dependencias de runtime (solo stdlib)
```

## Preparación del terreno de pruebas

```bash
python core/lab_setup.py          # genera directorio_pruebas/ (12 archivos)
python -m app                     # abre la GUI Tkinter
python core/lab_setup.py --clean  # al finalizar: purga la arena (no el progreso)
```

Siguiente paso: [manual de la interfaz](interfaz.md).
