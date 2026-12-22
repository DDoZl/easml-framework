# Modulo 05 - Troyano (Trojan) — ZEUS

| Ficha del laboratorio | Valor |
|---|---|
| Alias en el juego | **ZEUS** |
| Slug / módulo | `trojan` — Módulo 05 |
| Pilar CIA | **Integridad** |
| Control CIS | **CIS 7 — Proteccion Email/Web** |
| Primer capítulo de la campaña | Sí (`core: true`, orden 0) |
| Arena simulada | `directorio_pruebas/` (12 archivos) |
| API local simulada | `http://localhost:8005` |
| Runtime | Python 3.10+ (stdlib) |

> **Resumen:** un troyano es malware que se hace pasar por un archivo o
> programa legítimo para convencer al usuario de ejecutarlo. Este módulo
> simula cinco archivos disfrazados, su defensa por inspección de contenido,
> la API local del módulo y el combate y el quiz de la SPA. **Todo es texto
> plano inofensivo dentro de `directorio_pruebas/`.**

## 📖 1. Definicion Teorica y Contexto Historico

Un **troyano informático** (trojan) es un tipo de malware que se disfraza de
software legítimo o útil para engañar al usuario y persuadirlo de ejecutarlo.
A diferencia de un virus o un gusano, un troyano **no se replica por sí
mismo**: depende de la ingeniería social y de una acción del usuario para
llegar al sistema y activarse.

La definición clásica de MITRE ATT&CK lo ubica en técnicas como
**T1036 Masquerading** (hacerse pasar por legítimo), **T1204 User Execution**
(el usuario ejecuta el archivo malicioso) y **T1566 Phishing** (correo como
vector de entrega). En la práctica es un paraguas: un troyano puede ser
también un dropper, un keylogger, un backdoor o un stealer; lo que lo define
es **cómo se presenta**, no una única función.

### Diferencia fundamental con otros malware

| Característica | Virus | Gusano | Troyano |
|---|---|---|---|
| Se replica | Sí (requiere hospedero) | Sí (autónomo) | **No** |
| Necesita acción del usuario | Sí (abrir archivo) | No | **Sí (ejecutar)** |
| Propagación automática | No | Sí (red) | **No** |
| Se disfraza | No necesariamente | No | **Sí (siempre)** |
| Vector típico | Archivo infectado | Red/servicio vulnerable | Phishing, descarga, actualización falsa |

En la realidad hay híbridos: un troyano puede descargar un gusano, un
ransomware puede comportarse como troyano al llegar (una "factura" que cifra
la empresa) y un backdoor puede ser la segunda etapa de un troyano. La
diferencia metodológica es el **vector de entrada y el engaño**, no un
compartimento estanco.

### El nombre: mito y metáfora

El nombre proviene del **Caballo de Troya** de la mitología griega: los
aqueos dejaron un caballo de madera enorme frente a las puertas de Troya como
supuesta ofrenda a los dioses. Los troyanos lo aceptaron sin sospechar y lo
arrastraron dentro de sus murallas. Durante la noche, los soldados griegos
ocultos dentro del caballo salieron y abrieron las puertas al ejército.

En informática pasa lo mismo: el usuario cree estar ejecutando algo útil
(una imagen, una factura, una actualización) pero en realidad está abriendo
la puerta a código oculto.

### Línea de tiempo

