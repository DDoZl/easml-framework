"""Dominio puro de EASML: sin Tk, sin disco, sin procesos.

Solo dataclasses y reglas. La estructura persistente vive en `contracts/v1/`
y `data/catalogo.json`; los adaptadores de disco/proceso están en
`app.adaptadores` y la UI en `app.adaptadores.tk`.
"""
