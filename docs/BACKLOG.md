# Backlog — EASML menú principal y pendientes

Registrado 2026-12-20. Lo implementado del menú (foco unificado,
modales SALIR/OPCIONES, escala global persistente, sonido/fullscreen
como preferencias) ya está en el código; acá solo queda lo pendiente.

## 1. Audio real con assets públicos
- Buscar assets de audio con licencia libre (CC0) para UI (confirmar,
  navegar, error); registrar licencia de cada archivo en el repo.
- Decidir backend de reproducción multiplataforma (stdlib no trae un
  player cómodo en Linux; evaluar opciones sin dependencias runtime nuevas).
- Recién ahí el toggle SONIDO deja de ser solo preferencia: hoy solo
  persiste y envuelve el gancho `tocar_sonido()` sin efecto.

## 2. Imágenes reales vs chibis IA (`assets/modulos`)
- Scan Commons parcial: libre reutilizable para NotPetya (PD), Morris
  (CC BY-SA/CC0), GameOver Zeus (PD), WannaCry (solo mapa CC BY-SA, no ícono).
- Sin resultados: DarkComet, Back Orifice, rootkit, Mirai, Duqu, Poweliks.
- Pendiente de reintentar (429): Chernobyl/CIH, Coinhive, Sunburst, DNSpionage.
- Decidir criterio (licencia/atribución/cohesión) ANTES de reemplazar assets;
  no mezclar fotos/logos sueltos con el set chibi sin acuerdo.

## 3. Escala de UI: cobertura restante
- El factor global (`theme.fuente()` + `T.escalar()`) ya aplica en helpers
  compartidos, portada, modales y ajustes. Quedan literales `padx/pady`
  sueltos en vistas secundarias, sin impacto de legibilidad (las fuentes
  sí escalan en toda la app).

## 4. Commit
- Cortes sugeridos por slice: (a) alias históricos + bloqueados `???`/blur,
  (b) portada Pillow + foco/modales/escala/audio, (c) este backlog.
  Mensajes conventional en español, suite verde antes de cerrar.