| Año | Nombre | Vector de entrega | Payload o efecto |
|---|---|---|---|
| 1975 | ANIMAL (precursor) | Juego difundido por cinta | Adivinaba un animal mientras ocultaba código; ejemplo temprano de disfraz |
| 1986 | PC-Write | Descarga de un editor | Primer troyano documentado en PC: girar pantalla tras una copia |
| 1989 | AIDS (PC Cyborg) | Disquete con base de datos de envíos | Cifraba archivos y pedía rescate: antecedente del ransomware |
| 1990s | Back Orifice y similares | Mensaje disfrazado / ingeniería social | Acceso remoto (RAT) con servidor oculto |
| 2007 | **Zeus (Zbot)** | Email phishing con adjunto | Robo de credenciales bancarias vía keylogging y form grabbing |
| 2010 | Stuxnet | Dispositivo USB / supply chain | Componente troyano que saboteaba centrifugadoras |
| 2013 | GameOver Zeus | Email y botnet P2P | Botnet sucesora de Zeus para fraude bancario |
| 2013-2014 | **Emotet** | Email con enlace o adjunto | Troyano bancario que mutó a plataforma modular |
| 2018 | Emotet v3 | Documentos Word con macros | Robo de credenciales, propagación lateral y entrega de Ryuk |
| 2019 | **Agent Tesla** | Email con adjunto DOC/DOCX | Keylogger, stealer y captura de pantalla (.NET) |
| 2020 | SolarWinds Sunburst | Compromiso de actualización | Backdoor y acceso persistente en la cadena de suministro |
| 2021 | Emotet (takedown) | — | Un consorcio internacional desmanteló su infraestructura |

Las fechas exactas de la historia temprana pueden variar según la fuente; lo
relevante es la evolución: del engaño simple al troyano **modular y
multi-etapa**, y del archivo adjunto a la **cadena de suministro**.

### Taxonomía según qué hace después de abrir

| Tipo | Qué hace | Ejemplo |
|---|---|---|
| **Dropper / Downloader** | Instala o descarga la siguiente etapa | Emotet, Sunburst |
| **Banking trojan** | Captura formularios y credenciales de banca | Zeus/Zbot, GameOver Zeus |
| **Backdoor / RAT** | Abre acceso remoto y persistente | Back Orifice |
| **Info-stealer / Keylogger** | Roba credenciales, cookies, capturas | Agent Tesla |
| **Proxy / Botnet client** | Integra la víctima a una red de nodos | GameOver Zeus |
| **Wiper disfrazado** | Destruye datos tras el engaño | NotPetya (falso ransomware) |
| **Fake AV / Fake update** | Finge lógica legítima mientras oculta otra | Archivos de este módulo |

### Vectores de entrega e ingeniería social

1. **Email phishing** con adjunto o enlace (facturas, encomiendas, RRHH).
2. **Doble extensión**: `factura_2026.pdf.exe`, `imagen.jpg.exe`.
3. **Documentos con macros** (Word/Excel) que piden "habilitar contenido".
4. **Accesos directos (.LNK)** o archivos comprimidos con ISO/IMG.
5. **Actualizaciones falsas**: "update.exe", "flash_player.exe".
6. **Troyanos en herramientas legítimas** o cadena de suministro (SolarWinds).
7. **Sitios de descarga / malvertising** con instaladores empaquetados.

La ingeniería social busca **urgencia** (factura vencida), **autoridad**
(actualización del sistema), **curiosidad** (imagen/foto) o **confianza**
(nombre conocido del software).

### Troyanos modernos: Emotet

Emotet, activo entre 2014 y 2021, pasó de troyano bancario a una plataforma
modular y de entrega de otros malware. Ciclo típico:

1. **Entrega**: email de phishing que parece un documento bancario o factura.
2. **Ejecución**: el usuario habilita macros en Word y ejecuta el payload inicial.
3. **Descarga**: Emotet pide módulos adicionales a servidores C2.
4. **Robo**: keylogger/stealer obtiene credenciales bancarias y de correo.
5. **Propagación**: usa el correo comprometido para enviar nuevos phishing.
6. **Actualización**: se auto-actualiza para evadir antivirus y entregar Ryuk u otro ransomware.

Lección: un troyano moderno es **modular y multi-etapa**; la defensa no puede
mirar solo el archivo inicial, debe observar procesos, red y persistencia.

## ⚙️ 2. Mecanismo de Funcionamiento Tecnologico (Flujo Logico)

### Ciclo de vida de un troyano

1. **Preparación**: el atacante crea un archivo que parece legítimo (icono de
   documento o imagen, nombre sugestivo, firma falsa o ausente).
2. **Entrega**: por email, descarga web, redes sociales, USB o actualización.
3. **Ingeniería social**: el nombre y la apariencia generan confianza o urgencia:
   - `factura_pendiente_2026.pdf.exe` (urgencia financiera)
   - `imagen_familia.jpg.exe` (curiosidad personal)
   - `update_flash_player.exe` (necesidad técnica)
