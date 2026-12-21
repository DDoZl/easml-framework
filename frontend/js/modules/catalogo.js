/* ===================================================================
   Catálogo — espejo de app/dominio/catalogo.py
   La fuente de datos es data/catalogo.json vía /api/catalogo.
   =================================================================== */

export const TIPOS_AMENAZA = {
    fileless: 'Fileless',
    keylogger: 'Keylogger',
    steganography: 'Esteganografía',
    backdoor: 'Backdoor',
    trojan: 'Troyano',
    logic_bomb: 'Bomba lógica',
    rootkit: 'Rootkit',
    cryptominer: 'Cryptominer',
    wiper: 'Wiper',
    ransomware: 'Ransomware',
    worm: 'Gusano',
    botnet: 'Botnet',
    dns_tunneling: 'DNS Tunneling',
    supply_chain: 'Supply Chain',
};

/** Nombre legible del tipo de amenaza para el header y la arena. */
export function tipoAmenaza(slug) {
    if (TIPOS_AMENAZA[slug]) return TIPOS_AMENAZA[slug];
    return String(slug || '')
        .replace(/_/g, ' ')
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

export class Catalogo {
    constructor(modulos) {
        this.modulos = Array.isArray(modulos) ? modulos.slice() : [];
        this._porSlug = new Map(this.modulos.map((m) => [m.slug, m]));
    }

    get length() {
        return this.modulos.length;
    }

    porSlug(slug) {
        return this._porSlug.get(slug);
    }

    slugDe(indice) {
        return this.modulos[indice]?.slug;
    }

    /** Slugs en orden pedagógico de juego (tutorial primero). */
    ordenCampana() {
        return this.modulos
            .slice()
            .sort((a, b) => (a.orden ?? 0) - (b.orden ?? 0))
            .map((m) => m.slug);
    }

    /** Slugs agrupados por pilar CIA, en orden de campaña (Map preserva inserción). */
    modulosPorMundo() {
        const mundos = new Map();
        for (const m of this.modulos) {
            if (!mundos.has(m.cia)) mundos.set(m.cia, []);
            mundos.get(m.cia).push(m.slug);
        }
        for (const slugs of mundos.values()) {
            slugs.sort((a, b) => (this.porSlug(a)?.orden ?? 0) - (this.porSlug(b)?.orden ?? 0));
        }
        return mundos;
    }
}
