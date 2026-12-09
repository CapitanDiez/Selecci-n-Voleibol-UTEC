import logging

import web

from mvc.models.auth_users import AuthUsers

logger = logging.getLogger(__name__)
render = web.template.render("mvc/views", base="template", globals={"web": web, "ruta": web.config.ruta})
ROLES_PERMITIDOS = ["entrenador", "capitan", "coordinacion"]
NOMBRES_ROL = {
    "entrenador": "Entrenador",
    "capitan": "Capitán",
    "coordinacion": "Coordinación",
}


class Perfil:
    """Muestra los datos de la cuenta activa y permite cambiar su contraseña."""

    def _sesion_permitida(self):
        auth = AuthUsers()
        if not auth.sesionValida() or not auth.tieneRol(ROLES_PERMITIDOS):
            return None
        sesion = web.config.sesion
        return {
            "nombre": sesion.get("nombre", ""),
            "email": sesion.get("email", ""),
            "rol": NOMBRES_ROL.get(sesion.get("rol", ""), ""),
        }

    def GET(self):
        usuario = self._sesion_permitida()
        if usuario is None:
            return render.sin_permiso()
        return render.perfil(usuario, "", "")

    def POST(self):
        usuario = self._sesion_permitida()
        if usuario is None:
            return render.sin_permiso()

        formulario = web.input(contrasena_actual="", contrasena_nueva="", confirmar_contrasena="")
        actual = formulario.contrasena_actual
        nueva = formulario.contrasena_nueva
        confirmar = formulario.confirmar_contrasena

        if not actual or not nueva or not confirmar:
            return render.perfil(usuario, "", "Completa los tres campos de contraseña.")
        if len(nueva) < 8:
            return render.perfil(usuario, "", "La nueva contraseña debe tener al menos 8 caracteres.")
        if nueva != confirmar:
            return render.perfil(usuario, "", "La confirmación no coincide con la nueva contraseña.")
        if nueva == actual:
            return render.perfil(usuario, "", "La nueva contraseña debe ser distinta a la actual.")

        if not AuthUsers().cambiarContrasena(usuario["email"], actual, nueva):
            return render.perfil(usuario, "", "No se pudo cambiar la contraseña. Verifica la actual e inténtalo de nuevo.")

        logger.info("Contraseña actualizada para la cuenta %s", usuario["email"])
        return render.perfil(usuario, "La contraseña se actualizó correctamente.", "")