4. **Ejecución**: el usuario abre el archivo creyendo que es legítimo.
5. **Payload visible**: se muestra una pantalla o archivo falso que distrae
   (un instalador, una factura, una imagen).
6. **Payload oculto**: en segundo plano el malware instala persistencia,
   conecta con su C2, roba datos o descarga más módulos.
7. **Persistencia y C2**: sobrevive reinicios y mantiene un canal de comando.
8. **Acción final**: robo de credenciales, cifrado, borrado o movimiento lateral.

### Técnicas de engaño y ocultamiento

| Técnica | Cómo funciona | Cómo se detecta |
|---|---|---|
| **Doble extensión** | `.pdf.exe`, `.jpg.exe`; si el sistema oculta extensiones conocidas, se ve solo "factura_2026.pdf" | Mostrar extensiones reales, filtrar adjuntos por doble extensión |
| **Icono/firma falsa** | Icono de PDF o imagen, firma "Microsoft Corporation" simulada | Verificar firma digital y reputación del editor |
| **Ingeniería social en el nombre** | "update", "factura", "urgente", "RRHH" | Listas de tipos de archivo permitidos y capacitación |
| **Documentos con macros** | El archivo pide habilitar macros o contenido | Bloquear macros no firmadas, Mark-of-the-Web (MOTW) |
| **Actualización falsa** | Suplanta un instalador legítimo | Descargar solo de fuentes oficiales y verificar canal |
| **Supply chain** | Compromete el Update de un software confiable | Integridad de build, SBOM, firma de reproducción |
| **Persistencia** | Run keys, tareas programadas, servicios, cron/systemd | Inventario y monitoreo de rutas de autorun |
| **C2 encubierto** | HTTP/HTTPS, DNS, beaconing cifrado | Análisis de red, proxy, DNS filtering, detección de patrones |
| **Evasión** | Ofuscación, retrasos, sandbox evasion, LOLBins | EDR con análisis de comportamiento, no solo firmas |

### Persistencia habitual (para reconocerla, no para implementarla)

- **Windows**: claves `Run`/`RunOnce`, tareas programadas, carpetas de inicio,
  servicios, `Winlogon`/`Userinit`, secuestro de DLL.
- **Linux**: unidades `systemd` de usuario/sistema, `cron`, `~/.bashrc`,
  `~/.profile`, autostart en el escritorio.
- **Multiplataforma**: extensiones de navegador, plugins o scripts en
  aplicaciones de usuario.

### Comunicación C2 y exfiltración

Los troyanos reales suelen usar **beaconing** (contacto periódico al servidor
de comando y control), canales permitidos (HTTPS 443, DNS 53) y cifrado para
mezclarse con el tráfico. Algunos generan dominios con **DGA** (Domain
Generation Algorithms) o usan dominios comprometidos como fronting. La
exfiltración puede ser directa (envío de datos robados) o por etapas.

### Indicadores de compromiso (IOC)

- Archivos con **doble extensión** o extensión ejecutable descargados de correo.
- Nombres que suplantan actualizaciones, facturas o encomiendas.
- **Hashes** SHA-256 desconocidos en el inventario.
- Cadenas que contienen URLs de C2, nombres de mutex o marcadores de payload.
- **Persistencia nueva** en Run, tareas programadas, servicios o cron.
- Conexiones salientes periódicas a dominios raros, sobre todo desde procesos
  de usuario recién creados.

### Análisis estático y dinámico

| Enfoque | Qué observa | Herramientas equivalentes |
|---|---|---|
| **Análisis estático** | Nombre, extensión real, cabeceras PE, strings, hashes, firmas | `file`, `sha256sum`, VirusTotal, YARA |
| **Análisis dinámico** | Procesos, hijos, archivos creados, red, persistencia | Sandbox, EDR, monitor de sistema |
| **Inspección de contenido** | Marcadores e instrucciones embebidas en el archivo | DLP, YARA, antivirus |

En este laboratorio todo es **texto plano**: no hay binarios reales ni
ejecución de código; los marcadores permiten enseñar cómo se ve una
detección sin riesgo.

