# Gobernanza CIA/CIS

Cada módulo impacta un pilar de la **Tríada CIA** y se mitiga con un **Control CIS**.

## Tríada CIA

- **Confidencialidad:** keylogger, steganography, backdoor, dns_tunneling.
- **Integridad:** trojan, rootkit, fileless, supply_chain.
- **Disponibilidad:** ransomware, wiper, worm, botnet, logic_bomb, cryptominer.

## Matriz de módulos

| # | Módulo | Pilar CIA | Control CIS |
|---|---|---|---|
| 10 | [fileless](../modulos/fileless/README.md) | Integridad | CIS 2 — Inventario de Activos |
| 03 | [keylogger](../modulos/keylogger/README.md) | Confidencialidad | CIS 3 — Protección de Datos |
| 09 | [steganography](../modulos/steganography/README.md) | Confidencialidad | CIS 3 — Protección de Datos |
| 06 | [backdoor](../modulos/backdoor/README.md) | Confidencialidad | CIS 4 — Seguridad de Dispositivos |
| 05 | [trojan](../modulos/trojan/README.md) | Integridad | CIS 7 — Protección Email/Web |
| 11 | [logic_bomb](../modulos/logic_bomb/README.md) | Disponibilidad | CIS 7 — Protección Email/Web |
| 07 | [rootkit](../modulos/rootkit/README.md) | Integridad | CIS 8 — Auditoría de Cuentas |
| 12 | [cryptominer](../modulos/cryptominer/README.md) | Disponibilidad | CIS 8 — Auditoría de Cuentas |
| 02 | [wiper](../modulos/wiper/README.md) | Disponibilidad | CIS 10 — Copias de Seguridad |
| 01 | [ransomware](../modulos/ransomware/README.md) | Disponibilidad | CIS 11 — Recuperación de Datos |
| 04 | [worm](../modulos/worm/README.md) | Disponibilidad | CIS 13 — Monitoreo y Defensa de Red |
| 08 | [botnet](../modulos/botnet/README.md) | Disponibilidad | CIS 13 — Monitoreo y Defensa de Red |
| 14 | [dns_tunneling](../modulos/dns_tunneling/README.md) | Confidencialidad | CIS 13 — Monitoreo y Defensa de Red |
| 13 | [supply_chain](../modulos/supply_chain/README.md) | Integridad | CIS 15 — Seguridad de Servidores |

Fuente de verdad: `data/catalogo.json` (contrato `contracts/v1/catalogo.schema.json`).
Para agregar un módulo, sigue la [guía de nuevo módulo](nuevo-modulo.md).
