"""Markdown-lite sobre `tk.Text` con tags (sin dependencias).

Cubre lo que usan los README del laboratorio: títulos, negrita, código
inline y en bloque, listas, citas, enlaces como texto e imágenes como
marcador (la Guía no incrusta SVG/JPG; muestra su ruta para abrirla en disco).
"""

import re
import tkinter as tk

from app.adaptadores.tk import theme as T

_NEGRITA = re.compile(r"\*\*(.+?)\*\*")
_CODIGO = re.compile(r"`([^`]+)`")
_ENLACE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_IMAGEN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def _tags(texto: tk.Text) -> None:
    if getattr(texto, "_md_configurado", False):
        return
    texto._md_configurado = True  # type: ignore[attr-defined]
    texto.tag_config("h1", font=T.fuente(18, True), foreground=T.TEXTO, spacing1=10, spacing3=4)
    texto.tag_config("h2", font=T.fuente(15, True), foreground=T.ACCENT, spacing1=8, spacing3=3)
    texto.tag_config("h3", font=T.fuente(13, True), foreground=T.TEXTO, spacing1=6, spacing3=2)
    texto.tag_config("negrita", font=T.fuente(12, True))
    texto.tag_config("codigo", font=T.fuente(11), foreground=T.AMARILLO)
    texto.tag_config("bloque", font=T.fuente(11), foreground=T.VERDE)
    texto.tag_config("cita", font=T.fuente(12), foreground=T.TEXTO_DIM)
    texto.tag_config("imagen", font=T.fuente(11), foreground=T.MORADO)
    texto.tag_config("enlace", font=T.fuente(12), foreground=T.AZUL)


def _inline(texto: tk.Text, linea: str) -> None:
    """Inserta una línea aplicando **negrita**, `código` y [enlaces](url)."""
    # Enlaces primero: se conserva solo el texto visible.
    linea = _ENLACE.sub(lambda m: m.group(1), linea)
    pos = 0
    while pos < len(linea):
        m_negrita = _NEGRITA.search(linea, pos)
        m_codigo = _CODIGO.search(linea, pos)
        candidatos = [m for m in (m_negrita, m_codigo) if m]
        if not candidatos:
            texto.insert("end", linea[pos:])
            break
        m = min(candidatos, key=lambda x: x.start())
        texto.insert("end", linea[pos:m.start()])
        texto.insert("end", m.group(1), "negrita" if m is m_negrita else "codigo")
        pos = m.end()


def extraer_secciones(markdown_texto: str) -> list[tuple[str, str]]:
    """Divide el documento por títulos `#`/`##`: [(título, markdown_sección)].

    Es la adaptación a UI nativa: la Guía es un Listbox de secciones + un
    Text por sección, sin simular un render HTML completo.
    """
    secciones: list[tuple[str, list[str]]] = [("Introducción", [])]
    en_bloque = False
    for linea in markdown_texto.splitlines():
        if linea.strip().startswith("```"):
            en_bloque = not en_bloque
        if not en_bloque and (linea.startswith("# ") or linea.startswith("## ")):
            titulo = linea.lstrip("#").strip() or "Sección"
            secciones.append((titulo, [linea]))
        else:
            secciones[-1][1].append(linea)
    resultado = [(t, "\n".join(c)) for t, c in secciones
                 if t != "Introducción" or any(c.strip() for c in c)]
    return resultado or [("Guía", markdown_texto)]


def llenar_texto(texto: tk.Text, markdown_texto: str) -> None:
    """Renderiza TODO el documento (borra el contenido previo)."""
    _tags(texto)
    texto.config(state="normal")
    texto.delete("1.0", "end")
    en_bloque = False
    for linea in markdown_texto.splitlines():
        if linea.strip().startswith("```"):
            en_bloque = not en_bloque
            continue
        if en_bloque:
            texto.insert("end", linea + "\n", "bloque")
            continue
        m_img = _IMAGEN.search(linea)
        if m_img:
            texto.insert("end", f"[Imagen: {m_img.group(1) or 'diagrama'} — {m_img.group(2)}]\n", "imagen")
            continue
        if not linea.strip():
            texto.insert("end", "\n")
            continue
        if linea.strip() == "---":
            texto.insert("end", "\n")
            continue
        tag = None
        resto = linea
        for prefijo, nombre in (("### ", "h3"), ("## ", "h2"), ("# ", "h1")):
            if linea.startswith(prefijo):
                tag, resto = nombre, linea[len(prefijo):]
                break
        if tag:
            _inline(texto, resto)
            texto.insert("end", "\n", tag)
        elif linea.startswith(">"):
            _inline(texto, linea.lstrip(">").strip())
            texto.insert("end", "\n", "cita")
        else:
            _inline(texto, linea)
            texto.insert("end", "\n")
    texto.config(state="disabled")