### Diagrama de amenaza y defensa

![Diagrama de amenaza y defensa de trojan](img/diagrama.svg)

El mapa de interacción completo (UI, API local `:8005` y scripts) está en
[`docs/mapas/interaccion-zeus.svg`](../../docs/mapas/interaccion-zeus.svg)
(véase también [`docs/mapas/README.md`](../../docs/mapas/README.md)).

## 🔺 3. Alineacion con la Triada CIA

En el catálogo del laboratorio el módulo se clasifica como **Integridad**,
porque el énfasis es la modificación no autorizada del sistema y la falsa
confianza. En un caso real de troyano bancario también hay un fuerte impacto
en **Confidencialidad** (robo de credenciales); conviene entender ambos.

* **Pilar Afectado: Integridad (Integrity)**
  - **Código no autorizado**: el troyano introduce funcionalidad que el
    usuario no autorizó y altera el comportamiento esperado del equipo.
  - **Archivos modificados**: puede alterar archivos del sistema,
    configuraciones y datos del usuario sin su conocimiento.
  - **Credenciales comprometidas**: con contraseñas robadas el atacante puede
    modificar cuentas y configuraciones en sistemas legítimos.
  - **Falsa confianza**: la naturaleza engañosa hace que el usuario crea que
    su sistema está limpio cuando en realidad está comprometido.
  - **Cadena de suministro**: como en SolarWinds, un troyano en una
    actualización legítima compromete la integridad de la distribución.
* **Matiz de Confidencialidad**: el keylogger y el stealer roban información
  sensible (credenciales, cookies, documentos).
* **Matiz de Disponibilidad**: un troyano puede cifrar, borrar o convertirse
  en la puerta de entrada de ransomware o de un wiper.

| Dimensión CIA | Efecto del troyano | Ejemplo en el módulo |
|---|---|---|
| Confidencialidad | Robo de credenciales o datos | Marcadores C2 y captura de teclado simulada |
| Integridad | Código/archivos/configuración adulterados | `update.exe`, `config.ini` con instrucciones falsas |
| Disponibilidad | Destrucción o cifrado posterior | Segunda etapa que podría entregar ransomware |

## 🛡️ 4. Mitigacion bajo la Norma de Controles CIS

### CIS Control 7: Proteccion Email/Web (Email and Web Browser Protections)

Este control establece que las organizaciones deben proteger el correo y el
navegador, vectores de entrega principales de troyanos. Incluye:

- **Filtrado de correo**: reputación del remitente, autenticación
  (SPF/DKIM/DMARC), análisis de adjuntos y enlaces.
- **Inspección de adjuntos en sandbox**: abrir de forma aislada antes de que
  el usuario los vea; bloquear ejecutables o doble extensión.
- **Filtrado DNS y web**: bloquear dominios maliciosos y descargas no
  autorizadas; categorizar sitios.
- **Restricción de contenido activo**: bloquear macros no firmadas, scripts y
  controles ActiveX innecesarios.
- **Allowlist de aplicaciones y extensiones**: permitir solo lo que la
  organización necesita (incluye extensiones de navegador).
- **Detección de malware** en el endpoint y en el gateway.
- **Capacitación de usuarios** para identificar phishing y archivos
  sospechosos.

### Implementación práctica en el laboratorio

El script `inspeccion_de_contenido.py` implementa un subconjunto educativo del
control:

- **Detección de extensiones duales**: identifica `.pdf.exe`, `.jpg.exe`.
- **Análisis de marcadores de payload**: escanea contenido buscando
  `TROJAN_PAYLOAD_SIMULATION`, `HIDDEN_PAYLOAD_SIMULATION` y
  `C2_SERVER_ENDPOINT`.
- **Verificación de nombres sospechosos**: `update.exe`, `setup.exe`,
  `invoice.pdf.exe`, `factura_2026.pdf.exe`, `imagen.jpg.exe`.
- **Clasificación y reporte**: muestra cada hallazgo con razón y SHA-256.
- **Limpieza automatizada**: elimina los artefactos detectados y registra el
  evento en `lab_data/logs/05_trojan_defensa.log`.

