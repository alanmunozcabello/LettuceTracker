import { api } from './api.js';

async function inicializarSesion() {
    try {
        const sesion = await api.getSesion();
        const usuario = sesion.usuario;
        const nombre = usuario.nombre || 'Usuario';
        const avatar = document.querySelector('.user-avatar');
        const userName = document.querySelector('.user-name');
        const userRole = document.querySelector('.user-role');

        if (avatar) avatar.textContent = nombre.split(' ').map(parte => parte[0]).slice(0, 2).join('').toUpperCase();
        if (userName) userName.textContent = nombre;
        if (userRole) userRole.textContent = usuario.email || 'Miembro';
    } catch {
        window.location.replace('/static/html/login.html');
    }
}

function mostrarMensaje(mensaje, tipo) {
    const contenedor = document.getElementById('feedback-message');
    contenedor.textContent = mensaje;
    contenedor.className = `feedback-message is-visible is-${tipo}`;
}

function configurarFormulario() {
    const formulario = document.getElementById('feedback-form');
    const boton = document.getElementById('feedback-submit');
    const mensaje = document.getElementById('feedback-message');

    formulario.addEventListener('reset', () => {
        mensaje.textContent = '';
        mensaje.className = 'feedback-message';
    });

    formulario.addEventListener('submit', async evento => {
        evento.preventDefault();
        const datos = new FormData(formulario);
        const respuesta = {
            satisfaccion: Number(datos.get('satisfaccion')),
            facilidad: Number(datos.get('facilidad')),
            recomendacion: Number(datos.get('recomendacion')),
            area: datos.get('area'),
            comentario: String(datos.get('comentario') || '').trim()
        };

        boton.disabled = true;
        boton.textContent = 'Enviando...';
        mensaje.className = 'feedback-message';

        try {
            await api.enviarFeedback(respuesta);
            formulario.reset();
            mostrarMensaje('¡Gracias! Tu feedback fue enviado correctamente.', 'success');
        } catch (error) {
            mostrarMensaje(error.message, 'error');
        } finally {
            boton.disabled = false;
            boton.innerHTML = 'Enviar feedback <span aria-hidden="true">→</span>';
        }
    });
}

function configurarCierreSesion() {
    document.getElementById('logout-link').addEventListener('click', async evento => {
        evento.preventDefault();
        try {
            await api.logout();
            window.location.replace('/static/html/login.html');
        } catch (error) {
            mostrarMensaje(error.message, 'error');
        }
    });
}

window.addEventListener('DOMContentLoaded', async () => {
    await inicializarSesion();
    configurarFormulario();
    configurarCierreSesion();
});
