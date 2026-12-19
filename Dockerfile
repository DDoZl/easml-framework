# Imagen de DESARROLLO reproducible de EASML (no es imagen de publicación).
#
# Por qué: el build de Linux debe ser baseline x86-64 (SSE2) para correr en
# CPUs sin AVX (p. ej. Celeron N4100). Compilando siempre en esta imagen
# (Debian bookworm) el resultado no depende del host ni del runner de CI.
#
# Usos:
#   docker build -t easml-dev .
#   docker run --rm easml-dev xvfb-run -a python -m unittest discover tests
#   docker run --rm -v "$PWD/dist:/app/dist" easml-dev python scripts/build.py
#   docker run --rm -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix easml-dev   # GUI (X11/XWayland)

FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Tk (GUI + tests con ventana bajo xvfb) y fuentes básicas.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tk8.6 tcl8.6 xvfb fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencias de runtime (hoy: ninguna, solo stdlib) + herramientas de dev
# (empaquetado/lint/análisis), que NO forman parte del runtime de la app.
COPY requirements.txt ./
RUN pip install -r requirements.txt pyinstaller ruff bandit pillow

COPY . .

CMD ["python", "-m", "app"]