### Controles CIS complementarios

| Control | Rol frente a troyanos |
|---|---|
| **CIS 2 — Inventario de Activos (Software)** | Conocer el software instalado y sus versiones |
| **CIS 4 — Configuración Segura** | Mostrar extensiones, bloquear macros, limitar privilegios |
| **CIS 6 — Gestión de Acceso** | Mínimo privilegio y autenticación multifactor |
| **CIS 10 — Defensas contra Malware** | EDR/antivirus, firma de código, aislamiento |
| **CIS 14 — Concienciación y Entrenamiento** | Simulaciones de phishing y cultura de reporte |
| **CIS 16 — Seguridad de Aplicaciones** | Revisión de dependencias y cadena de suministro |
| **CIS 17 — Respuesta a Incidentes** | Cuarentena, erradicación, lecciones aprendidas |

### Cuándo aplicar esta defensa

- **Archivos con doble extensión**: cuando el sistema de archivos o un
  antivirus reporta `.pdf.exe`, `.jpg.exe`, `.doc.exe`; es el sello clásico de
  un troyano que se disfraza de documento inofensivo.
- **Marcadores de payload en contenido**: cuando herramientas de DLP o
  análisis detectan patrones como `TROJAN_PAYLOAD_SIMULATION`,
  `C2_SERVER_ENDPOINT` o URLs de C2 embebidas en supuestos documentos.
- **Nombres típicos de troyano**: `update.exe`, `setup.exe`, `invoice.exe`,
  `flash_player.exe` descargados desde fuentes no verificadas.
- **Actividad sospechosa post-ejecución**: procesos hijos, conexiones de red
  o cambios de configuración después de abrir un archivo.
- **Escenario real**: un usuario recibe "factura_2026.pdf" que en realidad es
  un ejecutable; la política de extensiones del correo lo bloquea o el EDR lo
  detiene al intentar ejecutarse.

### Por qué funciona esta defensa

- **La inspección de contenido revela la verdad**: aunque el nombre y la
  extensión intenten engañar, el análisis del contenido (cabeceras, cadenas,
  marcadores) muestra qué es realmente.
- **Mostrar extensiones expone el disfraz**: elimina la capacidad del troyano
  de ocultar la extensión ejecutable detrás de `.pdf` o `.jpg`.
- **Los IOC detectan lo que la firma no conoce**: patrones como URLs C2 o
  marcadores encuentran malware nuevo o modificado sin firma previa.
- **La limpieza automatizada reduce el riesgo humano**: evita que un usuario
  menos informado abra el archivo después de la detección.

### Límites de la simulación

La defensa del laboratorio es **didáctica**, no un antivirus:

- Los archivos son texto plano; no se analiza un binario PE real ni se
  ejecuta en sandbox.
- Los marcadores son cadenas visibles fáciles de encontrar; el malware real
  usa ofuscación, cifrado y empaquetado.
- No hay red externa, C2 real, ni reproducción de persistencia en el sistema.
- Las reglas de nombres y extensiones son heurísticas simples; un EDR real usa
  comportamiento, firmas, reputación y correlación.

## 🚀 5. Detalles de la Simulacion Educativa (Python)

### Qué hace `trojan.py`

1. Crea **5 archivos troyano simulados** dentro de `directorio_pruebas/`.
2. Muestra un **análisis de detección** explicando qué señales indicarían un
   troyano real.
3. Incluye **marcadores** (`TROJAN_PAYLOAD_SIMULATION`,
   `HIDDEN_PAYLOAD_SIMULATION`, `C2_SERVER_ENDPOINT`) para que la defensa los
   detecte.
4. Cada archivo contiene comentarios didácticos que explican la técnica de
   disfraz.
5. Registra el evento en `lab_data/logs/05_trojan.log`.

