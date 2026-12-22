/* ===================================================================
   Sonido de UI delegado para controles fuera de FocusManager.
   Cubre sidebar, LUCHAR/GUÍA, .e-btn, quiz, guía y Swagger.

   - Puntero: entrar al control suena "navegar"; click suena "confirmar".
   - Teclado: Enter/Espacio se unifican en un solo click (sin doble
     disparo, e.repeat no suena); Tab/focus-visible suena "navegar".
   - Excluye inputs, enlaces, scrollbars y los .e-foco (los maneja
     FocusManager, registrado aparte).
   - Respeta la preferencia de sonido mediante el callback recibido.
   =================================================================== */

const SELECTOR_CONTROL = 'button, [role="button"], [role="option"]';

function controlDe(target) {
    if (!(target instanceof Element)) return null;
    const control = target.closest(SELECTOR_CONTROL);
    if (!control) return null;
    if (control.disabled) return null;
    if (control.classList.contains('e-foco')) return null;
    if (control.closest('.cyber-rail')) return null;
    if (control.closest('a')) return null;
    return control;
}

/**
 * Instala los listeners delegados de sonido de controles.
 *
 * @param {object} opts
 * @param {(nombre: string) => void} opts.tocarSonido
 * @param {Document} [opts.doc]
 * @returns {() => void} función para desinstalar los listeners
 */
export function instalarSonidoUI({ tocarSonido, doc = document } = {}) {
    const tocar = typeof tocarSonido === 'function' ? tocarSonido : () => {};
    let ultimoHover = null;

    const onPointerOver = (e) => {
        if (e.pointerType === 'touch') return;
        const control = controlDe(e.target);
        if (!control) return;
        if (e.relatedTarget && control.contains(e.relatedTarget)) return;
        if (ultimoHover === control) return;
        ultimoHover = control;
        tocar('navegar');
    };

    const onPointerOut = (e) => {
        const control = controlDe(e.target);
        if (!control) return;
        if (e.relatedTarget && control.contains(e.relatedTarget)) return;
        if (ultimoHover === control) ultimoHover = null;
    };

    const onFocusIn = (e) => {
        const control = controlDe(e.target);
        if (!control) return;
        let visible = true;
        try { visible = control.matches(':focus-visible'); } catch (_err) { visible = true; }
        if (visible) tocar('navegar');
    };

    // Captura: suena antes de que el handler del control cambie la vista,
    // deshabilite botones o desmonte el modal.
    const onClick = (e) => {
        const control = controlDe(e.target);
        if (control) tocar('confirmar');
    };

    // Captura: unifica Enter/Espacio en un click sintético y bloquea
    // repeticiones por tecla sostenida. Los .e-foco quedan para FocusManager.
    const onKeyDown = (e) => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        if (e.key !== 'Enter' && e.key !== ' ' && e.key !== 'Spacebar') return;
        const control = controlDe(e.target);
        if (!control) return;
        e.preventDefault();
        if (e.repeat) return;
        e.stopPropagation();
        control.click();
    };

    doc.addEventListener('pointerover', onPointerOver, true);
    doc.addEventListener('pointerout', onPointerOut, true);
    doc.addEventListener('focusin', onFocusIn, true);
    doc.addEventListener('click', onClick, true);
    doc.addEventListener('keydown', onKeyDown, true);

    return () => {
        doc.removeEventListener('pointerover', onPointerOver, true);
        doc.removeEventListener('pointerout', onPointerOut, true);
        doc.removeEventListener('focusin', onFocusIn, true);
        doc.removeEventListener('click', onClick, true);
        doc.removeEventListener('keydown', onKeyDown, true);
    };
}