| Archivo generado | Disfraz | Técnica | Marcadores |
|---|---|---|---|
| `update.exe` | Actualización crítica de Windows | Confianza en el nombre "update"; firma falsa | PAYLOAD |
| `imagen.jpg.exe` | Visor de imágenes | Doble extensión `.jpg.exe` | PAYLOAD, STEALTH |
| `factura_2026.pdf.exe` | Factura pendiente urgente | Urgencia financiera + doble extensión | PAYLOAD, STEALTH, C2 |
| `README.txt` | Léeme de instalación | Texto inofensivo con instrucciones de descarga | PAYLOAD, C2 |
| `config.ini` | Configuración del sistema | Persistencia y C2 incrustados en valores | PAYLOAD, C2 |

Ningún archivo es ejecutable ni contiene código malicioso: son texto plano
con bloques `def` simulados y comentarios que documentan la técnica.

### Qué hace `inspeccion_de_contenido.py`

1. Escanea archivos buscando marcadores de payload y C2.
2. Detecta nombres sospechosos y extensiones ejecutables (`.exe`, `.scr`,
   `.bat`, `.cmd`, `.vbs`, `.js`, `.pif`, `.com`).
3. Identifica extensiones múltiples (disfraz de troyano).
4. Muestra hallazgos con hash SHA-256 y tamaño.
5. Elimina todos los artefactos detectados y los logs asociados.
6. Muestra recomendaciones de defensa (mostrar extensiones reales, verificar
   firmas, no abrir adjuntos no solicitados, capacitar usuarios).

Se ejecuta con:

```bash
python modulos/trojan/inspeccion_de_contenido.py
python modulos/trojan/inspeccion_de_contenido.py --help
```

### Marcadores IOC del laboratorio

| Marcador | Significado |
|---|---|
| `TROJAN_PAYLOAD_SIMULATION` | Simula carga útil oculta dentro del archivo |
| `HIDDEN_PAYLOAD_SIMULATION` | Simula módulo sigiloso de segunda etapa |
| `C2_SERVER_ENDPOINT` | Simula dirección del servidor de comando y control |

Todos son cadenas de texto inofensivas. La defensa las busca en los primeros
8192 bytes de cada archivo.

### API local simulada (`http://localhost:8005`)

El módulo expone una API REST simulada y un **servidor origen de payload**
didáctico en el mismo puerto. La arena es un estado en memoria de 12 archivos
(`sanos`, `total`, `artefactos`, `fase`); no hay binarios ni red externa.

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/api/v1/status` | Estado de la arena: `fase`, `sanos/12`, `artefactos` |
| POST | `/api/v1/setup` | Restaura la arena (`sanos=12`, `artefactos=0`) |
| POST | `/api/v1/simulate` | La amenaza actúa: daño 1-3 sanos, 0-2 artefactos |
| POST | `/api/v1/defense` | La defensa restaura 2-4 sanos y reduce artefactos |
| POST | `/api/v1/cleanup` | Limpia artefactos y deja la arena en `idle` |
| GET | `/openapi.json` | Especificación OpenAPI 3.0 del módulo |
| GET | `/docs` | Swagger UI local del módulo |
| GET | `/` | Portada HTML del servidor origen de payload |
| GET | `/api/v1/payload` | Manifiesto JSON de payloads y contador de descargas |
| GET | `/api/v1/payload/{archivo}` | Descarga un payload simulado (texto plano) |

El **servidor origen** publica cuatro payloads de texto plano:
`factura_2026.pdf.exe`, `update.exe`, `imagen.jpg.exe` y `payload.bin`.
Cada descarga incrementa el contador en memoria `DESCARGAS SIMULADAS` de la
portada y responde con la cabecera `X-EASML-Descargas`; el contador se
reinicia al reiniciar el proceso. El cifrado y los payloads reales están
fuera del alcance.

### Combate por turnos (SPA)

| Acción | Tecla | Efecto | API |
|---|---|---|---|
| **ATACAR** | `1` | La defensa real restaura la arena; daño 25 si restaura, si no 5; +5 si ya analizaste | `POST /api/v1/defense` |
| **ANALIZAR** | `2` | Revela la debilidad de ZEUS y activa el bonus de +5 | sin API |
| **PARCHEAR** | `3` | Restaura la arena y baja 10 PS al rival | `POST /api/v1/setup` |
| **CAPTURAR** | `4` | Requiere rival <20 PS y héroe ≥50 PS; 70% de éxito | sin API |

- **PS del héroe** = `sanos / (total + artefactos) × 100`.
- **PS del rival** empiezan en 100; llega a 0 → **victoria**; héroe en 0 →
  **derrota**.
- **Captura exitosa**: registra el minijefe y añade ZEUS a la sombra; guarda
  progreso vía `POST /api/progreso`.
- **Debilidad de ZEUS** (según el dominio): "Ingenuidad: disfrazado, pero
  firma conocida. ATACAR rinde +5".

El detalle completo del estado y las transiciones está en el
[mapa de interacción de ZEUS](../../docs/mapas/interaccion-zeus.svg).

### Quiz y progresión

- **Un desafío** de ZEUS en `MINIJUEGOS` o en `JEFES`/panteón; la pregunta
  contrasta al troyano con un virus.
- Dificultades: **fácil** (pistas ilimitadas, sin penalización), **medio**
  (3 pistas, 2 intentos, -25 por fallo), **difícil** (sin pistas, 1 intento,
  -50 por fallo). Aprobado: al menos 60% de los puntos.
- **100%** (sin pistas, sin fallos, todas correctas) añade la sombra de ZEUS.
- Completar todos los módulos de un mundo desbloquea su **megajefe** y el
  **panteón**; el panteón encadena los desafíos con dificultad fija difícil.
- Todo el progreso se guarda en `lab_data/easml.db` (SQLite) a través de
  `/api/progreso`, que mantiene el payload JSON v1.

### Comandos

```bash
python -m app                                  # SPA + APIs (o scripts/dev_servers.py)
python scripts/dev_servers.py                  # backend :3000 + APIs :8001-8014
python modulos/trojan/trojan.py                # simulación (crea 5 archivos)
python modulos/trojan/trojan.py --clean        # elimina los artefactos
python modulos/trojan/trojan.py --help         # ayuda
python modulos/trojan/inspeccion_de_contenido.py   # defensa: escanea, informa y limpia
python core/lab_setup.py --clean               # limpia la arena (no borra progreso)
```

## 🧪 6. Laboratorio guiado y ejercicios

### Práctica 1 — Observación y doble extensión

1. Ejecuta `python core/lab_setup.py` y luego `python modulos/trojan/trojan.py`.
2. Lista la arena con `ls -la directorio_pruebas/` y responde:
   - ¿Qué extensión real tiene cada archivo? ¿Cuál vería un usuario con
     extensiones ocultas?
   - ¿Qué nombre usaría un atacante para generar urgencia?
   - ¿Qué archivo parece un documento y en realidad es un ejecutable?

### Práctica 2 — Detección y hashes

1. Ejecuta `python modulos/trojan/inspeccion_de_contenido.py`.
2. Anota los SHA-256 que muestra y qué marcadores encontró en cada archivo.
3. Repite el análisis tras borrar un archivo o comparar el hash de un archivo
   limpio: ¿por qué un hash distinto no siempre significa malware? (un archivo
   legítimo también puede cambiar).
4. Ejecuta `python modulos/trojan/trojan.py --clean` y comprueba que los
   artefactos de ZEUS desaparecen sin tocar el progreso.

### Práctica 3 — API local y servidor origen

Con `python scripts/dev_servers.py` activo, prueba en otra terminal:

```bash
curl -s http://localhost:8005/api/v1/status
curl -s -X POST http://localhost:8005/api/v1/setup
curl -s -X POST http://localhost:8005/api/v1/simulate -H 'Content-Type: application/json' -d '{}'
curl -s http://localhost:8005/api/v1/payload
```

Abre `http://localhost:8005/docs` (Swagger UI) y `http://localhost:8005/`
(servidor origen): descarga un payload simulado y observa cómo se actualiza el
chip `DESCARGAS SIMULADAS` sin recargar la página. Luego consulta
`http://localhost:8005/api/v1/payload` para ver el contador en JSON.

### Práctica 4 — Combate y estrategia

1. Entra a ZEUS y pulsa **LUCHAR**.
2. Alterna `ANALIZAR` y `ATACAR`: ¿cuánto daño hace con y sin el bonus de
   debilidad? Prueba `PARCHEAR` para recuperar integridad y `CAPTURAR` cuando
   el rival esté por debajo del 20%.
3. Registra en una tabla: turno, acción, PS rival, PS héroe, cambio de
   estado.
4. ¿Qué pasa si capturas con PS héroe bajo 50? ¿Qué ocurre si la captura
   falla?

### Práctica 5 — Política de defensa para una empresa

Diseña una política de correo para una empresa que incluya:

- Extensiones permitidas y bloqueo de doble extensión.
- Análisis de adjuntos en sandbox y cuarentena.
- Mostrar extensiones reales en todos los puestos.
- Bloqueo de macros no firmadas y de scripts.
- Listas blancas de aplicaciones y extensiones de navegador.
- Procedimiento de reporte de phishing y capacitación a usuarios.
- Qué hacer ante un archivo sospechoso: aislar, analizar hash, buscar
  persistencia, revisar conexiones salientes y documentar el incidente.

### Preguntas de autoevaluación

1. **¿Qué diferencia a un troyano de un virus?** El troyano no se replica:
   depende de que el usuario lo ejecute creyendo que es legítimo.
2. **¿Por qué funciona la doble extensión en Windows?** Porque si se ocultan
   las extensiones conocidas, `factura_2026.pdf.exe` se muestra como
   `factura_2026.pdf` con icono de documento.
3. **¿Qué tres marcadores busca la defensa del laboratorio?**
   `TROJAN_PAYLOAD_SIMULATION`, `HIDDEN_PAYLOAD_SIMULATION` y
   `C2_SERVER_ENDPOINT`.
4. **¿Qué control CIS protege contra el vector principal de entrega?**
   CIS 7 — Protección de correo y navegador.
5. **¿Qué significan los PS del héroe en el combate?** La proporción de
   archivos sanos de la arena: `sanos / (total + artefactos) × 100`.
6. **¿Qué limitación tiene esta simulación frente a un antivirus real?** Los
   archivos son texto plano con marcadores visibles; no hay binarios, red ni
   análisis de comportamiento.

### Glosario

| Término | Definición |
|---|---|
| **Troyano** | Malware que se disfraza de software legítimo para ser ejecutado |
| **Dropper** | Archivo que instala o descarga una etapa posterior |
| **IOC** | Indicador de compromiso: hash, dominio, archivo o comportamiento observable |
| **C2** | Servidor de comando y control del atacante |
| **Persistencia** | Mecanismo que hace sobrevivir el malware a reinicios |
| **Doble extensión** | Nombre con dos sufijos, p. ej. `.pdf.exe` |
| **EDR** | Detección y respuesta en el endpoint basada en comportamiento |
| **Sandbox** | Entorno aislado para ejecutar y observar archivos sospechosos |
| **DGA** | Algoritmo que genera dominios aleatorios para C2 |
| **LOLBin** | Binario legítimo del sistema abusado para acciones maliciosas |

### Referencias

- Wikipedia: [Trojan horse (computing)](https://en.wikipedia.org/wiki/Trojan_horse_(computing))
- MITRE ATT&CK: [T1036 Masquerading](https://attack.mitre.org/techniques/T1036/),
  [T1204 User Execution](https://attack.mitre.org/techniques/T1204/),
  [T1566 Phishing](https://attack.mitre.org/techniques/T1566/)
- CIS Controls v8: [Email and Web Browser Protections](https://www.cisecurity.org/controls/email-and-web-browser-protections)
- Wikipedia: [Zeus (malware)](https://en.wikipedia.org/wiki/Zeus_(malware)),
  [Emotet](https://en.wikipedia.org/wiki/Emotet),
  [Agent Tesla](https://en.wikipedia.org/wiki/Agent_Tesla)
- Verizon: [Data Breach Investigations Report](https://www.verizon.com/business/resources/reports/dbir/)

---

> **Disclaimer:** Este módulo es estrictamente educativo. Los archivos
> generados son texto plano inofensivo que no contiene código malicioso
> ejecutable. Los marcadores simulan indicadores de compromiso para fines de
> demostración y todo se ejecuta confinado a `directorio_pruebas/`.
